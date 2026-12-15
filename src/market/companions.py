"""Wick Otter and Sillback: a low swimming mustelid and a shield-backed gate sentinel."""
from pathlib import Path
import sys
import numpy as np
from math import sin,pi
S=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(S/'npc'))
from fauna import Animal
from articulation import export
from stride import Runner


class FerryAnimal(Runner):
    fall_depth=.36

    def __init__(self,guard,crest=False):
        self.key='sillback' if guard else 'wick-otter'
        self.guard=guard
        self.crest=crest
        self.animal=Animal(1692 if guard else 772,1.13 if guard else .47,1.9 if guard else 1.28,
                           (84,104,91) if guard else (104,74,53),(206,166,92) if guard else (204,175,132),
                           'brace_gate' if guard else 'salvage_dive')
        if crest:
            self.key='tidecrest-otter'
            self.animal=Animal(772,.52,1.34,(48,93,103),(218,208,164),'tide_dive')
        self.rig=[]
        self.index={}
        self.patches=[]
        self.groups={"upper":[],"head":[],"lower":[],"hands":[],"feet":[]}
        self.joint("root",None,(0,0,0))
        w,h,l=(.33,.55,.52) if guard else (.145,.23,.30)
        self.h=h
        head=.58 if guard else .38
        self.joint('trunk','root',(0,h,0))
        self.joint('neck','trunk',(0,h*1.12,l*.70))
        self.joint('skull','neck',(0,h*1.19,head))
        self.lobe('trunk','hide',(0,h,0),(w,w*.86,l),2)
        self.lobe('neck','bib',(0,h*1.09,l*.70),(w*.66,w*.72,w*1.10),1.3)
        self.groups["upper"].extend(self.patches)
        self.lobe('skull','face',(0,h*1.22,head),(w*.83,w*.72,w*.92),1.8)
        self.lobe('skull','muzzle',(0,h*1.13,head+w*.66),(w*.61,w*.35,w*.69),1.7)
        self.lobe('skull','nose',(0,h*1.23,head+w*1.12),(w*.34,w*.19,w*.30),1.75,limit=2)
        self.joint("jaw","skull",(0,h*1.05,head+.39*w))
        self.lobe('jaw','bib',(0,h*1.00,head+w*.67),(w*.55,w*.216,w*.63),1,limit=2)
        for side in (-1,1):
            self.lobe('skull','eye',(side*w*.57,h*1.365,head+w*.50),(w*.19,w*.17,w*.18),1.75,12,2)
            ear=f"ear_{side}"
            self.joint(ear,"skull",(side*w*.61,h*1.45,head-w*.21))
            self.lobe(ear,'ear',(side*w*.67,h*1.58,head-w*.26),(w*.24,w*.27,w*.16),1.35,12,2)
            if crest:
                self.point(ear,'bib',(side*.055,.311,.349),(side*.104,.428,.240),.044)
                self.patches[-1].limit=2
        if guard:
            self.lobe('skull','scute',(0,h*1.52,head-.03),(.24,.12,.20),1.5,12)
        self.groups["head"].extend(self.patches[2:])
        if guard:
            start=len(self.patches)
            for i in range(4):
                z=-.36+i*.22
                r=w*(.86+.20*sin(i*pi/3))
                bone=f"plate_{i}"
                self.joint(bone,"trunk",(0,h+.08,z))
                self.lobe(bone,'scute',(0,h+.20,z),(r,.22,.20),1.25,12)
                for side in (-1,1):
                    self.point(bone,'horn',(side*r*.65,h+.31,z),(side*r*1.22,h+.47,z-.09),.071)
                    self.patches[-1].limit=2
            self.groups["upper"].extend(self.patches[start:])
        start=len(self.patches)
        spine=[(0,h*y,l*z) for y,z in zip((.85,.76,.68,.62,.56,.47,.43),
                                           (-.74,-1.02,-1.29,-1.55,-1.85,-2.09,-2.31))]
        for i in range(3):
            self.joint(f"brush_{i}","trunk" if not i else f"brush_{i-1}",spine[i*2])
        self.tube("brush_0","hide",spine,[(a*w,a*w*.83) for a in (.52,.44,.38,.33,.25,.16,.025)],1.66)
        tail=self.patches[-1]
        tail.rest=tail.xyz.copy()
        tail.rest[...,1]=np.arange(7)[:,None]
        def skin(v):
            j=self.index["brush_0"]+int(v>3)
            return (j,j+1),(0,0,.5,1,.5,1,1)[round(v)]
        tail.skin=skin
        if crest:
            for side in (-1,1):
                fin=f"fin_{side}"
                self.joint(fin,"brush_2",(0,.138,-.535))
                self.lobe(fin,'bib',(side*.067,.127,-.565),(.100,.03,.142),1.4,limit=2)
        self.groups["lower"].extend(self.patches[start:])
        self.legs_and_paws(w*1.18,l*.61,h,w*.33,.056 if guard else .023)

    def motion(self,action,t,name):
        wave=sin(2*pi*t)
        pulse=sin(pi*t)**2
        special=name==self.animal.special
        joints,dy=super().motion(action,t,"idle" if special or name=="sniff" else name)
        if special:
            joints[self.index["trunk"]]=(0 if self.guard else .23*wave*pulse,0)
            joints[self.index["neck"]]=(-.32*pulse if self.guard else .27*pulse,.18*pulse)
            if not self.guard:
                dy+=.12*pulse
        if name=="sniff":
            joints[self.index["neck"]]=(.38*pulse,.33*wave)
        for i in range(3):
            joints[self.index[f"brush_{i}"]]=(.12*pulse,.44*sin(2*pi*t-.63*i))
        if self.guard:
            for i in range(4):
                joints[self.index[f"plate_{i}"]]=(.074*sin(2*pi*t-.68*i)+(.35*pulse if special else 0),0)
        if self.crest:
            for side in (-1,1):
                joints[self.index[f"fin_{side}"]]=(.12*wave,.24*pulse*side)
        return joints,dy


def paint(a,p,s,t,rest,xyz,n):
    if p.material=='eye':
        # The iris faces diagonally forward on both sides of the bridge.
        nx,ny,nz=np.moveaxis(n,-1,0)
        angle=np.arctan2(nz,np.abs(nx))-.69
        radius=(angle/.86)**2+(ny/.83)**2
        iris=np.clip((1-radius)*5,0,1)
        amber=np.array([127,103,52]) if a.special=='brace_gate' else np.array([89,65,39])
        rgb=np.array([45,40,32])+iris[...,None]*(amber-42)
        pupil=(angle/.39)**2+(ny/.54)**2<1
        glint=(angle+.12)**2+(ny-.26)**2<.035
        return np.where(glint[...,None],[218,213,181],np.where(pupil[...,None],[24,24,21],rgb))
    x,y,z=np.moveaxis(xyz,-1,0);guard=a.special=='brace_gate'
    base=np.array(a.hide);light=.85+.18*n[...,1]+.10*n[...,2]
    if p.material=='muzzle':
        base=np.array((158,146,109) if guard else (189,151,111))
        follicles=np.exp(-13*(np.sin(173*x+42*y)**2+np.cos(135*z-52*y)**2))
        light-=.38*follicles;light+=.055*np.cos(150*x+61*y+z*11)
    elif p.material=='face':
        w,h,head=(.33,.55,.58) if guard else (.145,.23,.38)
        # Dark orbital fur under a warm brow wraps from the bridge to the cheek.
        u=(abs(x)-.57*w)/(.34*w);v=(y-h*1.38)/(.25*w);front=np.clip((z-head)/(.42*w),0,1)
        socket=np.exp(-(.75*u*u+v*v))*front
        light-=.51*socket;light+=.21*np.exp(-(.65*u*u+(v-1.35)**2))*front
        light+=.06*np.cos(183*x+63*y+12*z+1.4*np.sin(15*y))
    elif p.material=='ear':
        base=np.array((117,101,72) if guard else (124,86,61))
        light-=.32*(np.maximum(n[...,2],0)**2)
    elif p.material=='nose':base=np.array([46,44,38]);light+=.10*np.sin(s*55)*np.cos(t*77)
    elif p.material in ('horn','scute'):
        base=np.array((173,145,96) if p.material=='horn' else (75,95,88))
        edge=np.clip((.19-np.abs(np.sin(t*pi)))*4,0,1)
        light+=.24*edge+.14*np.maximum(0,np.cos(19*s+2*np.cos(9*t)))**7
    elif guard:
        sep=np.minimum(abs(np.sin(75*x+26*z+np.sin(30*y))),abs(np.cos(68*y-32*z)))
        light-=.19*(sep<.12);light+=.07*(sep>.8)
    else:
        if a.special == 'tide_dive' and p.material == 'hide':
            # Paired tide lines follow the shoulder and tail; the belly stays pale.
            shoulder = np.exp(-((np.abs(x) - .11) / .026)**2)
            ripple = np.maximum(0, np.cos(40*z - 8*y))**3
            base = base + (np.array(a.trim) - base) * (shoulder * ripple * .85)[...,None]
        if p.material=='bib':base=np.array(a.trim)
        # Short guard hairs follow the shoulder-to-tail axis, with a soft countershaded belly.
        belly=np.clip((.24-y)*6,0,1)[...,None]
        base=base+(np.array(a.trim)-base)*belly
        if p.material in ('leg','foot'):base=np.array((72,53,42))
        fibre=np.cos(320*x+82*y+12*z+1.3*np.sin(21*z))
        light+=.12*(np.maximum(fibre,0)**5)*(.52+.48*np.cos(109*z+13*x))-.05*np.maximum(-fibre,0)**3
    return base*light[...,None]


def build(guard,crest=False):
    animal=FerryAnimal(guard,crest)
    patch_minimums={}
    # The otter's two crest points leave too few triangles for the
    # trunk unless the rounded surfaces keep their middle sections.
    middle={"face":(2,4),"muzzle":(2,3)}
    far={"face":(2,4),"muzzle":(2,3),"bib":(2,3),"hide":(3,4),"scute":(2,3)}
    near={"face":(3,6),"eye":(2,3),"foreleg":(3,3),"haunch":(3,3)}
    if guard:
        animal.seat_legs({2:(.96,.98),3:(.92,.96)})
        trunk=id(animal.groups["upper"][0])
        patch_minimums={2:{trunk:(4,8)},3:{trunk:(4,6)}}
        animal.groups["lower"][0].convex_caps=True
        for p in animal.patches:
            if p.material in ("foreleg","haunch"):
                p.convex_caps=True
        # Keep all eight ochre points seated on the outer shoulders
        # of the plates. Match the knee bend to the four paw pads.
        for p in animal.patches:
            if p.material in ("horn","ear","eye","nose","bib"):
                p.limit=3
            if p.material=="horn":
                p.compact_root=p.compact_tip=True
                p.taper_from=3
        middle.update({"face":(4,6),"hide":(4,6),"bib":(2,4),"scute":(3,6),
                       "muzzle":(3,4),"eye":(3,4),"ear":(2,4),"nose":(2,3),"paw":(2,4),
                       "horn":(2,3),"foreleg":(4,4),"haunch":(4,4)})
        far.update(scute=(3,5),hide=(3,4),horn=(2,3),face=(3,6),muzzle=(3,3),eye=(2,3),nose=(2,3),
                   ear=(2,3),foreleg=(2,3),haunch=(2,3))
    else:
        animal.seat_legs({2:(.86,.92),3:(.67,.81)})
        trunk=id(animal.groups["upper"][0])
        brush=animal.groups["lower"][0]
        patch_minimums={2:{trunk:(4,7) if crest else (4,8)},
                        3:{trunk:(4,6),id(brush):(3,3)}}
        middle.update({"hide":(3,5) if crest else (4,6),"bib":(2,3) if crest else (3,3),
                       "nose":(2,3),"face":(3,6),"eye":(2,4),
                       "muzzle":(3,4),"ear":(2,3),"paw":(2,4)})
        # Spend the saved triangles on the flank and the two bends
        # that keep the tip of the brush inside both moving fins.
        for p in animal.patches:
            if p.material=="eye" or (p.material=="ear" and not crest):
                p.limit=3
            if p.material=="nose" and not crest:
                p.limit=3
            if p.material in ("foreleg","haunch"):
                p.convex_caps=True
            tail=any(p is panel for panel in animal.groups["lower"])
            point=p.material=="bib" and p.nrow==2
            if crest and (point or tail):
                p.limit=3
            if p.material in ("paw","foreleg","haunch") or point or tail:
                p.compact_root=p.compact_tip=True
                p.taper_from=2 if p.material=="paw" else 3
            if point:
                p.compact_root=False
                p.convex_caps=True
                patch_minimums[3][id(p)]=(1,3)
        brush.compact_root=False
        brush.convex_caps=True
        near.update(paw=(2,3),face=(4,6) if crest else (4,8),muzzle=(3,5),ear=(2,4),nose=(2,4),
                    bib=(2,4) if crest else (3,5),eye=(2,3) if crest else (3,4),
                    hide=(5,8),foreleg=(4,4),haunch=(4,4))
        middle.update(foreleg=(3,3),haunch=(2,3))
        far.update({"bib":(2,3),"eye":(2,3),"ear":(2,3),"nose":(2,3),"face":(3,6),"hide":(3,3),
                    "foreleg":(2,3),"haunch":(2,3)})
    export(animal,animal.groups,paint,[("idle2",65),("stun",37),("alert",31),
                                      ("call",54),("sniff",42),("shake",31)],
           {0:{"eye":(3,6),"ear":(2,4),"nose":(2,5),"face":(4,9),"muzzle":(3,6),
               "foreleg":(5,4),"haunch":(5,4),"paw":(2,3)},
            1:near,
            2:middle,3:far},patch_minimums=patch_minimums,compact=True,compact_from=2 if guard else 1,
           durations={"run":24,"attack":27,"die":45})


if __name__=='__main__':
    for guard in (False,True):build(guard)
    build(False,crest=True)
