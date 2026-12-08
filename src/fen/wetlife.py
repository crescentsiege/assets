"""The pool gnat's lantern fans, the bog amphibian's raised dorsal sail and two island trades."""
from math import sin,pi
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/chalkbank'))
from life import worker
from fauna import Animal,Creature,write_creature
from sculpt import fixed
class PoolAnimal(Creature):
    def __init__(self,large):
        self.key='fenback' if large else 'lamp-gnat'
        self.animal=Animal(2580 if large else 738,1.57 if large else .71,2.7 if large else 1.24,
                          (62,94,80) if large else (77,71,54),(211,171,96),'splash_strike' if large else 'fan_open')
        self.rig=[];self.index={};self.patches=[];self.legs=[];self.joint('root',None,(0,0,0))
        y=.63 if large else .44;z=.91 if large else .19
        self.joint('trunk','root',(0,y,0));self.joint('neck','trunk',(0,y,z*.62));self.joint('skull','neck',(0,y,z))
        if large:
            self.lobe('trunk','flank',(0,y,0),(.64,.47,1.02),2.4,28)
            self.lobe('skull','face',(0,y+.03,z),(.53,.30,.40),2)
            self.tube('skull','lip',[(0,y-.07,z),(0,y-.09,z+.24),(0,y-.07,z+.36)],[(.47,.11),(.42,.095),(.27,.04)],1.7)
            for i in (-2,-1,0,1,2):
                x=i*.18
                self.tube('trunk','ridge',[(x*.6,.93,-.86),(x,1.16-abs(i)*.043,-.44),(x,1.35-abs(i)*.095,-.06),
                                           (x*.90,1.29-abs(i)*.065,.31),(x*.72,1.04,.69)],
                          [(.028,.04),(.085,.12),(.08,.20),(.085,.135),(.035,.045)],2.3,14,3 if i==0 else 2)
            for sign in (-1,1):
                self.lobe('skull','brow',(sign*.345,y+.21,z+.14),(.17,.145,.17),limit=2)
                self.lobe('skull','eye',(sign*.395,y+.25,z+.236),(.103,.073,.086),2,12)
                for i,zz in enumerate((.52,-.54)):
                    fx=sign*(.82 if i==0 else .94);fz=zz+(.15 if i else .18)
                    leg=f'leg_{sign}_{i}'
                    self.limb(leg,[(sign*.43,y,zz),(sign*(.91 if i else .80),.32,zz-.26),(fx,.11,fz)],.22 if i else .14,'skin')
                    self.lobe(leg+'_knee','web',(fx,.088,fz+.09),(.20,.060,.26),1.4,12)
                    for toe in (-1,0,1):
                        self.point(leg+'_knee','web',(fx+toe*.11,.083,fz+.18),(fx+toe*.18,.046,fz+.38),.049)
                        self.patches[-1].limit=2
        else:
            self.lobe('trunk','carapace',(0,y,0),(.115,.108,.20),2)
            self.tube('trunk','abdomen',[(0,y-.02,-.11),(0,y-.06,-.29),(0,y-.12,-.48)],[(.095,.084),(.071,.065),(.028,.037)],1.6)
            self.lobe('skull','face',(0,y,z),(.106,.092,.10))
            for sign in (-1,1):
                self.lobe('skull','eye',(sign*.068,y+.023,z+.068),(.051,.052,.047),1,8)
                self.point('skull','feelers',(sign*.05,y+.05,z+.05),(sign*.15,.70,.35),.020)
                self.patches[-1].limit=2
                joint=f'wing_{sign}_fan';self.joint(joint,'trunk',(sign*.08,y+.05,0))
                self.tube(joint,'wing',[(sign*.06,y+.035,.035),(sign*.24,y+.095,-.01),(sign*.49,y+.16,-.12),(sign*.64,y+.16,-.17)],
                          [(.025,.019),(.167,.022),(.151,.013),(.018,.008)],2.4,18)
                for i,zz in enumerate((.10,0,-.12)):
                    first=len(self.patches)
                    self.limb(f'leg_{sign}_{i}',[(sign*.07,y,zz),(sign*.17,.28,zz-.04),(sign*.22,.12,zz+.03)],.019,'thorax')
                    if i==1:
                        for patch in self.patches[first:]:patch.limit=min(patch.limit,2)
    def motion(self,action,t,stance):
        if action!=self.animal.special:return super().motion(action,t,stance)
        pose,dy=super().motion('idle',t,stance);p=sin(pi*t)**2
        if self.key=='fenback':
            pose[self.index['trunk']]=(-.44*sin(2*pi*t)*p,.11*p);pose[self.index['neck']]=(.66*sin(2*pi*t)*p,0)
            for name in self.legs:pose[self.index[name]]=(.72*p,.22*p)
            return pose,dy+.37*p-.10*sin(2*pi*t)
        for sign in (-1,1):pose[self.index[f'wing_{sign}_fan']]=(.11*p,sign*(.94-1.45*p))
        return pose,dy+.19*p
def wet(animal,p,s,t,rest,xyz,n):
    y=xyz[...,1];x=xyz[...,0];z=xyz[...,2];base=np.array(animal.hide)
    shade=.81+.20*n[...,1]+.07*n[...,2]
    if p.material=='wing':
        fan=(s+.20*t)*5;vein=np.exp(-((fan-np.round(fan))/.065)**2)
        base=np.array([222,182,108])*(1-.56*vein[...,None]);shade+=.14*np.cos(13*t)
    elif p.material=='eye':
        base=np.array([188,169,101])*(1-.91*np.exp(-((s-.5)/.086)**2))[...,None]
    elif p.material=='ridge':
        base=np.array([92,124,100]);shade+=.18*np.cos(13*t)+.08*np.cos(40*s+7*t)
    elif p.material in ('skin','flank','face','brow','web','lip'):
        freckles=np.maximum(0,np.cos(22*x+10*z)*np.sin(30*z+7*y))**7
        shade+=.19*freckles+.06*np.cos(8*x-7*z)*np.sin(8*y)+.14*np.maximum(n[...,1]*n[...,2],0)**2
    elif p.material=='abdomen':shade+=.16*np.cos(34*t)
    return base*shade[...,None]
def dress(w,trade):
    if trade=='merchant':
        for i in range(3):
            x=(i-1)*.068;w.tube([(x,1.04,-.166,.034,.032),(x+.04,1.42,-.163,.030,.030),(x+.07,1.64,-.16,.02,.018)],9,'strap',fixed(8),1.3)
    else:
        w.loft([(1.23,0,0,.26,.154),(1.32,0,0,.29,.157),(1.45,0,0,.119,.102)],18,'canvas',fixed(9),detail=2)
if __name__=='__main__':
    for large in (False,True):
        minimums={'flank':(3,7),'face':(2,5)} if large else {'carapace':(2,5),'face':(2,4),'wing':(2,3)}
        write_creature(PoolAnimal(large),wet,far_minimums=minimums)
    worker('reedwright','merchant',cloth=(82,107,87),accessory=dress)
    worker('lamp-nurse','healer',cloth=(113,88,104),accessory=dress)
