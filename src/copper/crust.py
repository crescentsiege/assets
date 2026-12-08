"""A current-bracing crab and a plated nesting beast on short weight-bearing limbs."""
from math import pi,sin
from pathlib import Path
import numpy as np,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/chalkbank'))
from life import worker,fixed
from fauna import Animal,Creature,write_creature
class WorksAnimal(Creature):
    def __init__(self,big):
        self.key='scale-back' if big else 'sluice-crab'
        self.animal=Animal(2690 if big else 1480,1.82 if big else .76,3.12 if big else 1.75,
                          (102,83,68) if big else (98,106,92),(190,128,74),'shoulder_roll' if big else 'current_brace')
        self.rig=[];self.index={};self.patches=[];self.legs=[]
        h=.85 if big else .41;z=1.03 if big else .24
        self.joint('root',None,(0,0,0));self.joint('trunk','root',(0,h,0))
        self.joint('neck','trunk',(0,h,z*.72));self.joint('skull','neck',(0,h,z))
        if big:
            self.lobe('trunk','shell',(0,h,0),(.69,.64,1.20),2.6,24)
            self.lobe('skull','snout',(0,h-.025,z),(.41,.30,.55),2.2)
            for j in range(4):
                zz=.66-j*.42;w=.67-.045*abs(j-1)
                self.tube('trunk','plate',[(0,1.1,zz-.22),(0,1.26,zz-.11),(0,1.25,zz+.07),(0,1.16,zz+.20)],
                          [(w*.85,.16),(w,.29),(w,.24),(w*.88,.14)],1.85,18,3 if j in (0,2) else 2)
            self.tube('trunk','tail',[(0,.83,-.76),(0,.67,-1.25),(.13,.50,-1.65),(.27,.46,-1.91)],[(.35,.23),(.25,.16),(.13,.10),(.03,.025)],1.35)
            for side in (-1,1):
                self.lobe('skull','brow',(side*.29,h+.16,z+.23),(.16,.12,.19),1.1,12,2)
                self.lobe('skull','eye',(side*.317,h+.16,z+.31),(.082,.055,.08),1.5,10,2)
                for j,zz in enumerate((.61,-.67)):
                    self.limb(f'leg_{side}_{j}',[(side*.42,.82,zz),(side*.66,.40,zz-.13),(side*.69,.12,zz+.045)],.22,'hide')
        else:
            self.lobe('trunk','shell',(0,h,0),(.47,.23,.39),2.7,24)
            self.lobe('skull','snout',(0,h+.02,z),(.27,.13,.14),1.3)
            for side in (-1,1):
                self.lobe('skull','eye',(side*.16,h+.12,z+.08),(.063,.072,.062),1.4,10,2)
                for j,zz in enumerate((.13,-.08,-.26)):
                    self.limb(f'leg_{side}_{j}',[(side*.30,h,zz),(side*(.61+.06*j),.30,zz-.035),(side*(.73+.05*j),.045,zz-.15)],.058,'hide')
                name=f'pincer_{side}';self.joint(name,'trunk',(side*.30,h,.21));sc=1.20 if side==1 else .73
                self.tube(name,'plate',[(side*.28,.43,.21),(side*.57,.42,.33),(side*.65,.47,.55)],
                          [(.085,.085),(.105*sc,.093*sc),(.13*sc,.11*sc)],1.55)
                self.lobe(name,'plate',(side*.65,.48,.60),(.16*sc,.14*sc,.20*sc),1.7)
                for d in (-1,1):self.point(name,'claw',(side*.65+d*.082,.48,.65),(side*.65+d*.07,.51,.61+.41*sc),.076*sc)
    def motion(self,action,t,stance):
        if action!=self.animal.special:return super().motion(action,t,stance)
        pose,dy=super().motion('idle',t,stance);p=sin(t*pi)**2
        if self.key=='scale-back':
            pose[self.index['trunk']]=(-.28*sin(2*pi*t),.64*p);pose[self.index['neck']]=(.40*p,-.35*p)
            for j,k in enumerate(self.legs):pose[self.index[k]]=(.52*sin(2*pi*t+j*pi),0)
            return pose,dy+.10*p
        for side in (-1,1):pose[self.index[f'pincer_{side}']]=(-.74*p,side*.43*p)
        for j,k in enumerate(self.legs):pose[self.index[k]]=(.12*p,(-1 if j<3 else 1)*.41*p)
        return pose,dy-.089*p
def pigment(a,p,s,t,rest,xyz,n):
    tint=np.array(a.hide);light=.84+.23*n[...,1]+.10*n[...,2]
    if p.material in ('plate','shell'):
        tile=(s*17+.5*(np.floor(t*8)%2))%1
        lip=np.minimum(tile,1-tile);edge=t*8%1
        light+=.13*np.exp(-((edge-.17)/.10)**2)-.20*np.exp(-((edge-.88)/.08)**2)-.09*np.exp(-(lip/.07)**2)
        if a.special=='current_brace':tint=np.array([119,131,105]);light+=.20*np.maximum(n[...,1]*n[...,2],0)**2
        else:tint=np.array([140,103,77])
    elif p.material=='eye':tint=np.array([226,169,75])*(1-.9*np.exp(-((s-.48)/.13)**2))[...,None]
    elif p.material=='claw':tint=np.array([102,75,53])*(1.16-.42*t[...,None])
    else:light+=.05*np.cos(18*t+7*s)
    return tint*light[...,None]
def apron(w,trade):
    for x in (-.088,0,.088):
        w.tube([(x,1.04,.17,.024,.014),(x,1.27,.179,.023,.013)],8,'strap',fixed(8),1.2)
if __name__=='__main__':
    for big in (False,True):write_creature(WorksAnimal(big),pigment,far_minimums={'shell':(3,6),'snout':(2,4)})
    worker('ore-measurer','quest-giver',cloth=(86,103,112),accessory=apron)
    worker('pump-fitter','smith',cloth=(141,94,63),accessory=apron)
