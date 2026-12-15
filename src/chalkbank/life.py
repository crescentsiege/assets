"""The shovel-footed spoil burrower, rack-sweeping hart and two quarry trades."""
from pathlib import Path
from dataclasses import replace
from math import sin,cos,pi
import sys,tomllib
import numpy as np
S=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(S/'npc'),str(S/'market')]
from fauna import Animal,PACKAGE,layout,resolutions,write_part,assemble,bake
from assetlib import lod_thresholds
from companions import paint as eye_paint
import residents,garments,workwear
from counter import layers
import fieldwear
from sculpt import fixed

from stride import Runner
from articulation import export


class QuarryAnimal(Runner):
    def __init__(self,hart):
        self.key='ledge-hart' if hart else 'chalk-burrower'
        self.animal=Animal(2690 if hart else 796,2.4 if hart else .60,1.9 if hart else 1.04,
                          (146,102,68) if hart else (127,116,90),(216,204,170),'rack_sweep' if hart else 'spoil_shovel')
        self.rig=[];self.index={};self.patches=[]
        self.joint('root',None,(0,0,0))
        h,w,l=(1.07,.28,.60) if hart else (.29,.23,.34)
        neck,head=(1.57,.67) if hart else (.28,.39)
        self.h=h
        self.hart=hart
        self.fall_depth=.421 if hart else .119
        self.groups={"upper":[],"head":[],"lower":[],"hands":[],"feet":[]}
        self.joint('trunk','root',(0,h,0));self.joint('neck','trunk',(0,h+.07,l*.56));self.joint('skull','neck',(0,neck,head))
        self.lobe('trunk','hide',(0,h,0),(w,w*1.08,l),2,24)
        self.tube('neck','ruff',[(0,h,l*.40),(0,(h+neck)/2,l*.73),(0,neck,head)],[(w*.76,w*.80),(w*.65,w*.68),(w*.45,w*.52)],1.6)
        self.groups["upper"].extend(self.patches)
        self.lobe('skull','face',(0,neck,head),(w*.60,w*.62,w*.80),2)
        self.tube('skull','muzzle',[(0,neck,head+.06),(0,neck-.035,head+.18),(0,neck-.06,head+.28)],[(w*.53,w*.40),(w*.40,w*.34),(.055,.049)],1.65)
        self.joint("jaw","skull",(0,neck-.072,head+.066))
        self.lobe("jaw","jaw",(0,neck-.115,head+.158),(w*.33,.042,.115),1.28,12,2)
        self.lobe("skull","nose",(0,neck-.039,head+.264),(.069,.041,.037),1.35,10,2)
        for side in (-1,1):
            self.lobe('skull','eye',(side*w*.49,neck+.032,head+.10),(.031,.027,.031),2,10,1)
            ear=f"ear_{side}"
            self.joint(ear,"skull",(side*w*.36,neck+.06,head-.04))
            self.point(ear,'ear',(side*w*.36,neck+.06,head-.04),(side*w*1.01,neck+(.26 if hart else .095),head-.15),.069 if hart else .044)
            self.patches[-1].limit=2
            if hart:
                rack=[(side*.10,neck+.10,head-.04),(side*.29,1.90,.56),(side*.54,2.04,.40),(side*.72,2.16,.23),(side*.85,2.39,.12)]
                self.tube('skull','antler',rack,[(.058,.06),(.061,.057),(.053,.052),(.038,.041),(.008,.008)],2.1,12)
                for j in (1,2,3):
                    x,y,z=rack[j]
                    self.point('skull','antler',(x,y,z),(x+side*.09,y+.25+j*.025,z+.15),.041)
        self.groups["head"].extend(self.patches[2:])
        # The short white tail rises from the rump, twisting at the tip.
        start=len(self.patches)
        line=[(0,h+w*(.22+.55*t),-l*(.74+.59*t)) for t in np.linspace(0,1,7)]
        for i in range(3):
            self.joint(f"brush_{i}","trunk" if not i else f"brush_{i-1}",line[2*i])
        self.tube("brush_0","flag",line,[(w*r,w*r*.83) for r in (.31,.33,.35,.36,.31,.19,.038)],1.3)
        tail=self.patches[-1]
        tail.rest=tail.xyz.copy()
        tail.rest[...,1]=np.arange(7)[:,None]
        def weights(row):
            j=self.index["brush_0"]+int(row>3)
            return (j,j+1),(0,0,.5,1,.5,1,1)[round(row)]
        tail.skin=weights
        self.groups["lower"].extend(self.patches[start:])
        self.legs_and_paws(w*(1.06 if hart else 1.31),l*.61,h,w*(.294 if hart else .344),
                           .066 if hart else .036)
        if not hart:
            for side in (-1,1):
                wrist=f"leg_{side}_0_pad"
                x,y,z=self.chains[f"leg_{side}_0"][-1]
                start=len(self.patches)
                self.tube(wrist,"shovel",[(x,y+.014,z),(x+side*.045,y+.013,z+.082),
                                          (x+side*.065,y+.004,z+.172)],
                          [(.039,.058),(.039,.113),(.023,.099)],2,10)
                for j in (-1,0,1):
                    self.point(wrist,"claw",(x+side*.06+j*.053,y+.013,z+.142),
                               (x+side*.071+j*.063,y-.016,z+.24),.024)
                self.groups["hands"].extend(self.patches[start:])

    def motion(self,action,t,name):
        p=sin(pi*t)**2
        wave=sin(2*pi*t)
        rest=name==self.animal.special or (not self.hart and name in ("sniff","stun","die"))
        pose,dy=super().motion(action,t,"idle" if rest else name)
        if name=="rack_sweep":
            pose[self.index["neck"]]=(.64*p,1.21*wave*p)
            pose[self.index["skull"]]=(.26*p,.51*wave*p,.38*wave*p)
        if not self.hart:
            if name in ("attack","attack2"):
                pose[self.index["jaw"]]=(.30*p,0)
                pose[self.index["neck"]]=(-.09*p,.19*p*(1 if name=="attack" else -1))
            if name=="spoil_shovel":
                pose[self.index["neck"]]=(.17*p,.18*wave*p)
            elif name=="sniff":
                pose[self.index["neck"]]=(.23*p,.45*wave*p)
            elif name=="stun":
                pose[self.index["skull"]]=(.16*p,.15*wave*p,.39*wave*p)
            elif name=="die":
                slump=t*t*(3-2*t)
                dy=-self.h*self.fall_depth*slump
                pose[self.index["neck"]]=(.18*slump,.72*slump)
                pose[self.index["skull"]]=(.07*slump,.36*slump,.62*slump)
            for limb,(side,rear,hip,knee,ankle,paw) in self.chains.items():
                if name=="die" or (name=="spoil_shovel" and not rear):
                    if name=="die":
                        lift,travel=0,.06*slump
                    else:
                        lift=.103*p*(.58+.42*sin(4*pi*t+side*.67))
                        travel=.104*p*cos(4*pi*t+side*.67)
                    upper,lower=self.solve(hip,knee,ankle,lift-dy,travel)
                    pose[self.index[limb]]=(upper,0)
                    pose[self.index[limb+"_knee"]]=(lower,0)
                    pose[self.index[limb+"_ankle"]]=(-upper-lower,0)
                    pose[self.index[limb+"_pad"]]=(-lift*2,side*lift)
                elif not rear:
                    # The long blade must clear the floor on the return stroke.
                    pitch,*_=pose[self.index[limb+"_pad"]]
                    pose[self.index[limb+"_pad"]]=(-.68*pitch,0)
        return pose,dy


def pelt(a,p,s,t,rest,xyz,n):
    if p.material=='eye':return eye_paint(a,p,s,t,rest,xyz,n)
    x,y,z=np.moveaxis(xyz,-1,0)
    shade=.78+.21*n[...,1]+.085*n[...,2]
    fibre=np.sin(180*x+71*y+17*z+2*np.sin(18*z+y*9))
    shade+=.085*np.maximum(fibre,0)**5*(.6+.4*np.cos(99*z-42*x))
    base=np.array(a.hide);wear=np.clip(.37*n[...,1]+.16*np.cos(11*z+2*y),0,.5)
    if p.material in ('antler','shovel','claw'):
        base=np.array((137,113,84) if p.material=='antler' else (103,91,73));wear=.12+.64*t**2;shade+=.075*np.cos(48*s+4*t)
    elif p.material in ('paw','nose','jaw'):
        base=np.array((47,40,38))
        wear=.18*np.abs(n[...,1])
        if p.material=='paw' and a.special=='rack_sweep':
            shade*=1-.61*np.exp(-((abs(x)-.245)/.009)**2)
    elif p.material=='flag':
        wear=.90*t+.09
    elif p.material=='hide' and a.special=='rack_sweep':
        spots=np.cos(z*49+2*np.sin(13*y))*np.cos(48*y+3*np.sin(z*11))
        wear+=.45*(spots>.68)*(y>1.03)
    elif p.material in ('foreleg','haunch','muzzle'):
        base=base*.76
    rgb=base+(np.array([220,209,178])-base)*np.asarray(wear)[...,None]
    return rgb*shade[...,None]


def animal(hart):
    c=QuarryAnimal(hart)
    near={"face":(3,5),"haunch":(3,3),"foreleg":(3,3),"flag":(4,3),"eye":(2,3)}
    middle={"face":(2,4),"haunch":(2,3),"foreleg":(2,3),"hide":(3,5)}
    far={"hide":(3,5),"face":(3,4),"antler":(4,4)}
    if hart:
        c.seat_legs({3:(.81,.9)})
        for p in c.patches:
            if p.material in ("eye","ear","nose"):
                p.limit=3
            if p.material in ("antler","foreleg","haunch","flag","ear"):
                p.convex_caps=True
        middle.update(hide=(6,12),face=(6,10),ear=(2,5),eye=(3,4),nose=(3,5),flag=(5,5),
                      ruff=(2,8),muzzle=(3,6),paw=(3,5),antler=(4,5),foreleg=(5,6),haunch=(5,6))
        far.update(hide=(5,8),face=(5,8),ear=(2,3),eye=(2,4),nose=(2,3),flag=(3,3),
                   ruff=(2,5),muzzle=(2,4),paw=(2,4))
    else:
        # Keep the short ears and broad digging pads distinct from
        # the tapered snout when the individual claws disappear.
        for p in c.patches:
            if p.material in ("eye","nose","ear"):
                p.limit=3
            if p.material in ("foreleg","haunch"):
                # A broad hip cap meets the eight-sided trunk even at full extension.
                p.compact_tip=True
                p.taper_from=3
            if p.material in ("paw","ear","flag","ruff","muzzle","shovel"):
                p.compact_root=p.compact_tip=True
        near.update(hide=(5,7),ruff=(2,5),face=(4,6),eye=(2,4),paw=(2,3),
                    muzzle=(2,3),shovel=(2,4))
        middle.update(face=(4,6),haunch=(3,3),foreleg=(3,3),hide=(5,7),eye=(2,4),
                      ear=(2,3),ruff=(2,4),flag=(3,4),nose=(2,4),jaw=(2,4),
                      muzzle=(2,5),shovel=(2,5),paw=(2,4))
        far.update(hide=(3,8),face=(3,6),eye=(2,4),ear=(2,3),nose=(2,3),foreleg=(1,4),haunch=(1,4),
                   flag=(2,3),muzzle=(2,3),shovel=(2,4))
    export(c,c.groups,pelt,[("idle2",63),("stun",37),("alert",36),
                            ("call",51),("sniff",52),("shake",34)],
           {0:{"face":(4,7),"eye":(2,4),"foreleg":(5,4),"haunch":(5,4),"flag":(6,3),
               "shovel":(2,5),"paw":(2,3),"antler":(4,6),"hide":(4,8)},
            1:near,
            2:middle,3:far},compact=hart,compact_from=2,durations={"run":24,"attack":27,"die":45})


def worker(slug,trade,*,cloth=None,accessory=None,material_painter=None):
    base=residents.RESIDENTS[trade]
    person=replace(base,cloth=cloth or ((68,95,111) if trade=='quest-giver' else (130,91,66)),trim=(190,181,142),hair=fieldwear.TRADES[slug][0])
    body=workwear.fit(trade,replace(residents.BODIES[person.base],hair_colour=person.hair))
    w=residents.Workshop(body);workwear.dress(w,trade)
    w.slot='upper'
    if accessory:accessory(w,trade)
    fieldwear.headwear(w,slug)
    patches=sum(w.slots.values(),[])
    for p in patches:
        if p.material in ('finger','toe','strand','plait','strap','accent'):p.limit=1
    for group in w.slots.values():
        max(group,key=lambda p:p.width*p.height).limit=3
    def fabric(body,p,s,t,rest,xyz,n):
        if material_painter:
            painted=material_painter(p,s,t,n)
            if painted is not None:return painted
        rgb=garments.paint(person,body,p,s,t,rest,xyz,n)
        if p.material in ('apron','tabard','glove','canvas','quilt'):
            dust=np.clip(.26-.23*t+.065*np.cos(14*s+2*t),0,.31)
            rgb=rgb*(1-dust[...,None])+np.array([207,198,175])*dust[...,None]
        return rgb
    def painter(body,p,s,t,rest,xyz,n):
        rgb = fabric(body,p,s,t,rest,xyz,n)
        return fieldwear.dye(slug,p.material,rgb,s,t,rest,n)
    prefix='npc/'+slug;d=PACKAGE/prefix;d.mkdir(parents=True,exist_ok=True)
    rig=tuple((name,parent,tuple(body.bind(pos,arm=i>=12))) for i,(name,parent,pos) in enumerate(residents.RIG))
    levels=[resolutions({'body':patches},max(1,i),int(1630*f),
                        {'face':(9,16) if i==0 else (5,10),'nosepad':(2,6),'horn':(2,5),'field-cap':(3,10),'rushes':(3,12),'tape':(1,10),
                         'crest':(2,4),'shoulder-wrap':(3,9),'rim':(1,7),'glass':(1,7),'reed-hat':(3,11)} if i<2 else {})
            for i,f in enumerate((1,.60,.30,.13))]
    parts=layers(prefix,body,w.slots,rig,levels,painter,"work-clothes")
    source=tomllib.loads((PACKAGE/'npc'/trade/'resident.cschr').read_text())
    (d/'resident.cschr').write_text(''.join(f'{k}="{source[k]}"\n' for k in ('skeleton','timeline','clips'))+f'collision="{prefix}/body.part.glb"\n[lod]\nthresholds={lod_thresholds(source["skeleton"])}\n[parts]\n{parts}')
if __name__=='__main__':
    animal(False);animal(True);worker('cut-reader','quest-giver');worker('kiln-hand','smith')
