"""A current-bracing crab and a plated nesting beast on short weight-bearing limbs."""
from math import pi,sin,cos
from pathlib import Path
import numpy as np,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/chalkbank'))
from life import worker,fixed
from fauna import Animal,Creature
from articulation import export
from stride import Runner
from sculpt import hinge


class Crab(Creature):
    def __init__(self):
        self.key='sluice-crab'
        self.animal=Animal(1664,.76,1.75,(98,106,92),(190,128,74),'current_brace')
        self.rig=[];self.index={};self.patches=[];self.chains={}
        self.joint('root',None,(0,0,0))
        self.joint('trunk','root',(0,.41,0))
        self.lobe('trunk','shell',(0,.41,0),(.47,.23,.39),2.7,24)
        self.joint('neck','trunk',(0,.41,.173))
        self.joint('skull','neck',(0,.41,.24))
        self.lobe('skull','snout',(0,.43,.24),(.27,.13,.14),1.3)
        for side in (-1,1):
            eye=f"eye_{side}"
            origin=(side*.16,.49,.32)
            self.joint(eye,'skull',origin)
            self.tube(eye,"hide",[origin,(side*.19,.58,.35)],[(.045,.051),(.032,.03)],1.21,10,3)
            # Cap the stalk from its rim and taper the whiskers to
            # keep both amber eyes on the far mesh.
            self.patches[-1].convex_caps=True
            # Seat the stalks and whiskers deeper in the reduced face.
            self.patches[-1].root_anchors={l:(self.index["skull"],(side*.126,.462,.286))
                                           for l in (1,2,3)}
            self.lobe(eye,'eye',(side*.19,.59,.35),(.068,.074,.065),1.62,12,3)
            self.patches[-1].limit=3
            barb=f"barb_{side}"
            self.joint(barb,'skull',(side*.08,.44,.35))
            self.point(barb,'claw',(side*.08,.44,.35),(side*.31,.48,.65),.027)
            self.patches[-1].compact_root=self.patches[-1].compact_tip=True
            self.patches[-1].limit=3
            self.patches[-1].root_anchors={l:(self.index["skull"],(side*.068,.433,.29))
                                           for l in (1,2,3)}
        self.groups={"upper":self.patches[:1],"head":self.patches[1:],"hands":[],"feet":[]}
        for side in (-1,1):
            start=len(self.patches)
            name=f"pincer_{side}"
            sc=1.20 if side==1 else .73
            elbow=(side*.57,.42,.33)
            self.joint(name,"trunk",(side*.30,.41,.21))
            self.joint(name+"_elbow",name,elbow)
            self.tube(name,'plate',[(side*.28,.43,.21),(side*.42,.419,.28),elbow,
                                   (side*.61,.448,.434),(side*.65,.47,.55)],
                      [(.085,.085),(.105,.101),(.129*sc,.105*sc),(.111*sc,.10*sc),(.13*sc,.11*sc)],1.55)
            arm=self.patches[-1]
            arm.rest=arm.xyz.copy()
            arm.rest[...,1]=np.arange(5)[:,None]
            arm.skin=hinge(self.index[name],self.index[name+"_elbow"],2,.96)
            self.lobe(name+"_elbow",'plate',(side*.65,.48,.60),(.16*sc,.14*sc,.20*sc),1.7)
            for j in (-1,1):
                key=f"{name}_{j}"
                base=(side*.65+j*.082*sc,.48,.65)
                self.joint(key,name+"_elbow",base)
                self.tube(key,'claw',[base,(side*.65+j*.13*sc,.49,.64+.19*sc),
                                      (side*.65+j*.088*sc,.51,.61+.318*sc),
                                      (side*.65+j*.021*sc,.532,.61+.41*sc)],
                          [(.081*sc,.061*sc),(.067*sc,.055*sc),(.046*sc,.037*sc),(.009,.008)],1.44,12)
                self.patches[-1].limit=3
            self.groups["hands"].extend(self.patches[start:])
        for side in (-1,1):
            for i,z in enumerate((.13,-.08,-.26)):
                a=(side*.30,.41,z)
                b=(side*(.61+.06*i),.39,z-.035)
                c=(side*(.73+.05*i),.052,z-.15)
                leg=f"leg_{side}_{i}"
                self.joint(leg,'trunk',a)
                self.joint(leg+"_knee",leg,b)
                self.joint(leg+"_pad",leg+"_knee",c)
                self.chains[leg]=(side,i,a,b,c)
                self.tube(leg,'hide',[a,np.mean([a,b],0),b,np.mean([b,c],0),c],
                          [(.063,.071),(.069,.061),(.064,.063),(.046,.051),(.032,.031)],1.52)
                legskin=self.patches[-1]
                if i==2:
                    legskin.root_anchors={3:(self.index["trunk"],(side*.246,.41,-.20))}
                legskin.rest=legskin.xyz.copy()
                legskin.rest[...,1]=np.arange(5)[:,None]
                legskin.skin=hinge(self.index[leg],self.index[leg+"_knee"],2,.96)
                self.lobe(leg+"_pad","foot",(c[0]+side*.028,.052,c[2]),(.079,.046,.063),1.23,10,2)
                self.patches[-1].limit=3
                self.groups["feet"].extend(self.patches[-2:])

    def motion(self,action,t,name):
        phase=2*pi*t
        wave=sin(phase)
        p=sin(pi*t)**2
        brace=p if name=="current_brace" else 0
        flare=p if name=="alert" else 0
        snap=p if name=="snap" else 0
        left=p if name=="attack" else 0
        right=p if name=="attack2" else 0
        fall=t*t*(3-2*t) if name=="die" else 0
        hit=p if name=="hit" else 0
        tremor=p if name=="stun" else 0
        rattle=p*sin(8*phase) if name=="rattle" else 0
        look=p*wave if name=="idle2" else 0
        eat=p if name=="feed" else 0
        dy=.009*wave-.092*brace-.14*fall-.051*tremor+.069*flare+.01*rattle
        turn=.28*(left-right)+.43*look+.19*tremor*wave
        pose={"trunk":(0,.04*wave),"neck":(.14*eat-.24*hit,turn),
              "skull":(.09*wave+.35*fall,.19*look)}
        for side in (-1,1):
            pose[f"eye_{side}"]=(.18*wave+.65*fall-.47*flare,turn+.22*side*wave)
            pose[f"barb_{side}"]=(.35*rattle+.16*wave,side*(.26*p+.13*wave))
            arm=f"pincer_{side}"
            reach=left if side<0 else right
            draw=eat if side<0 else 0
            pose[arm]=(-.67*brace-.38*flare-.51*reach+.07*side*wave,
                       side*(.28*brace+.31*flare-.28*draw),side*.19*rattle)
            pose[arm+"_elbow"]=(.38*reach-.18*draw-.14*wave,
                                side*(-.24*reach-.71*draw-.22*brace+.12*wave))
            gape=.11+.09*wave+.35*brace+.19*flare+.28*snap*cos(phase*3)**2+.31*reach*wave
            for j in (-1,1):
                pose[f"{arm}_{j}"]=(j*.06*rattle,j*max(0,gape))
        for leg,(side,i,a,b,c) in self.chains.items():
            stride=sweep=0
            if name in ("walk","run"):
                step=phase+i*pi+side*pi*.5
                stride=(.146 if name=="run" else .083)*max(0,sin(step))
                sweep=(.174 if name=="run" else .098)*cos(step)
            # Solve in the plane across the shell for a sideways gait.
            hip,knee,foot=[(z,y,-x) for x,y,z in (a,b,c)]
            upper,lower=Runner.solve(hip,knee,foot,stride-dy,-sweep-side*.086*brace)
            pose[leg]=(0,0,upper)
            pose[leg+"_knee"]=(0,0,lower)
            pose[leg+"_pad"]=(0,side*(.21*fall+.25*stride),-upper-lower)
        return {self.index[k]:v for k,v in pose.items()},dy


class ScaleBack(Runner):
    fall_depth=.21

    def __init__(self):
        self.key='scale-back'
        self.animal=Animal(2896,1.82,3.12,(102,83,68),(190,128,74),'shoulder_roll')
        self.rig=[];self.index={};self.patches=[]
        self.h=.85
        self.joint('root',None,(0,0,0))
        self.joint('trunk','root',(0,.85,0))
        self.joint('neck','trunk',(0,.85,.742))
        self.joint('skull','neck',(0,.85,1.03))
        self.lobe('trunk','shell',(0,.85,0),(.69,.64,1.20),2.6,24)
        self.lobe('skull','snout',(0,.825,1.03),(.41,.30,.55),2.2)
        self.joint("jaw","skull",(0,.742,1.025))
        self.lobe("jaw","jaw",(0,.612,1.23),(.344,.117,.349),1.51,16,3)
        for side in (-1,1):
            brow=f"ear_{side}"
            self.joint(brow,"skull",(side*.29,.96,1.21))
            self.lobe(brow,'brow',(side*.292,1.064,1.252),(.149,.105,.175),1.1,12,3)
            self.lobe("skull","socket",(side*.264,.948,1.283),(.137,.113,.143),1.64,14,3)
            eye=f"eye_{side}"
            self.joint(eye,"skull",(side*.308,.951,1.322))
            self.lobe(eye,'eye',(side*.308,.951,1.322),(.089,.084,.094),2.12,14)
            self.patches[-1].limit=3  # Keep the iris above its socket at distance.
        self.groups={"upper":self.patches[:1],"head":self.patches[1:],"lower":[],"hands":[],"feet":[]}
        for j in range(4):
            z=.66-j*.42
            w=.67-.045*abs(j-1)
            key=f"plate_{j}"
            self.joint(key,'trunk',(0,1.17,z-.20))
            self.tube(key,'plate',[(0,1.1,z-.22),(0,1.26,z-.11),(0,1.25,z+.07),(0,1.16,z+.20)],
                      [(w*.85,.16),(w,.29),(w,.24),(w*.88,.14)],1.85,18,3)
            self.groups["upper"].append(self.patches[-1])
        tail=[(0,.83,-.76),(0,.76,-1.01),(0,.67,-1.25),(.051,.572,-1.48),
              (.13,.50,-1.65),(.201,.47,-1.83),(.27,.46,-1.91)]
        for i in range(3):
            self.joint(f"brush_{i}","trunk" if i==0 else f"brush_{i-1}",tail[2*i])
        self.tube("brush_0",'tail',tail,[(.35,.23),(.32,.21),(.25,.16),(.18,.12),
                                         (.13,.10),(.08,.062),(.03,.025)],1.5)
        skin=self.patches[-1]
        skin.rest=skin.xyz.copy()
        skin.rest[...,1]=np.arange(7)[:,None]
        def weights(v):
            j=self.index["brush_0"]+int(v>3)
            return (j,j+1),(0,0,.5,1,.5,1,1)[round(v)]
        skin.skin=weights
        self.groups["lower"].append(skin)
        self.legs_and_paws(.72,.64,self.h,.194,.099)

    def motion(self,action,t,name):
        p=sin(pi*t)**2
        wave=sin(2*pi*t)
        roll=p if name=="shoulder_roll" else 0
        flare=p if name=="alert" else 0
        pose,dy=super().motion(action,t,"idle" if name in ("shoulder_roll","sniff") else name)
        if name=="shoulder_roll":
            pose[self.index["trunk"]]=(0,.62*roll)
            pose[self.index["neck"]]=(.34*roll,-.31*roll)
            pose[self.index["skull"]]=(.11*roll,0,.43*wave*roll)
        if name=="sniff":
            pose[self.index["neck"]]=(.44*p,.31*wave)
        for j in range(4):
            pulse=sin(2*pi*t-.78*j)
            pose[self.index[f"plate_{j}"]]=(-.137*flare+.065*pulse,0,.45*roll*pulse)
        for side in (-1,1):
            pose[self.index[f"eye_{side}"]]=(.16*wave,side*.24*flare+.34*wave*p)
        for j in range(3):
            pose[self.index[f"brush_{j}"]]=(.12*p,.42*sin(2*pi*t-.69*j)-.21*roll)
        return pose,dy


def pigment(a,p,s,t,rest,xyz,n):
    tint=np.array(a.hide);light=.84+.23*n[...,1]+.10*n[...,2]
    if p.material in ('plate','shell'):
        tile=(s*17+.5*(np.floor(t*8)%2))%1
        lip=np.minimum(tile,1-tile);edge=t*8%1
        light+=.13*np.exp(-((edge-.17)/.10)**2)-.20*np.exp(-((edge-.88)/.08)**2)-.09*np.exp(-(lip/.07)**2)
        if a.special=='current_brace':tint=np.array([119,131,105]);light+=.20*np.maximum(n[...,1]*n[...,2],0)**2
        else:tint=np.array([140,103,77])
    elif p.material in ('foot','paw','jaw'):
        tint=np.array([68,54,49])
    elif p.material=="socket":
        tint=np.array([51,37,28])
    elif p.material=="brow":
        tint=np.array([153,112,71])
        light+=.16*np.cos(24*t+11*s)
    elif p.material=="eye" and a.special=="shoulder_roll":
        _,y,z=np.moveaxis(xyz,-1,0)
        pupil=((z-1.365)/.051)**2+((y-.95)/.062)**2
        tint=np.where((pupil<1)[...,None],[29,25,21],[247,180,64])
        tint=np.where((((y-.976)/.021)**2+((z-1.39)/.016)**2<1)[...,None],[254,249,217],tint)
        light=1+.14*n[...,1]
    elif p.material=='eye':tint=np.array([226,169,75])*(1-.9*np.exp(-((s-.48)/.13)**2))[...,None]
    elif p.material=='claw':tint=np.array([102,75,53])*(1.16-.42*t[...,None])
    else:light+=.05*np.cos(18*t+7*s)
    return tint*light[...,None]

if __name__=='__main__':
    crab=Crab()
    export(crab,crab.groups,pigment,[("idle2",68),("stun",37),("alert",42),
                                     ("snap",38),("feed",61),("rattle",43)],
           {0:{"shell":(7,14),"snout":(4,8),"eye":(3,6),"claw":(3,6),"hide":(4,5),"foot":(3,4)},
            1:{"foot":(2,3),"shell":(5,9),"snout":(3,6),"hide":(4,4),"eye":(2,4),"claw":(3,4)},
            2:{"hide":(2,4),"claw":(2,3),"shell":(3,7),"snout":(3,6),
               "eye":(2,4),"plate":(2,4),"foot":(2,3)},
            3:{"eye":(2,4),"foot":(2,3),"shell":(3,6),"snout":(2,4),"hide":(2,3),
               "plate":(2,4),"claw":(2,3)}},compact=True)
    beast=ScaleBack()
    export(beast,beast.groups,pigment,[("idle2",69),("stun",43),("alert",39),
                                       ("call",60),("sniff",51),("shake",35)],
           {0:{"shell":(7,14),"snout":(6,11),"plate":(3,10),"eye":(5,10),"socket":(4,8),
               "foreleg":(5,7),"haunch":(5,7),"tail":(6,8),"paw":(3,6)},
            1:{"eye":(4,7),"socket":(3,6),"foreleg":(4,5),"haunch":(4,5),"tail":(5,5)},
            # Each overlapping plate needs both shoulders and the turn
            # down to the next plate. Keep the brow above the eye socket.
            2:{"shell":(7,12),"snout":(5,9),"jaw":(3,6),"plate":(3,9),
               "brow":(3,5),"eye":(4,7),"socket":(4,6),"foreleg":(4,6),
               "haunch":(4,6),"tail":(5,6),"paw":(3,5)},
            3:{"shell":(5,8),"snout":(4,6),"jaw":(3,4),"plate":(3,5),
               "brow":(3,4),"eye":(3,6),"socket":(3,4),"foreleg":(3,4),
               "haunch":(3,4),"tail":(4,5),"paw":(3,4)}},compact=True,compact_from=2)
    worker('ore-measurer','quest-giver',cloth=(86,103,112))
    worker('pump-fitter','smith',cloth=(141,94,63))
