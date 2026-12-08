"""A folding-neck ash heron and a glass-crested outlet drake."""
from pathlib import Path
from math import pi,sin
import numpy as np,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src/chalkbank'))
from life import worker,fixed
from fauna import Animal,Creature,write_creature
class BankAnimal(Creature):
    def __init__(self,drake):
        self.key='outlet-drake' if drake else 'silt-heron'
        self.animal=Animal(2810 if drake else 1580,1.83 if drake else 1.80,3.1 if drake else 1.63,
                           (70,111,107) if drake else (157,168,153),(170,172,112),'crest_spray' if drake else 'fold_jab')
        self.rig=[];self.index={};self.patches=[];self.legs=[];self.joint('root',None,(0,0,0))
        y=.69 if drake else .96
        self.joint('trunk','root',(0,y,0));self.joint('neck','trunk',(0,y+.12,.28))
        if drake:
            self.joint('skull','neck',(0,.98,.96))
            self.lobe('trunk','body',(0,y,0),(.49,.42,.95),2.4,24)
            self.tube('neck','scales',[(0,.77,.36),(0,.92,.63),(0,.99,.96)],[(.35,.31),(.27,.24),(.23,.21)],1.7)
            self.lobe('skull','face',(0,.99,.99),(.28,.23,.33),1.6)
            self.tube('skull','snout',[(0,.98,1.04),(0,.95,1.27),(0,.92,1.48)],[(.25,.15),(.20,.13),(.11,.087)],1.8)
            self.joint('crest','neck',(0,1.02,.55))
            for j in range(7):
                zz=.88-j*.19;h=.55-.041*j
                self.tube('crest','glass',[(0,1.01,zz),(.015,1.16+h*.5,zz-.10),(0,1.25+h,zz-.32)],[(.11,.112),(.054,.069),(.009,.009)],2,10,3 if j%2==0 else 2)
            self.tube('trunk','tail',[(0,.66,-.66),(0,.52,-1.11),(.15,.46,-1.48),(.38,.53,-1.81)],[(.30,.23),(.21,.14),(.10,.08),(.018,.016)],1.6)
            for side in (-1,1):
                self.lobe('skull','brow',(side*.18,1.12,1.13),(.13,.09,.16),limit=2)
                self.lobe('skull','eye',(side*.216,1.087,1.21),(.061,.052,.068),limit=2)
                for j,zz in enumerate((.48,-.48)):
                    self.limb(f'leg_{side}_{j}',[(side*.34,.68,zz),(side*.64,.35,zz-.15),(side*.70,.092,zz+.12)],.15,'scales')
        else:
            self.joint('skull','neck',(0,1.59,.40))
            self.lobe('trunk','body',(0,y,0),(.22,.27,.41),2,20)
            self.tube('neck','plume',[(0,1.04,.19),(0,1.22,.42),(0,1.39,.27),(0,1.52,.29),(0,1.61,.44)],[(.145,.15),(.105,.115),(.091,.09),(.08,.08),(.078,.08)],2.5)
            self.lobe('skull','face',(0,1.62,.46),(.108,.102,.155),1.7)
            self.tube('skull','bill',[(0,1.61,.54),(0,1.60,.77),(0,1.59,1.00)],[(.079,.065),(.053,.045),(.006,.007)],2)
            for side in (-1,1):
                self.lobe('skull','eye',(side*.081,1.65,.53),(.041,.035,.038),limit=2)
                self.tube('trunk','flight',[(side*.13,1.11,.18),(side*.19,1.08,-.05),(side*.17,.97,-.33),(side*.10,.91,-.58)],[(.091,.096),(.13,.18),(.12,.14),(.014,.026)],2.0)
                name=f'leg_{side}';self.limb(name,[(side*.11,.91,-.04),(side*.13,.49,-.13),(side*.16,.055,.05)],.044,'shank')
                for j in (-1,0,1):self.point(name+'_knee','toe',(side*.16,.055,.05),(side*.16+j*.09,.028,.26-abs(j)*.05),.027);self.patches[-1].limit=2
    def motion(self,action,t,stance):
        if action!=self.animal.special:return super().motion(action,t,stance)
        pose,dy=super().motion('idle',t,stance);p=sin(pi*t)**2
        if self.key=='silt-heron':
            jab=sin(2*pi*t)*p
            pose[self.index['neck']]=(.95*jab,0);pose[self.index['skull']]=(-.74*jab,.10*p)
            pose[self.index['trunk']]=(.25*jab,0);return pose,dy-.09*p
        pose[self.index['crest']]=(-.55*p,0);pose[self.index['neck']]=(-.37*p,.55*sin(2*pi*t)*p)
        pose[self.index['skull']]=(.26*p,.46*sin(2*pi*t)*p);return pose,dy+.14*p
def finish(a,p,s,t,rest,xyz,n):
    col=np.array(a.hide);v=.83+.23*n[...,1]+.11*n[...,2]
    if p.material=='glass':col=np.array([114,175,164]);v+=.34*(abs(np.cos(s*10*pi))**10)+.16*t
    elif p.material=='eye':col=np.array([221,171,78])*(1-.92*np.exp(-((s-.5)/.11)**2))[...,None]
    elif p.material in ('bill','shank','toe'):col=np.array([137,110,69]);v+=.06*np.cos(t*55)
    elif a.special=='fold_jab':
        col=np.array([102,121,122] if p.material=='flight' else [170,179,163]);v+=.13*np.cos((s*11+.35*t)*2*pi)*(.5+.5*t)
    else:
        u=(s*19+.5*(np.floor(t*12)%2))%1;h=t*12%1
        v+=.13*np.exp(-((h-.23)/.13)**2)-.13*np.exp(-((h-.86)/.09)**2)-.08*np.exp(-(np.minimum(u,1-u)/.08)**2)
    return col*v[...,None]
from crew import dress,paint as coat_paint
if __name__=='__main__':
    for drake in (False,True):write_creature(BankAnimal(drake),finish,far_minimums={'body':(3,6),'face':(2,4),'plume':(3,4),'flight':(2,4)})
    worker('wire-reader','quest-giver',cloth=(100,127,128),accessory=dress,material_painter=coat_paint)
    worker('outlet-smith','smith',cloth=(147,123,90),accessory=dress,material_painter=coat_paint)
