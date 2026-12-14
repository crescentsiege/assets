"""Stone wardens. Moving masonry shells with light between the plates."""
from dataclasses import replace
from math import sin, cos, pi
import sys

import numpy as np

from articulation import export
from fauna import Creature
from pelage import paint as rock
from stride import Runner
from wildlife import mix, smooth


def paint(animal,p,s,t,rest,xyz,n):
    x,y,z=np.moveaxis(xyz,-1,0)
    if p.material=="ember":
        return mix((192,69,23),(255,230,131),.38+.57*n[...,2]+.12*np.sin(y*52))
    if p.material=="socket":
        return mix((23,28,29),(59,47,45),np.maximum(n[...,1],0))
    rgb=rock(animal,p,s,t,rest,xyz,n)
    if p.material=="slab":
        groove=.22+.044*np.cos(10*pi*s)
        rgb=mix(rgb,(49,45,40),.86*np.exp(-((t-groove)/.052)**2))
        rgb=mix(rgb,(207,149,58),.86*np.exp(-((t-groove-.06)/.026)**2))
    if p.material=="stone":
        rgb*=.84+.20*smooth(.14,.88,t[...,None])
    return rgb


class Warden(Creature):
    def anatomy(self):
        self.animal=replace(self.animal,budget=2612)
        self.groups={"upper":[],"head":[],"hands":[],"feet":[]}
        def block(part,bone,mat,x,y,z,w,h,d,limit=3):
            self.tube(bone,mat,[(x,y+h*t,z) for t in (0,.14,.79,1)],
                      [(w*u,d*u) for u in (.76,1,.974,.73)],1.4,8,limit)
            # When only the two end rings remain, joining the narrow
            # bevels pinches the entire shaft. Keep the broad faces.
            def simplify(xyz,lod):
                xyz[0,:,::2]=xyz[1,:,::2]
                xyz[-1,:,::2]=xyz[-2,:,::2]
                if lod==3 and bone.endswith("_hand"):
                    # Include the curled fingertips in the fist silhouette.
                    xyz[0,:,1]-=.097
                    xyz[0,:,2]+=.039
                return xyz
            self.patches[-1].single_section=simplify
            self.groups[part].append(self.patches[-1])

        self.joint("hip","root",(0,1.11,0))
        block("upper","hip","slab",0,.92,0,.394,.31,.236)
        self.joint("spine","hip",(0,1.12,0))
        block("upper","spine","socket",0,1.08,0,.244,.43,.196)
        for i in range(2):
            block("upper","spine","stone",0,1.206+.131*i,0,.298+i*.044,.12,.201+i*.021,2)
        self.joint("chest","spine",(0,1.39,0))
        block("upper","chest","slab",0,1.41,0,.469,.519,.261)
        block("upper","chest","socket",0,1.469,.237,.153,.313,.061)
        self.joint("heart","chest",(0,1.626,.26))
        block("upper","heart","ember",0,1.514,.29,.078,.208,.044)
        self.joint("neck","chest",(0,1.842,0))
        block("upper","neck","socket",0,1.78,0,.207,.29,.169)
        self.joint("skull","neck",(0,2,.041))
        block("head","skull","stone",0,1.965,.033,.346,.412,.313)
        block("head","skull","socket",0,2.025,.286,.263,.221,.079)
        self.joint("jaw","skull",(0,2.052,.093))
        block("head","jaw","slab",0,1.916,.247,.226,.149,.166)
        for side in (-1,1):
            brow=f"brow_{side}"
            self.joint(brow,"skull",(side*.14,2.248,.241))
            block("head",brow,"stone",side*.148,2.174,.324,.184,.136,.131)
            block("head","skull","ember",side*.114,2.095,.36,.082,.078,.034)
            block("head","skull","slab",side*.256,2.227,.078,.093,.235,.139,3)
        for side in (-1,1):
            shoulder=f"shoulder_{side}"
            arm=f"arm_{side}"
            self.joint(shoulder,"chest",(side*.382,1.81,0))
            block("hands",shoulder,"slab",side*.511,1.578,0,.28,.529,.31)
            self.joint(arm,shoulder,(side*.522,1.78,0))
            block("hands",arm,"stone",side*.582,1.303,0,.151,.49,.157)
            self.joint(arm+"_elbow",arm,(side*.609,1.37,.017))
            block("hands",arm+"_elbow","socket",side*.609,1.251,.014,.162,.225,.164)
            block("hands",arm+"_elbow","slab",side*.636,.972,.058,.201,.336,.218)
            self.joint(arm+"_hand",arm+"_elbow",(side*.64,1.02,.077))
            block("hands",arm+"_hand","stone",side*.646,.792,.109,.203,.231,.218)
            for i in range(3):
                digit=f"finger_{side}_{i}"
                self.joint(digit,arm+"_hand",(side*(.507+.134*i),.841,.192))
                block("hands",digit,"slab",side*(.507+.134*i),.674+.028*(i%2),.179,.078,.198,.114,2)
        self.chains={}
        for side in (-1,1):
            leg=f"leg_{side}"
            hip,knee,ankle=(side*.207,1.101,0),(side*.248,.594,.176),(side*.273,.156,-.045)
            self.chains[leg]=(hip,knee,ankle)
            self.joint(leg,"hip",hip)
            self.tube(leg,"stone",[hip,knee],[(.192,.187),(.158,.151)],1.4,10)
            self.groups["feet"].append(self.patches[-1])
            self.joint(leg+"_knee",leg,knee)
            block("feet",leg+"_knee","socket",side*.246,.472,.167,.164,.267,.148)
            self.tube(leg+"_knee","slab",[knee,np.mean([ankle,knee],0),ankle],
                      [(.166,.173),(.18,.193),(.133,.14)],1.63,10)
            self.groups["feet"].append(self.patches[-1])
            self.joint(leg+"_ankle",leg+"_knee",ankle)
            block("feet",leg+"_ankle","stone",side*.273,.005,.008,.205,.247,.249)
            self.joint(leg+"_toe",leg+"_ankle",(side*.273,.121,.133))
            block("feet",leg+"_toe","slab",side*.273,.007,.261,.202,.146,.171)

    def motion(self,action,t,name):
        wave=sin(2*pi*t)
        pulse=sin(pi*t)**2
        fall=t*t*(3-2*t) if name=="die" else 0
        rise=.009*wave
        turn=bend=scan=lift=0
        glow=.17*wave
        stride=name in ("walk","run")
        if stride:
            bend=.19 if name=="run" else .08
            rise=(.048 if name=="run" else .026)*sin(4*pi*t)
            turn=.15*wave
        elif name=="idle2":
            scan=.81*pulse*wave
            lift=.24*pulse
        elif name in ("attack","attack2"):
            turn=(.56 if name=="attack" else -.56)*pulse
            bend=.26*pulse
            rise=-.097*pulse
            lift=1.2*pulse
        elif name=="hit":
            bend=-.36*pulse
            turn=.26*pulse
        elif name=="slab_fall":
            bend=.63*pulse
            lift=1.1*pulse
            rise=-.27*pulse
        elif name=="stun":
            bend=.29*pulse
            scan=.6*sin(4*pi*t)*pulse
            rise=-.139*pulse
        elif name=="die":
            rise=-.53*fall
            bend=.68*fall
            turn=.13*fall
            lift=.76*fall
        elif name=="signal":
            lift=1.74*pulse
            scan=.48*pulse
        elif name=="wake":
            glow=1.57*pulse
            bend=-.24*pulse
            lift=.42*pulse
        elif name=="listen":
            scan=-.73*pulse
            bend=.22*pulse
        elif name=="kneel":
            rise=-.38*pulse
            lift=.62*pulse
            bend=.42*pulse
        joints={}
        def pose(key,x,y=0,z=0):
            joints[self.index[key]]=(x,y,z)
        pose("hip",0,0,.009*wave)
        pose("spine",bend*.57,turn*.59)
        pose("chest",bend*.43,turn*.41)
        pose("heart",.14*wave,glow)
        pose("neck",-.41*bend,scan*.52)
        pose("skull",.061*wave+.23*fall,scan*.48)
        pose("jaw",.083*pulse+.15*abs(glow))
        for side in (-1,1):
            pose(f"brow_{side}",.058*wave,0,side*(.17*pulse+.22*fall))
            swing=side*wave*(.64 if name=="run" else .36) if stride else .046*wave
            arm=f"arm_{side}"
            reach=lift
            if name in ("attack","attack2"):
                reach+=turn*side
            if name=="signal" and side<0:
                reach*=.17
            pose(f"shoulder_{side}",-.17*reach,0,side*.08*pulse)
            pose(arm,swing-reach,-side*.14*reach,side*(.11+.11*pulse))
            pose(arm+"_elbow",-.18-.39*reach)
            pose(arm+"_hand",.19*reach+.12*wave)
            for i in range(3):
                pose(f"finger_{side}_{i}",.52*pulse+.18*sin(2*pi*t+i*.71))
            leg=f"leg_{side}"
            phase=side*wave
            up=(.23 if name=="run" else .115)*max(0,phase)**2 if stride else 0
            travel=(-.41 if name=="run" else -.26)*side*cos(2*pi*t) if stride else 0
            a,b=Runner.solve(*self.chains[leg],up-rise,travel)
            pose(leg,a)
            pose(leg+"_knee",b)
            pose(leg+"_ankle",-a-b)
            pose(leg+"_toe",-.71*up)
        return joints,rise


if __name__=="__main__":
    animal=Warden(sys.argv[1])
    animal.anatomy()
    export(animal,animal.groups,paint,[("idle2",76),("stun",46),("signal",58),
                                      ("wake",64),("listen",45),("kneel",56)],
           {2:{"slab":(1,6),"stone":(1,6),"socket":(1,5),"ember":(1,4)},
            3:{"slab":(1,4),"stone":(1,4),"socket":(1,4),"ember":(1,4)}})
