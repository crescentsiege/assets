"""Bellwater moths. Jointed antennae, six grasping legs and four flexing wings."""
from dataclasses import replace
from math import pi, sin, cos

import numpy as np

from articulation import export
from fauna import Creature
from pelage import paint, sculpt
from sculpt import fixed, hinge


class Waxwing(Creature):
    def anatomy(self):
        old=Creature(self.key)
        old.anatomy()
        sculpt(old)
        self.animal=replace(self.animal,budget=796)
        self.groups={"upper":[],"head":[],"hands":[],"feet":[]}

        def seat(patch,bone,centre):
            patch.root_anchors={level:(self.index[bone],np.array(centre))
                                for level in range(patch.limit+1)}

        def keep(material,skin,part,side=None):
            patch,=[p for p in old.patches if p.material==material and
                    (side is None or p.xyz[...,0].mean()*side>0)]
            patch.skin=skin
            self.patches.append(patch)
            if material=="horn":
                patch.limit=3
                seat(patch,"skull",(side*.018,.79,.251))
            if material in ("forewing","hindwing"):
                # Follow the leading and trailing edges on each side
                # of the flex joint. Close the wing at the body and tip.
                patch.compact_root=patch.compact_tip=True
                patch.taper_from=3
                seat(patch,"trunk",(side*.025,.74,.065 if material=="forewing" else .01))
            self.groups[part].append(patch)

        self.joint("trunk","root",(0,.72,0))
        self.lobe("trunk","hide",(0,.728,.042),(.121,.132,.171),1.5)
        self.groups["upper"].append(self.patches[-1])
        self.joint("neck","trunk",(0,.77,.14573))
        self.joint("skull","neck",(0,.77,.247))
        keep("ruff",fixed(self.index["neck"]),"upper")
        collar=self.patches[-1]
        collar.limit=3
        seat(collar,"trunk",(0,.728,.075))
        for mat in ("skull","snout"):
            keep(mat,fixed(self.index["skull"]),"head")
        for side in (-1,1):
            stem=f"feeler_{side}"
            self.joint(stem,"skull",(side*.042,.831,.308))
            self.joint(stem+"_club",stem,(side*.138,.981,.335))
            keep("horn",hinge(self.index[stem],self.index[stem+"_club"],.978,.064),"head",side)
        self.joint("abdomen","trunk",(0,.708,-.042))
        self.joint("tail","abdomen",(0,.684,-.201))
        self.tube("abdomen","hide",[(0,.72,-.027),(0,.699,-.12),(0,.684,-.201),
                  (0,.662,-.296),(0,.654,-.389)],
                  [(.089,.084),(.105,.103),(.094,.081),(.056,.048),(.012,.011)],1.48)
        patch=self.patches[-1]
        patch.rest=patch.xyz.copy()
        patch.rest[...,1]=-patch.xyz[...,2]
        patch.skin=hinge(self.index["abdomen"],self.index["tail"],.201,.084)
        self.groups["upper"].append(patch)
        for side in (-1,1):
            for fore in (True,False):
                wing="forewing" if fore else "hindwing"
                root=f"{wing}_{side}"
                pivot=(side*.048,.72,.09 if fore else -.06)
                fold=(side*.39,1.023,.142) if fore else (side*.31,.63,-.19)
                self.joint(root,"trunk",pivot)
                self.joint(root+"_tip",root,fold)
                keep(wing,hinge(self.index[root],self.index[root+"_tip"],abs(fold[0]),.15),
                     "hands" if fore else "feet",side)
            # Preserve the first landing pair at every distance. Keep the
            # rear pair at medium range and spend the far budget on wing tips.
            for i in range(3):
                foot=f"leg_{side}_{i}"
                z=.135-.1*i
                upper=(side*.067,.674,z)
                knee=(side*(.174+.033*i),.598,z+.057-.053*i)
                toe=(side*(.104+.05*i),.463,z+.145-.147*i)
                self.joint(foot,"trunk",upper)
                self.joint(foot+"_tibia",foot,knee)
                self.tube(foot,"leg",[upper,knee,toe],[(.022,.018),(.018,.016),(.008,.009)],
                          .93,8,(3,1,2)[i])
                patch=self.patches[-1]
                patch.ends=(False,True)
                seat(patch,"trunk",(side*.021,.699,.04+.34*(z-.04)))
                patch.skin=hinge(self.index[foot+"_tibia"],self.index[foot],.598,.065)
                self.groups["upper"].append(patch)
        # Fan the little end caps from a rim vertex. This leaves
        # room for a short collar even at the farthest distance.
        for patch in self.patches:
            if patch.material in ("leg","horn","hide","ruff"):
                patch.convex_caps=True

    def motion(self,action,t,name):
        wave=sin(2*pi*t)
        pulse=sin(pi*t)**2
        fall=t*t*(3-2*t) if name=="die" else 0
        flutter={"idle":4,"idle2":5,"run":3,"walk":3,"dust_veil":6,
                 "stun":2,"fan":5,"alight":3}.get(name,3)
        beat=2*pi*flutter*t
        turn=tilt=bow=fold=0
        height=.038*wave+.012*sin(beat)
        amplitude=.62
        if name=="idle2":
            turn=.52*wave*pulse
            height+=.084*pulse
        elif name in ("walk","run"):
            tilt=(.27 if name=="run" else .14)
            amplitude=.73
        elif name in ("attack","attack2"):
            turn=(.61 if name=="attack" else -.61)*pulse
            tilt=(.35-.32*wave)*pulse
            height-=.12*pulse
        elif name=="hit":
            tilt=-.51*pulse
            turn=.3*pulse
        elif name=="die":
            fold=sin(pi*.5*min(1,1.55*t))**2
            height=height*(1-fall)-.478*fall
            tilt=.11*fall
        elif name=="stun":
            amplitude*=1-.82*pulse
            turn=.64*sin(6*pi*t)*pulse
            height-=.26*pulse
            tilt=.18*pulse
        elif name=="dust_veil":
            amplitude+=.18*pulse
            turn=.58*wave*pulse
            height+=.132*pulse
        elif name=="fan":
            bow=-.36*pulse
            tilt=-.19*pulse
        elif name=="alight":
            fold=pulse
            height-=.483*pulse
        elif name=="nectar":
            height-=.22*pulse
            tilt=.53*pulse
            bow=.32*pulse
        elif name=="signal":
            bow=-.42*pulse
            turn=.51*wave*pulse
        joints={}
        def pose(key,pitch,yaw=0,roll=0):
            joints[self.index[key]]=(pitch,yaw,roll)
        pose("trunk",tilt+.046*wave,turn,.12*turn)
        pose("neck",bow-.18*tilt+.071*wave,-.27*turn)
        pose("skull",.053*sin(4*pi*t),.13*wave+.24*turn)
        pose("abdomen",.14*wave+.48*tilt-.31*fall,.12*wave-.24*turn)
        pose("tail",.19*cos(2*pi*t)-.33*fall,.14*cos(2*pi*t))
        for side in (-1,1):
            stem=f"feeler_{side}"
            pose(stem,.18*wave+.25*bow,side*(.16*cos(2*pi*t)+.43*fold))
            pose(stem+"_club",.39*cos(4*pi*t),side*.29*wave)
            for fore in (True,False):
                root=("forewing" if fore else "hindwing")+f"_{side}"
                phase=beat-(0 if fore else .65)
                # The hind pair trails the front beat. Lift slightly on
                # recovery, sweep the tips back together when settling.
                swing=amplitude*sin(phase)
                roll=(-.18 if fore else .14)+swing
                pose(root,.12*cos(phase)*(1-fold)+.41*fold,
                     side*(.17*cos(phase)+.55*fold+.21*bow),
                     side*(roll*(1-fold)+(.72 if fore else .92)*fold))
                pose(root+"_tip",.15*sin(phase-.91),
                     side*.15*cos(phase),side*.29*sin(phase-1.48)*(1-fold))
            for i in range(3):
                leg=f"leg_{side}_{i}"
                step=sin(2*pi*t+i*1.79)*side
                pose(leg,.25*step-.45*tilt,side*(.15*wave+.25*fold),side*.39*fold)
                pose(leg+"_tibia",-.31*step+.31*tilt,0,side*.29*fold)
        return joints,height


if __name__=="__main__":
    animal=Waxwing("waxwing-moth")
    animal.anatomy()
    export(animal,animal.groups,paint,[("idle2",67),("stun",38),("fan",52),
                                      ("alight",65),("nectar",44),("signal",32)],
           {0:{"forewing":(5,8),"hindwing":(5,7),"horn":(3,3),"leg":(2,3)},
            1:{"ruff":(1,4),"skull":(4,5),"hide":(3,3),"forewing":(5,6),"hindwing":(5,6),"horn":(3,3),"leg":(2,3)},
            2:{"forewing":(5,4),"hindwing":(3,4),"leg":(2,3),"horn":(2,3),
               "hide":(2,4),"skull":(3,4),"ruff":(2,3)},
            3:{"ruff":(2,3),"leg":(2,3),"forewing":(3,4),"hindwing":(3,4),"horn":(2,3),
               "hide":(2,4),"skull":(3,3)}},compact=True,compact_from=2)
