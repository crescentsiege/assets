"""Fanfoot skaters sift the shallow salt benches with a plated rake-shaped snout."""
from math import pi, sin
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/npc'))
from fauna import Animal, paint
from articulation import export
from stride import Runner


class Fanfoot(Runner):
    fall_depth = .436

    def __init__(self):
        self.key = 'fanfoot-skater'
        self.animal = Animal(1788, 1.12, 2.27, (109,102,99), (196,166,134), 'heel_sweep')
        self.rig, self.index, self.patches = [], {}, []
        self.h = .61
        self.joint('root',None,(0,0,0))
        self.joint('trunk','root',(0,.61,0))
        self.joint('neck','trunk',(0,.64,.33))
        self.joint('skull','neck',(0,.62,.56))
        self.lobe('trunk','flank',(0,.63,-.06),(.255,.205,.52),2.1,20)
        self.tube('neck','flank',[(0,.62,.19),(0,.67,.37),(0,.60,.57)],
                  [(.19,.15),(.153,.13),(.12,.095)],1.6)
        self.lobe('skull','head',(0,.62,.59),(.185,.145,.20),1.8,16)
        self.tube('skull','rake',[(0,.59,.68),(0,.55,.82),(0,.52,.90)],
                  [(.13,.08),(.195,.058),(.17,.027)],1.9,16)
        self.joint('jaw','skull',(0,.536,.69))
        self.tube('jaw','rake',[(0,.522,.68),(0,.483,.80),(0,.49,.875)],
                  [(.103,.048),(.155,.033),(.12,.016)],1.3,12,3)
        for tooth in (-3,-1,1,3):
            x = tooth*.042
            self.point('skull','rake',(x,.524,.872),(x,.493,.978-.009*abs(tooth)),.030)
            self.patches[-1].limit=2
        for sign in (-1,1):
            self.lobe('skull','socket',(sign*.145,.68,.65),(.066,.058,.066),limit=2)
            eye=f"eye_{sign}"
            self.joint(eye,"skull",(sign*.174,.692,.67))
            self.lobe(eye,'eye',(sign*.174,.692,.67),(.049,.047,.043),1.51,12,2)
            # The two small gill flaps lift as the large sails tuck away.
            flap=f"ear_{sign}"
            self.joint(flap,"skull",(sign*.132,.622,.565))
            self.tube(flap,"sail",[(sign*.121,.625,.583),(sign*.181,.614,.511),(sign*.215,.583,.421)],
                      [(.036,.057),(.047,.074),(.013,.018)],1.22,10,2)
        self.groups={"upper":self.patches[:2],"head":self.patches[2:],"lower":[],"hands":[],"feet":[]}
        line=[(0,.61,-.39),(0,.587,-.493),(0,.56,-.57),(0,.553,-.68),
              (0,.56,-.76),(0,.60,-.89),(0,.70,-1.09)]
        for i in range(3):
            self.joint(f"brush_{i}","trunk" if not i else f"brush_{i-1}",line[2*i])
        self.tube("brush_0","tail-hide",line,[(.15,.12),(.14,.106),(.13,.09),(.095,.08),
                                              (.071,.068),(.145,.046),(.027,.018)],1.56)
        tail=self.patches[-1]
        tail.rest=tail.xyz.copy()
        tail.rest[...,1]=np.arange(7)[:,None]
        def weights(row):
            j=self.index["brush_0"]+int(row>3)
            return (j,j+1),(0,0,.5,1,.5,1,1)[round(row)]
        tail.skin=weights
        self.groups["lower"].append(tail)
        for sign in (-1,1):
            self.joint(f'sail_{sign}','trunk',(sign*.14,.72,-.14))
            # A pair of collapsible sail lobes leaves a clear notch down the back.
            self.tube(f'sail_{sign}','sail',
                      [(sign*.16,.68,-.06),(sign*.23,.79,-.12),(sign*.29,.97,-.19),(sign*.34,1.07,-.24)],
                      [(.042,.28),(.058,.28),(.045,.17),(.012,.042)],1.7,12)
            self.groups["upper"].append(self.patches[-1])
        def webbing(leg,pad,group):
            x,y,z=pad
            for toe in (-1,0,1):
                key=f"{leg}_web_{toe}"
                base=(x+toe*.041,y,z+.066)
                self.joint(key,leg+"_pad",base)
                self.tube(key,"web",[base,(x+toe*.082,.038,z+.148),
                                     (x+toe*.127,.024,z+.24-abs(toe)*.041)],
                          [(.035,.029),(.031,.023),(.013,.012)],1.26,8,2 if toe else 3)
                # At the far level the web tapers to a point at each end.
                # Seat its root in the pad and let the outer ring fan out.
                patch=self.patches[-1]
                patch.rest=patch.xyz.copy()
                patch.rest[...,1]=np.arange(3)[:,None]
                patch.root_anchors={3:(self.index[leg+"_pad"],(x+toe*.017,y,z+.026))}
                group.append(patch)
        self.legs_and_paws(.404,.30,self.h,.074,.048,webbing,root_inset=(.17,.135))

    def motion(self,action,t,name):
        wave=sin(2*pi*t)
        p=sin(pi*t)**2
        sweep=p if name=="heel_sweep" else 0
        pose,rise=super().motion(action,t,"idle" if name in ("heel_sweep","sniff") else name)
        if name=="sniff":
            pose[self.index["neck"]]=(.41*p,.31*wave)
        if name=="heel_sweep":
            pose[self.index["trunk"]]=(0,-.57*sweep)
            pose[self.index["neck"]]=(.21*sweep,.36*sweep)
        for side in (-1,1):
            pose[self.index[f"sail_{side}"]]=(.11*wave,side*(.10+.43*sweep),-side*(.49*sweep+.081*wave))
            pose[self.index[f"eye_{side}"]]=(.1*wave,side*.19*p+.24*wave)
        for i in range(3):
            pose[self.index[f"brush_{i}"]]=(.091*p,.31*sin(2*pi*t-.61*i)+.41*sweep)
        for leg,(side,rear,hip,knee,ankle,pad) in self.chains.items():
            if rear and side==1 and name=="heel_sweep":
                a,b=self.solve(hip,knee,ankle,.18*sweep-rise,.23*sweep)
                pose[self.index[leg]]=(a,.79*sweep)
                pose[self.index[leg+"_knee"]]=(b,0)
                pose[self.index[leg+"_ankle"]]=(-a-b,0)
            curl=pose[self.index[leg+"_pad"]][0]
            pose[self.index[leg+"_pad"]]=(-.21*curl,0)
            for toe in (-1,0,1):
                pitch=-.12*curl+.018*toe*wave
                fan=toe*(.19*sweep-.13*curl+.054*wave)
                pose[self.index[f"{leg}_web_{toe}"]]=(pitch,fan)
        return pose,rise


def stripes(animal, patch, s, t, rest, xyz, normal):
    if patch.material=="eye":
        x,y,z=np.moveaxis(xyz,-1,0)
        pupil=((z-.686)/.024)**2+((y-.692)/.034)**2
        colour=np.where((pupil<1)[...,None],[26,36,35],[227,174,84])
        return np.where(((z>.694)&(y>.71)&(pupil<1))[...,None],[249,227,189],colour)
    if patch.material not in ('flank','head','rake','sail','tail-hide','vane','paw','web'):
        return paint(animal,patch,s,t,rest,xyz,normal)
    x,y,z = np.moveaxis(xyz,-1,0)
    base = np.zeros_like(xyz) + [119, 123, 128]
    if patch.material in ('sail','vane'):
        base[:] = [122, 77, 61]
        ridge = np.exp(-((np.sin(31*z+12*y))/.25)**2)
        base += ridge[...,None]*[96,89,64]
        margin = np.clip((y-.87)*7,0,1)
        base += margin[...,None]*[28,35,21]
        base += np.clip((y-.78)*3.6,0,1)[...,None]*[21,15,12]
    elif patch.material in ('paw','web','rake'):
        base[:] = [177,139,103]
        base += (.5+.5*np.cos(x*60))[:,:,None]*[24,18,14]
    else:
        band = np.exp(-((np.cos(z*14+abs(x)*4))/.31)**2)
        base -= band[...,None]*[43,40,32]
        shoulder = np.clip((y-.56)*4,0,1) * np.clip((z+.62)*2,0,1)
        base += shoulder[...,None]*[-23,10,2]
        base += np.clip((.63-y)*8,0,1)[...,None]*[51,43,29]
    if patch.material=="tail-hide":
        band=np.clip((-z-.74)*8,0,1)
        base+=(np.array([175,112,72])-base)*band[...,None]
    return base*(.90+.18*normal[...,1]+.10*normal[...,2])[...,None]


def comb_icon():
    tile=Image.new('RGBA',(128,128));d=ImageDraw.Draw(tile)
    d.rounded_rectangle((4,4,123,123),radius=14,fill='#343b40',outline='#bcab87',width=5)
    d.polygon([(24,90),(46,48),(66,31),(86,26),(103,33),(75,57),(50,100),(31,105)],
              fill='#c9ac83',outline='#4f453d',width=4)
    for i in range(5):
        x,y=48+i*9,66-i*7
        d.polygon([(x,y),(x+12,y-6),(x+20,y+10),(x+17,y+18)],
                  fill='#ded2ae',outline='#816e56',width=2)
    d.line([(29,95),(53,52),(79,34)],fill='#f4dfbe',width=4)
    tile.resize((32,32),Image.Resampling.LANCZOS).save(ROOT/'package/ui/hushsalt/rake-comb.png')


if __name__=='__main__':
    skater=Fanfoot()
    # Keep the socket, iris and lifted gill flaps at distance.
    # Keep the three toes on each foot through the last switch.
    for p in skater.patches:
        if p.material in ("eye","socket","sail","web"):
            p.limit=3
        if p.material in ("sail","tail-hide","rake","web"):
            p.compact_root=p.compact_tip=True
            p.taper_from=3
            if p.material=="sail" and p.nrow==2:
                p.taper_from=2
            if p.material=="rake" and p.limit==2:
                p.compact_root=False
                p.taper_from=2
    export(skater,skater.groups,stripes,[("idle2",63),("stun",41),("alert",36),
                                          ("call",54),("sniff",51),("shake",36)],
           {0:{"eye":(3,6),"head":(5,8),"rake":(2,5),"foreleg":(5,5),"haunch":(5,5),
               "web":(2,4),"tail-hide":(6,5),"sail":(3,6)},
            1:{"eye":(2,4),"head":(5,8),"socket":(2,3),"web":(2,3),"foreleg":(5,5),"haunch":(5,5),
               "tail-hide":(6,5),"flank":(6,9),"sail":(3,5),"rake":(2,3),"paw":(2,4)},
            2:{"foreleg":(5,4),"haunch":(5,4),"sail":(3,4),"tail-hide":(4,4),
               "head":(4,7),"flank":(4,6),"paw":(2,4),"eye":(3,4),"socket":(3,4)},
            3:{"flank":(4,6),"head":(4,6),"sail":(3,4),"tail-hide":(4,4),
               "web":(2,3),"foreleg":(2,3),"haunch":(2,3),"eye":(2,4),"socket":(2,3),"rake":(2,4)}},
           compact=True,compact_from=2)
    comb_icon()
