"""Bellcaps. Six legs in alternating tripods under four independently hinged scutes."""
from dataclasses import replace
from math import acos, atan2, cos, hypot, pi, sin
import sys

import numpy as np

from articulation import export
from fauna import Creature
from pelage import paint as finish, sculpt
from sculpt import fixed, hinge
from wildlife import mix, smooth


def paint(animal,p,s,t,rest,xyz,n):
    if p.material=="feeler":
        p=replace(p,material="horn")
    rgb=finish(animal,p,s,t,rest,xyz,n)
    if p.material=="shell":
        x,y,z=np.moveaxis(xyz,-1,0)
        flank=np.exp(-((abs(x)-.227)/.105)**2)
        scallop=.057*np.cos(31*x+6*z)
        # A pale cap across each plate reads against the russet grass
        # even when the road view reduces a plate to a few pixels.
        crest=smooth(.47,.695,y)
        rgb=mix(rgb,(208,83,32),.56*crest)
        crown=1-smooth(.095,.152,abs(x)+.022*np.cos(12*t))
        rgb=mix(rgb,(242,177,96),.73*crown*crest)
        gold=np.exp(-((t-.67+scallop)/.086)**2)
        seam=np.exp(-((t-.84+scallop)/.094)**2)
        rgb=mix(rgb,(43,27,34),.93*seam)
        rgb=mix(rgb,(250,196,105),.83*gold)
        pore=np.hypot((abs(x)-.252)/.086,(t-.43)/.174)
        rgb=mix(rgb,(51,31,29),.94*np.exp(-((pore-.91)/.31)**2))
        rgb=mix(rgb,(114,201,167),.89*flank*(1-smooth(.32,.74,pore)))
        rgb*=.80+.22*smooth(.21,.68,y[...,None])
    if p.material=="leg":
        rgb=mix(rgb,(60,39,43),.49)
        rgb=mix(rgb,(233,162,78),.94*np.exp(-((t-.44)/.078)**2))
    return rgb


class Bellcap(Creature):
    def anatomy(self):
        old=Creature(self.key)
        old.anatomy()
        sculpt(old)
        self.animal=replace(self.animal,budget=1692)
        self.groups={"upper":[],"head":[],"lower":[],"feet":[]}
        self.joint("trunk","root",(0,.355,0))
        self.lobe("trunk","hide",(0,.345,0),(.37,.198,.482),1.51)
        self.joint("neck","trunk",(0,.331,.218))
        self.lobe("neck","ruff",(0,.321,.31),(.222,.161,.143),1.16)
        self.groups["upper"].extend(self.patches)
        self.joint("skull","neck",(0,.324,.41))
        skull=next(p for p in old.patches if p.material=="skull")
        skull.xyz[...,1]+=.054
        skull.skin=fixed(self.index["skull"])
        self.patches.append(skull)
        self.lobe("skull","snout",(0,.28,.549),(.169,.081,.14),1.36)
        for side in (-1,1):
            jaw=f"jaw_{side}"
            self.joint(jaw,"skull",(side*.116,.238,.53))
            self.tube(jaw,"horn",[(side*.116,.238,.53),(side*.189,.181,.65),
                                  (side*.143,.193,.748),(side*.076,.234,.793)],
                      [(.064,.046),(.056,.041),(.032,.026),(.006,.006)],1.56)
            whisker=f"feeler_{side}"
            self.joint(whisker,"skull",(side*.099,.451,.489))
            self.tube(whisker,"feeler",[(side*.099,.451,.489),(side*.149,.53,.551),
                                      (side*.248,.613,.631),(side*.251,.62,.642)],
                      [(.019,.018),(.013,.011),(.037,.028),(.024,.021)],1.11,10,3)
        self.groups["head"].extend(self.patches[2:])
        for i in range(4):
            z=.249-i*.212
            joint=f"scute_{i}"
            self.joint(joint,"trunk",(0,.367,z+.125))
            w=(.392,.457,.436,.362)[i]
            h=(.481,.511,.484,.433)[i]
            self.tube(joint,"shell",[(0,h-.052,z+.153),(0,h,z+.052),(0,h+.012,z-.091),
                                     (0,h+.026,z-.155),(0,h-.019,z-.202)],
                      [(w*.69,.121),(w*.91,.193),(w,.23),(w*.96,.219),(w*.94,.143)],
                      2.66,24)
            self.groups["lower"].append(self.patches[-1])
        for side in (-1,1):
            for i in range(3):
                z=.27*(1-i)
                a=(side*.265,.324,z)
                b=(side*.581,.381,z+.21*z)
                c=(side*.738,.052,z+.44*z)
                leg=f"leg_{side}_{i}"
                self.joint(leg,"trunk",a)
                self.joint(leg+"_knee",leg,b)
                self.joint(leg+"_pad",leg+"_knee",c)
                self.tube(leg,"leg",[a,np.mean([a,b],0),b,np.mean([b,c],0),c],
                          [(.082,.073),(.089,.071),(.083,.092),(.053,.052),(.028,.027)],1.65)
                self.patches[-1].rest=self.patches[-1].xyz.copy()
                self.patches[-1].rest[...,1]=np.arange(5)[:,None]
                self.patches[-1].skin=hinge(self.index[leg],self.index[leg+"_knee"],2,.91)
                self.lobe(leg+"_pad","foot",(side*.769,.052,c[2]+.012),(.097,.046,.06),1.4,12,2)
                self.patches[-1].limit=3
                self.groups["feet"].extend(self.patches[-2:])

        # Use the saved end-disc triangles on the skull and shell rims.
        for patch in self.patches:
            patch.convex_caps=patch.material in {"leg","horn","feeler","shell"}

    @staticmethod
    def bend(lift):
        # Roll the two segments in the frontal plane to keep the foot on
        # its horizontal target as the carapace is raised or lowered.
        a,b,c,d=.316,.057,.157,-.329
        l,r=hypot(a,b),hypot(c,d)
        x,y=a+c,b+d+lift
        knee=-acos(max(-1,min(1,(x*x+y*y-l*l-r*r)/(2*l*r))))
        hip=atan2(y,x)-atan2(r*sin(knee),l+r*cos(knee))
        return hip-atan2(b,a),knee-atan2(d,c)+atan2(b,a)

    def motion(self,action,t,name):
        pulse=sin(pi*t)**2
        wave=sin(2*pi*t)
        fall=t*t*(3-2*t) if name=="die" else 0
        dy=.009*wave
        turn=nod=flare=0
        gape=.19*pulse
        if name=="idle2":
            turn=.69*wave*pulse
            flare=.48*pulse
        elif name in ("walk","run"):
            dy=.016*sin(4*pi*t)
        elif name in ("attack","attack2"):
            turn=(1 if name=="attack" else -1)*.51*pulse
            nod=-.24*wave*pulse
            gape=.75*sin(pi*min(1,t/.66))**2
        elif name=="shell_brace":
            dy=-.071*pulse
            flare=-.54*pulse
            nod=.173*pulse
        elif name=="hit":
            turn=-.5*pulse
            flare=.62*pulse
        elif name=="die":
            dy=-.121*fall
            nod=-.34*fall
            turn=.64*fall
            flare=.48*fall
        elif name=="stun":
            dy=-.045*pulse
            turn=.38*sin(6*pi*t)*pulse
        elif name=="rattle":
            flare=sin(10*pi*t)*pulse
        elif name=="alert":
            dy=.048*pulse
            turn=.52*pulse
        elif name=="forage":
            dy=-.026*pulse
            nod=.17*pulse
            gape=.52*sin(5*pi*t)**2
        elif name=="fan":
            flare=pulse
            dy=.026*pulse
        joints={}
        def pose(k,pitch,yaw=0,roll=0):
            joints[self.index[k]]=(pitch,yaw,roll)
        pose("trunk",0,.036*wave)
        pose("neck",nod*.4,turn*.46)
        pose("skull",nod*.6+.045*wave,turn*.54)
        for i in range(4):
            pose(f"scute_{i}",.039*sin(2*pi*t-.71*i)+(.23+.12*i)*flare)
        for side in (-1,1):
            pose(f"jaw_{side}",.084*wave,side*gape)
            pose(f"feeler_{side}",.26*cos(4*pi*t+side),side*(.28*wave-.44*flare))
            for i in range(3):
                leg=f"leg_{side}_{i}"
                step=lift=0
                if name in ("walk","run"):
                    sign=side*(-1)**i
                    step=(.45 if name=="run" else .27)*cos(2*pi*t)*sign
                    lift=(.123 if name=="run" else .078)*max(0,sign*wave)**2
                upper,lower=self.bend(lift-dy)
                pose(leg,0,0,side*upper)
                pose(leg+"_knee",0,step,side*lower)
                pose(leg+"_pad",0,-step,-side*(upper+lower))
        return joints,dy


if __name__=="__main__":
    animal=Bellcap(sys.argv[1])
    animal.anatomy()
    # Five sides on the narrow rear scute leave both feelers thick to the tip.
    export(animal,animal.groups,paint,[("idle2",64),("stun",33),("rattle",36),("alert",29),
                                       ("forage",49),("fan",47)],
           {0:{"leg":(4,6),"shell":(4,10),"foot":(3,5),"horn":(3,4),"feeler":(3,4)},
            1:{"leg":(4,4),"shell":(4,7),"foot":(2,4),"skull":(5,8),"hide":(4,7),"snout":(2,4),"horn":(2,3)},
            2:{"leg":(3,4),"shell":(3,8),"foot":(2,3),"hide":(4,7),
               "ruff":(3,5),"skull":(5,8),"snout":(3,4),"horn":(3,3),"feeler":(3,3)},
            3:{"foot":(2,3),"leg":(2,3),"shell":(2,6),"hide":(3,6),
               "ruff":(2,3),"skull":(5,6),"snout":(2,4),"horn":(2,3)}},compact=True,compact_from=2,
           patch_minimums={3:{id(animal.groups["lower"][-1]):(2,5)}})
