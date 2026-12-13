"""Wick Otter and Sillback: a low swimming mustelid and a shield-backed gate sentinel."""
from pathlib import Path
import sys
import numpy as np
from math import sin,pi
S=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(S/'npc'))
from fauna import Animal,Creature,Glb,PACKAGE,hierarchy,skin,layout,resolutions,write_part,assemble,bake,write_motion
from assetlib import lod_thresholds
class FerryAnimal(Creature):
    def __init__(self,guard,crest=False):
        self.key='sillback' if guard else 'wick-otter';self.guard=guard
        self.animal=Animal(1670 if guard else 752,1.13 if guard else .47,1.9 if guard else 1.28,
                          (84,104,91) if guard else (104,74,53),(206,166,92) if guard else (204,175,132),
                          'brace_gate' if guard else 'salvage_dive')
        if crest:
            self.key = 'tidecrest-otter'
            self.animal = Animal(752, .52, 1.34, (48, 93, 103), (218, 208, 164), 'tide_dive')
        self.rig=[];self.patches=[];self.index={};self.legs=[];self.joint('root',None,(0,0,0))
        w,h,l=(.33,.55,.52) if guard else (.145,.23,.30);head=.58 if guard else .38
        self.joint('trunk','root',(0,h,0));self.joint('neck','trunk',(0,h*1.12,l*.70));self.joint('skull','neck',(0,h*1.19,head))
        self.lobe('trunk','hide',(0,h,0),(w,w*.86,l),2)
        self.lobe('neck','bib',(0,h*1.09,l*.70),(w*.66,w*.72,w*1.10),1.3)
        self.lobe('skull','face',(0,h*1.22,head),(w*.83,w*.72,w*.92),1.8)
        self.lobe('skull','muzzle',(0,h*1.13,head+w*.66),(w*.61,w*.35,w*.69),1.7)
        self.lobe('skull','nose',(0,h*1.23,head+w*1.12),(w*.34,w*.19,w*.30),1.75)
        for side in (-1,1):
            self.lobe('skull','eye',(side*w*.57,h*1.365,head+w*.50),(w*.19,w*.17,w*.18),1.75,12,2)
            self.lobe('skull','ear',(side*w*.67,h*1.58,head-w*.26),(w*.24,w*.27,w*.16),1.35,12,2)
            for i,z in enumerate((l*.61,-l*.64)):
                self.limb(f'leg_{side}_{i}',[(side*w*.68,h,z),(side*w*1.02,h*.45,z-.045),
                          (side*w*1.13,.045,z+.045)],w*.47)
        self.joint('tail','trunk',(0,h*.85,-l*.74));self.joint('tail_tip','tail',(0,h*.58,-l*1.61))
        for joint,ys,zs,rads in [('tail',[.85,.71,.58],[-.74,-1.18,-1.61],[.52,.41,.29]),('tail_tip',[.58,.43,.40],[-1.61,-2,-2.31],[.29,.16,.025])]:
            self.tube(joint,'hide',[(0,h*y,l*z) for y,z in zip(ys,zs)],[(r*w,r*w*.83) for r in rads],1.5)
        if crest:
            for side in (-1, 1):
                self.lobe('tail_tip', 'bib', (side*.067,.10,-.565), (.100,.030,.142), 1.4, limit=2)
                self.point('skull', 'bib', (side*.055,.311,.349), (side*.104,.428,.240), .044)
                self.patches[-1].limit = 2
        if guard:
            for i in range(4):
                z=-.36+i*.22;r=w*(.86+.20*sin(i*pi/3))
                self.lobe('trunk','scute',(0,h+.20,z),(r,.22,.20),1.25,12)
                for side in (-1,1):self.point('trunk','horn',(side*r*.65,h+.31,z),(side*r*1.22,h+.47,z-.09),.071)
            self.lobe('skull','scute',(0,h*1.52,head-.03),(.24,.12,.20),1.5,12)
    def motion(self,action,t,stance):
        if action!=self.animal.special:return super().motion(action,t,stance)
        pose,dy=super().motion('idle',t,stance);pulse=sin(pi*t)**2
        if self.guard:
            pose[self.index['trunk']]=(.19*pulse,0);pose[self.index['neck']]=(-.43*pulse,.25*pulse);dy-=.105*pulse
        else:
            pose[self.index['trunk']]=(.64*sin(2*pi*t)*pulse,0);pose[self.index['neck']]=(.44*pulse,.22*pulse);dy+=.15*sin(2*pi*t)*pulse
        return pose,dy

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
    c=FerryAnimal(guard,crest);a=c.animal;prefix='npc/'+c.key;dest=PACKAGE/prefix;dest.mkdir(exist_ok=True,parents=True)
    g=Glb();g.doc.update(nodes=hierarchy(c.rig),scenes=[{'nodes':[0]}],scene=0);skin(g,c.rig);g.write(dest/'creature.skel.glb')
    chart=layout(c.patches)
    # A two-pole lobe collapses to a needle with a single longitudinal span.
    # Reserve a middle ring around the small facial features before distributing detail.
    levels=[]
    for i,f in enumerate((1,.60,.30,.13)):
        features={k:(2,6 if i==0 else 3) for k in ('eye','ear','nose','muzzle','face','scute','foot')}
        if i==0:features.update(eye=(3,7),face=(4,10),muzzle=(3,8),nose=(3,6))
        if i>=2:features={k:(2,3) for k in ('face','muzzle')}
        levels.append(resolutions({'upper':c.patches},max(1,i),int(a.budget*f),features))

    write_part(dest/'body.part.glb',prefix+'/hide.ktx2',c.rig,lambda i:assemble(c.patches,chart,levels[i]))
    bake(dest/'hide.png',a,c.patches,chart,painter=paint)
    clips=[('idle',54),('walk',32),('run',24),('attack',27),('attack2',30),('hit',19),('die',45),(a.special,42)]
    write_motion(dest,c.rig,((n,n,frames,None) for n,frames in clips),c.motion,starter=True)
    (dest/'creature.cschr').write_text(f'skeleton="{prefix}/creature.skel.glb"\ntimeline="{prefix}/base.timeline.glb"\nclips="{prefix}/base.csclips"\n[lod]\nthresholds={lod_thresholds(prefix + "/creature.skel.glb")}\n[parts]\nupper="{prefix}/body.part.glb"\n')
if __name__=='__main__':
    for guard in (False,True):build(guard)
    build(False,crest=True)
