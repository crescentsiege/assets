"""The pool gnat's lantern fans, the bog amphibian's raised dorsal sail and two island trades."""
from math import sin,cos,pi
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/chalkbank'))
from life import worker
from fauna import Animal,Creature
from sculpt import fixed,hinge
from stride import Runner
from articulation import export


class Gnat(Creature):
    def __init__(self):
        self.key='lamp-gnat'
        self.animal=Animal(792,.71,1.24,(77,71,54),(211,171,96),'fan_open')
        self.rig=[];self.index={};self.patches=[]
        self.joint('root',None,(0,0,0))
        self.joint('trunk','root',(0,.44,0))
        self.lobe('trunk','carapace',(0,.44,0),(.115,.108,.20),2)
        self.joint('neck','trunk',(0,.44,.115))
        self.joint('skull','neck',(0,.44,.19))
        self.lobe('skull','face',(0,.44,.19),(.106,.092,.10),1.54)
        for side in (-1,1):
            self.lobe('skull','eye',(side*.068,.463,.258),(.051,.052,.047),1.36,10)
            self.patches[-1].limit=3  # Preserve the eye between the feeler roots.
            stem=f"stem_{side}"
            club=f"club_{side}"
            a,b,c=(side*.05,.49,.24),(side*.131,.64,.309),(side*.15,.695,.35)
            self.joint(stem,'skull',a)
            self.joint(club,stem,b)
            self.tube(stem,'feelers',[a,b,c],[(.018,.02),(.011,.011),(.007,.007)],1,8,3)
            self.patches[-1].compact_tip=True
            self.patches[-1].taper_from=3
            self.patches[-1].skin=hinge(self.index[stem],self.index[club],.62,.042)
            self.lobe(club,'light',c,(.029,.037,.032),1.1,10,3)
        self.groups={"upper":self.patches[:1],"head":self.patches[1:],"hands":[],"feet":[]}
        self.joint("belly","trunk",(0,.42,-.11))
        self.joint("tail","belly",(0,.38,-.29))
        self.tube("belly","abdomen",[(0,.42,-.11),(0,.412,-.2),(0,.38,-.29),(0,.338,-.37),(0,.32,-.48)],
                  [(.095,.084),(.088,.079),(.071,.065),(.06,.056),(.028,.037)],1.7)
        self.patches[-1].skin=hinge(self.index["tail"],self.index["belly"],.38,.036)
        self.groups["upper"].append(self.patches[-1])
        for side in (-1,1):
            fan=f"fan_{side}"
            self.joint(fan,"trunk",(side*.08,.49,0))
            self.joint(fan+"_tip",fan,(side*.38,.551,-.067))
            self.tube(fan,'wing',[(side*.06,.475,.035),(side*.24,.535,-.01),(side*.38,.551,-.067),
                                 (side*.49,.60,-.12),(side*.64,.60,-.17)],
                      [(.025,.019),(.167,.022),(.179,.018),(.151,.013),(.018,.008)],2.4,18)
            wing=self.patches[-1]
            # Close both ends of the wing at the last switch. Preserve
            # both lights and the front legs as they fold in recoil.
            wing.compact_root=wing.compact_tip=True
            wing.taper_from=3
            wing.rest=wing.xyz.copy()
            wing.rest[...,1]=abs(wing.xyz[...,0])
            wing.skin=hinge(self.index[fan],self.index[fan+"_tip"],.38,.114)
            self.groups["hands"].append(wing)
        for side in (-1,1):
            for i,z in enumerate((.10,0,-.12)):
                hip,knee,toe=(side*.07,.44,z),(side*.17,.28,z-.04),(side*.22,.12,z+.03)
                leg=f"leg_{side}_{i}"
                self.joint(leg,"trunk",hip)
                self.joint(leg+"_shin",leg,knee)
                self.tube(leg,"leg",[hip,knee,toe],[(.019,.016),(.017,.014),(.008,.008)],1,8,3)
                self.patches[-1].compact_root=i!=0
                self.patches[-1].taper_from=3
                self.patches[-1].skin=hinge(self.index[leg+"_shin"],self.index[leg],.28,.09)
                self.groups["feet"].append(self.patches[-1])

    def motion(self,action,t,name):
        pulse=sin(pi*t)**2
        wave=sin(2*pi*t)
        fall=t*t*(3-2*t) if name=="die" else 0
        display=pulse if name=="fan_open" else 0
        alert=pulse if name=="alert" else 0
        scan=pulse*wave if name=="idle2" else 0
        turn=pulse if name=="attack" else -pulse if name=="attack2" else 0
        dizzy=pulse if name=="stun" else 0
        feed=pulse if name=="feed" else 0
        chirp=pulse*sin(8*pi*t) if name=="call" else 0
        recoil=pulse if name=="hit" else 0
        fold=fall+(pulse if name=="land" else 0)
        yaw=.49*turn+.78*scan+.23*chirp+.52*wave*dizzy
        pitch=.24*abs(turn)+.44*feed-.39*recoil+.031*wave+(.22 if name=="run" else .14 if name=="walk" else 0)
        beat=2*pi*t*({"run":3,"walk":3,"idle":5,"idle2":6}.get(name,4))
        pose={"trunk":(pitch,yaw,-.25*yaw),"neck":(.23*feed-.31*alert,.17*wave),
              "skull":(.08*chirp+.05*wave,.36*scan),"belly":(.28*wave*(1-fall)-.12*fall,-.27*yaw),
              "tail":(.26*cos(2*pi*t)*(1-fall)-.08*fall,.09*wave+.51*chirp)}
        for side in (-1,1):
            pose[f"stem_{side}"]=(.15*wave-.56*alert,side*(.21*wave+.32*fold))
            pose[f"club_{side}"]=(.35*cos(4*pi*t),side*(.24*chirp+.16*wave))
            swing=.69*sin(beat)*(1-fold)*(1-.71*dizzy)
            pose[f"fan_{side}"]=(.14*cos(beat),side*(.47+.62*fold-.63*display),side*(swing+.86*fold))
            pose[f"fan_{side}_tip"]=(.23*cos(beat),side*.23*cos(beat),side*.38*sin(beat-1.11)*(1-fold))
            for i in range(3):
                leg=f"leg_{side}_{i}"
                stride=sin(2*pi*t+i*2.1)*side
                pose[leg]=(.24*stride-.58*pitch,.27*side*fold,.33*side*fold)
                pose[leg+"_shin"]=(-.31*stride+.29*pitch,.17*side*wave,.23*side*fold)
        height=(.027*wave+.009*sin(beat))*(1-fold)+.15*display-.044*abs(turn)-.043*feed-.049*dizzy-.193*fold+.10*fall*(1-fall)
        return {self.index[k]:v for k,v in pose.items()},height


class Fenback(Creature):
    """Five moving sails above a broad body, with splayed webbing below."""
    def __init__(self):
        self.key='fenback'
        self.animal=Animal(2812,1.57,2.7,(62,94,80),(211,171,96),'splash_strike')
        self.rig=[];self.index={};self.patches=[];self.chains={}
        self.joint('root',None,(0,0,0))
        self.joint('trunk','root',(0,.63,0))
        self.joint('neck','trunk',(0,.63,.56))
        self.joint('skull','neck',(0,.63,.91))
        self.lobe('trunk','flank',(0,.63,0),(.64,.47,1.02),2.4,28)
        self.lobe('skull','face',(0,.66,.91),(.53,.30,.40),2)
        self.joint('jaw','skull',(0,.555,.83))
        self.tube('jaw','lip',[(0,.539,.88),(0,.496,1.15),(0,.538,1.32)],
                  [(.47,.119),(.42,.105),(.27,.04)],1.7)
        self.joint('throat','jaw',(0,.47,.95))
        self.lobe('throat','sac',(0,.416,1.06),(.29,.152,.20),1.3,14,2)
        for side in (-1,1):
            self.lobe('skull','brow',(side*.345,.84,1.05),(.17,.145,.17),limit=2)
            eye=f"eye_{side}"
            origin=(side*.395,.88,1.146)
            self.joint(eye,'skull',origin)
            self.lobe(eye,'eye',origin,(.103,.073,.086),2,12)
        self.groups={"upper":self.patches[:1],"head":self.patches[1:],"lower":[],"hands":[],"feet":[]}
        for i in range(-2,3):
            x=i*.18
            key=f"sail_{i}"
            self.joint(key,"trunk",(x,.98,-.04))
            self.tube(key,'ridge',[(x*.6,.93,-.86),(x,1.16-abs(i)*.043,-.44),(x,1.35-abs(i)*.095,-.06),
                                   (x*.90,1.29-abs(i)*.065,.31),(x*.72,1.04,.69)],
                      [(.028,.04),(.085,.12),(.08,.20),(.085,.135),(.035,.045)],2.3,14,3 if abs(i)<=1 else 2)
            self.groups["lower"].append(self.patches[-1])
        for side in (-1,1):
            for rear in (False,True):
                start=len(self.patches)
                x=side*(.94 if rear else .82)
                z=-.54 if rear else .52
                hip=(side*.43,.63,z)
                knee=(x,.31,z+(.35 if rear else -.26))
                heel=(x,.122,z+(-.16 if rear else .119))
                palm=(x,.066,heel[2]+.171)
                leg=f"leg_{side}_{int(rear)}"
                self.chains[leg]=(side,rear,hip,knee,heel)
                self.joint(leg,"trunk",hip)
                self.joint(leg+"_knee",leg,knee)
                self.joint(leg+"_heel",leg+"_knee",heel)
                self.joint(leg+"_palm",leg+"_heel",palm)
                r=.227 if rear else .146
                self.tube(leg,"skin",[hip,np.mean([hip,knee],0),knee,np.mean([knee,heel],0),heel,palm],
                          [(r,r),(1.24*r,r),(.9*r,.83*r),(.63*r,.54*r),(.103,.086),(.076,.053)],1.38)
                skin=self.patches[-1]
                skin.rest=skin.xyz.copy()
                skin.rest[...,1]=np.arange(6)[:,None]
                def weights(v,base=self.index[leg]):
                    j=base+(0,0,0,1,1,2)[round(v)]
                    return (j,j+1),(0,0,.55,0,.56,1)[round(v)]
                skin.skin=weights
                foot=leg+"_palm"
                self.lobe(foot,'web',palm,(.20,.060,.26),1.4,12)
                for toe in (-1,0,1):
                    self.point(foot,'web',(x+toe*.11,.066,palm[2]+.12),(x+toe*.19,.034,palm[2]+.357),.047)
                    self.patches[-1].limit=2
                self.groups["feet" if rear else "hands"].extend(self.patches[start:])

    def motion(self,action,t,name):
        phase=2*pi*t
        wave=sin(phase)
        pulse=sin(pi*t)**2
        fall=t*t*(3-2*t) if name=="die" else 0
        turn=pulse if name=="attack" else -pulse if name=="attack2" else 0
        flare=pulse if name=="alert" else 0
        sound=pulse*(.8-.2*cos(3*phase)) if name=="call" else 0
        glance=pulse*wave if name=="idle2" else 0
        feed=pulse if name=="feed" else 0
        dizzy=pulse if name=="stun" else 0
        hit=pulse if name=="hit" else 0
        launch=name in ("run","splash_strike")
        leap=0
        dy=.017*wave-.124*fall-.07*dizzy+.078*flare
        if launch:
            u=min(1,max(0,(t-.18)/.64))
            leap=4*u*(1-u)
            dy=(.48 if name=="splash_strike" else .28)*leap-.092*wave**4
        if name=="land":
            dy=-.114*sin(pi*t**.71)**2
        nod=.26*abs(turn)+.34*feed-.42*hit-.31*sound+.16*dizzy-.38*wave*leap+.13*fall
        look=.71*turn+.23*wave*dizzy+.65*glance+.43*fall+.14*feed*wave
        pose={"trunk":(0,.11*turn),"neck":(.59*nod,.57*look),
              "skull":(.41*nod+.044*wave,.43*look,.21*dizzy*wave),
              "jaw":(.032*pulse+.28*sound+.37*abs(turn)+.19*leap+.13*feed,0),
              "throat":(.48*sound+.07*pulse,0)}
        for i in range(-2,3):
            ripple=sin(phase-.79*i)
            pose[f"sail_{i}"]=(.077*ripple+.19*leap,.032*ripple,-.095*i*(flare+sound)+.078*ripple)
        for side in (-1,1):
            pose[f"eye_{side}"]=(.12*wave-.22*fall,.31*look+side*.18*wave)
        for leg,(side,rear,hip,knee,heel) in self.chains.items():
            lift=travel=0
            if name=="walk":
                step=side*(-1 if rear else 1)
                lift=.126*max(0,step*wave)
                travel=-.123*step*cos(phase)
            elif launch:
                lift=max(0,dy)+.155*leap
                travel=(-.32 if rear else .17)*leap*cos(pi*u)
            elif not rear:
                lift=.17*abs(turn)
                travel=.19*abs(turn)+.09*fall
            upper,lower=Runner.solve(hip,knee,heel,lift-dy,travel)
            pose[leg]=(upper,0)
            pose[leg+"_knee"]=(lower,0)
            pose[leg+"_heel"]=(-upper-lower,0)
            pose[leg+"_palm"]=(.44*lift,side*(.46*lift+.11*fall))
        return {self.index[k]:v for k,v in pose.items()},dy


def wet(animal,p,s,t,rest,xyz,n):
    y=xyz[...,1];x=xyz[...,0];z=xyz[...,2];base=np.array(animal.hide)
    shade=.81+.20*n[...,1]+.07*n[...,2]
    if p.material=='wing':
        fan=(s+.20*t)*5;vein=np.exp(-((fan-np.round(fan))/.065)**2)
        base=np.array([222,182,108])*(1-.56*vein[...,None]);shade+=.14*np.cos(13*t)
    elif p.material=='light':
        base=np.array([255,192,77])
        shade+=.29*n[...,1]
    elif p.material=='eye':
        base=np.array([188,169,101])*(1-.91*np.exp(-((s-.5)/.086)**2))[...,None]
    elif p.material=='ridge':
        base=np.array([92,124,100]);shade+=.18*np.cos(13*t)+.08*np.cos(40*s+7*t)
    elif p.material in ('skin','flank','face','brow','web','lip'):
        freckles=np.maximum(0,np.cos(22*x+10*z)*np.sin(30*z+7*y))**7
        shade+=.19*freckles+.06*np.cos(8*x-7*z)*np.sin(8*y)+.14*np.maximum(n[...,1]*n[...,2],0)**2
    elif p.material=='abdomen':
        shade+=.16*np.cos(34*t)
        base=base+(np.array([242,167,45])-base)*np.clip((t-.66)*7,0,1)[...,None]
    return base*shade[...,None]
def dress(w,trade):
    if trade=='merchant':
        for i in range(3):
            x=(i-1)*.068;w.tube([(x,1.04,-.166,.034,.032),(x+.04,1.42,-.163,.030,.030),(x+.07,1.64,-.16,.02,.018)],9,'strap',fixed(8),1.3)
    else:
        w.loft([(1.23,0,0,.26,.154),(1.32,0,0,.29,.157),(1.45,0,0,.119,.102)],18,'canvas',fixed(9),detail=2)
if __name__=='__main__':
    extras=[("idle2",61),("stun",41),("alert",34),("call",53),("feed",50),("land",38)]
    gnat=Gnat()
    export(gnat,gnat.groups,wet,extras,
           {0:{"eye":(3,6),"leg":(2,4),"wing":(4,9),"carapace":(5,9),"abdomen":(4,6),
               "face":(4,7),"feelers":(2,3),"light":(2,4)},
            1:{"eye":(2,4),"wing":(4,5),"leg":(2,3),"abdomen":(4,4),"light":(2,3)},
            2:{"face":(4,5),"carapace":(4,7),"wing":(4,5),"leg":(2,3),
               "abdomen":(4,4),"eye":(2,4),"light":(2,3)},
            3:{"carapace":(2,6),"face":(3,4),"eye":(2,4),
               "wing":(3,4),"leg":(2,3),"light":(2,3),"feelers":(1,3)}},compact=True,compact_from=2)
    fen=Fenback()
    export(fen,fen.groups,wet,extras,
           {0:{"eye":(5,9),"ridge":(4,8),"web":(2,6),"skin":(5,7),"flank":(7,14),"lip":(2,8)},
            1:{"skin":(5,5),"ridge":(4,6),"web":(2,4)},
            2:{"skin":(3,5),"ridge":(4,4),"eye":(3,5),"web":(2,4),
               "flank":(6,12),"face":(4,8),"sac":(3,5),"brow":(3,5)},
            3:{"flank":(5,9),"face":(3,6),"skin":(4,4),"ridge":(4,5),
               "web":(2,4),"eye":(2,4)}},compact=True,compact_from=2)
    worker('reedwright','merchant',cloth=(82,107,87),accessory=dress)
    worker('lamp-nurse','healer',cloth=(113,88,104),accessory=dress)
