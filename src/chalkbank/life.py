"""The shovel-footed spoil burrower, rack-sweeping hart and two quarry trades."""
from pathlib import Path
from dataclasses import replace
from functools import partial
from math import sin,pi
import sys,tomllib
import numpy as np
S=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(S/'npc'),str(S/'market')]
from fauna import Animal,Creature,Glb,PACKAGE,hierarchy,skin,layout,resolutions,write_part,assemble,bake,write_motion
from assetlib import lod_thresholds
from companions import paint as eye_paint
import residents,garments,workwear
from sculpt import fixed

class QuarryAnimal(Creature):
    def __init__(self,hart):
        self.key='ledge-hart' if hart else 'chalk-burrower'
        self.animal=Animal(2520 if hart else 755,2.4 if hart else .60,1.9 if hart else 1.04,
                          (146,102,68) if hart else (127,116,90),(216,204,170),'rack_sweep' if hart else 'spoil_shovel')
        self.rig=[];self.index={};self.patches=[];self.legs=[]
        self.joint('root',None,(0,0,0))
        h,w,l=(1.07,.28,.60) if hart else (.29,.23,.34)
        neck,head=(1.57,.67) if hart else (.28,.39)
        self.joint('trunk','root',(0,h,0));self.joint('neck','trunk',(0,h+.07,l*.56));self.joint('skull','neck',(0,neck,head))
        self.lobe('trunk','hide',(0,h,0),(w,w*1.08,l),2,24)
        self.tube('neck','ruff',[(0,h,l*.40),(0,(h+neck)/2,l*.73),(0,neck,head)],[(w*.76,w*.80),(w*.65,w*.68),(w*.45,w*.52)],1.6)
        self.lobe('skull','face',(0,neck,head),(w*.60,w*.62,w*.80),2)
        self.tube('skull','muzzle',[(0,neck,head+.06),(0,neck-.035,head+.18),(0,neck-.06,head+.28)],[(w*.53,w*.40),(w*.40,w*.34),(.055,.049)],1.65)
        for side in (-1,1):
            self.lobe('skull','eye',(side*w*.49,neck+.032,head+.10),(.031,.027,.031),2,10,1)
            self.point('skull','ear',(side*w*.36,neck+.06,head-.04),(side*w*1.01,neck+(.26 if hart else .095),head-.15),.069 if hart else .044)
            for i,z in enumerate((l*.61,-l*.58)):
                fx=side*(w*.85 if hart else w*1.25)
                foot=(fx,.074,z+(.07 if i==0 else -.03))
                joint=f'leg_{side}_{i}'
                self.limb(joint,[(side*w*.67,h,z),(fx,h*(.51 if hart else .62),z+(.18 if i else -.06)),foot],w*(.33 if hart else .41))
                if not hart and i==0:
                    self.tube(joint+'_knee','shovel',[foot,(fx+side*.045,.055,z+.15),(fx+side*.059,.035,z+.22)],[(.061,.051),(.113,.038),(.095,.019)],2,10)
                    for j in (-1,0,1):self.point(joint+'_knee','claw',(fx+side*.053+j*.051,.045,z+.18),(fx+side*.076+j*.060,.024,z+.28),.024)
            if hart:
                rack=[(side*.10,neck+.10,head-.04),(side*.29,1.90,.56),(side*.54,2.04,.40),(side*.72,2.16,.23),(side*.85,2.39,.12)]
                self.tube('skull','antler',rack,[(.058,.06),(.061,.057),(.053,.052),(.038,.041),(.008,.008)],2.1,12)
                for j in (1,2,3):
                    x,y,z=rack[j]
                    self.point('skull','antler',(x,y,z),(x+side*.09,y+.25+j*.025,z+.15),.041)
        self.point('trunk','ear',(0,h+.10,-l*.75),(0,h+.23,-l-.14),w*.41)
    def motion(self,action,t,stance):
        if action!=self.animal.special:return super().motion(action,t,stance)
        pose,dy=super().motion('idle',t,stance);p=sin(pi*t)**2
        if action=='rack_sweep':
            swing=sin(2*pi*t)*p
            pose[self.index['neck']]=(-.43*p,1.14*swing);pose[self.index['skull']]=(.28*p,.42*swing);pose[self.index['trunk']]=(.14*p,.33*swing)
        else:
            for side in (-1,1):
                pose[self.index[f'leg_{side}_0']]=(-.93*sin(2*pi*t)*p,.34*side*p)
            pose[self.index['neck']]=(.44*p,0)
        return pose,dy-.08*p
def pelt(a,p,s,t,rest,xyz,n):
    if p.material=='eye':return eye_paint(a,p,s,t,rest,xyz,n)
    x,y,z=np.moveaxis(xyz,-1,0)
    shade=.78+.21*n[...,1]+.085*n[...,2]
    fibre=np.sin(180*x+71*y+17*z+2*np.sin(18*z+y*9))
    shade+=.085*np.maximum(fibre,0)**5*(.6+.4*np.cos(99*z-42*x))
    base=np.array(a.hide);wear=np.clip(.37*n[...,1]+.16*np.cos(11*z+2*y),0,.5)
    if p.material in ('antler','shovel','claw'):
        base=np.array((137,113,84) if p.material=='antler' else (103,91,73));wear=.12+.64*t**2;shade+=.075*np.cos(48*s+4*t)
    elif p.material in ('leg','foot','muzzle'):base=base*.65
    rgb=base+(np.array([220,209,178])-base)*np.asarray(wear)[...,None]
    return rgb*shade[...,None]
def animal(hart):
    c=QuarryAnimal(hart);a=c.animal;prefix='npc/'+c.key;d=PACKAGE/prefix;d.mkdir(parents=True,exist_ok=True)
    g=Glb();g.doc.update(nodes=hierarchy(c.rig),scenes=[{'nodes':[0]}],scene=0);skin(g,c.rig);g.write(d/'creature.skel.glb')
    if not hart:
        # Across the quarry the four shoulder masses and the two shovel blades
        # carry the silhouette. Tiny ears and individual wrist links merge.
        for patch in c.patches:
            if patch.material in ('leg','ear','ruff','muzzle'):
                patch.limit=min(2,patch.limit)
    chart=layout(c.patches)
    levels=[resolutions({'upper':c.patches},max(1,i),int(a.budget*f),{'face':(2,5),'hide':(3,7),'shovel':(2,5),'eye':(2,4)} if i<2 else {'hide':(2,4)}) for i,f in enumerate((1,.60,.30,.13))]
    write_part(d/'body.part.glb',prefix+'/hide.ktx2',c.rig,lambda i:assemble(c.patches,chart,levels[i]))
    bake(d/'hide.png',a,c.patches,chart,painter=pelt)
    clips=[('idle',54),('walk',32),('run',24),('attack',27),('attack2',30),('hit',19),('die',45),(a.special,42)]
    write_motion(d,c.rig,((n,n,f,None) for n,f in clips),c.motion,starter=True)
    (d/'creature.cschr').write_text(f'skeleton="{prefix}/creature.skel.glb"\ntimeline="{prefix}/base.timeline.glb"\nclips="{prefix}/base.csclips"\n[lod]\nthresholds={lod_thresholds(prefix + "/creature.skel.glb")}\n[parts]\nupper="{prefix}/body.part.glb"\n')
def worker(slug,trade,*,cloth=None,accessory=None,material_painter=None):
    # The fitted trade rigs already have a seven-clip work cycle. All dressed
    # surfaces share one chart, including the tools, face and bare fingers.
    base=residents.RESIDENTS[trade]
    person=replace(base,cloth=cloth or ((68,95,111) if trade=='quest-giver' else (130,91,66)),trim=(190,181,142),hair=(91,78,67))
    body=workwear.fit(trade,replace(residents.BODIES[person.base],hair_colour=person.hair))
    w=residents.Workshop(body);workwear.dress(w,trade)
    w.slot='upper'
    if accessory:accessory(w,trade)
    for h in (() if accessory else (1.11,1.17)):w.tube([(-.08,h,.148,.082,.014),(-.08,h+.018,.152,.081,.014)],10,'survey-bar',fixed(8),1.4)
    patches=sum(w.slots.values(),[])
    for p in patches:
        if p.material in ('finger','toe','strand','plait','strap','accent'):p.limit=1
    def painter(body,p,s,t,rest,xyz,n):
        if material_painter:
            painted=material_painter(p,s,t,n)
            if painted is not None:return painted
        if p.material=='survey-bar':return np.array([205,190,146])*(.84+.14*n[...,1])[...,None]
        rgb=garments.paint(person,body,p,s,t,rest,xyz,n)
        if p.material in ('apron','tabard','glove','canvas','quilt'):
            dust=np.clip(.26-.23*t+.065*np.cos(14*s+2*t),0,.31)
            rgb=rgb*(1-dust[...,None])+np.array([207,198,175])*dust[...,None]
        return rgb
    prefix='npc/'+slug;d=PACKAGE/prefix;d.mkdir(parents=True,exist_ok=True)
    rig=tuple((name,parent,tuple(body.bind(pos,arm=i>=12))) for i,(name,parent,pos) in enumerate(residents.RIG))
    levels=[resolutions({'upper':patches},max(1,i),int(1630*f)) for i,f in enumerate((1,.60,.30,.13))]
    chart=layout(patches);write_part(d/'body.part.glb',prefix+'/work-clothes.ktx2',rig,lambda i:assemble(patches,chart,levels[i]))
    bake(d/'work-clothes.png',body,patches,chart,painter=painter)
    source=tomllib.loads((PACKAGE/'npc'/trade/'resident.cschr').read_text())
    (d/'resident.cschr').write_text(''.join(f'{k}="{source[k]}"\n' for k in ('skeleton','timeline','clips'))+f'[lod]\nthresholds={lod_thresholds(source["skeleton"])}\n[parts]\nupper="{prefix}/body.part.glb"\n')
if __name__=='__main__':
    animal(False);animal(True);worker('cut-reader','quest-giver');worker('kiln-hand','smith')
