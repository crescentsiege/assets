"""Reed and ochre skippers. Folded jumping legs, fan feet and resonant throat sacs."""
from dataclasses import replace
from math import acos, atan2, cos, hypot, pi, sin

import numpy as np

from articulation import export
from fauna import Creature
from pelage import paint as coat
from wildlife import mix, smooth


def paint(animal,p,s,t,rest,xyz,n):
    x,y,z=np.moveaxis(xyz,-1,0)
    if p.material=="iris":
        # Project onto an oblique axis so the pupil reads in profile too.
        a,b,c=np.moveaxis(n,-1,0)
        facing=.55*np.sign(x)*a+.835*c
        side=.835*np.sign(x)*a-.55*c
        r=np.hypot(side,b)
        gold=.62+.23*np.cos(22*np.arctan2(b,side))+.13*np.sin(r*26)
        colour=mix((161,74,25),(255,233,129),gold)
        dark=np.maximum(1-smooth(.61,.82,facing),1-smooth(.79,1.02,np.hypot(side/.58,b/.23)))
        colour=mix(colour,(20,26,27),dark)
        lid=mix((61,99,52),(113,152,77),.5+.48*b)
        colour=mix(lid,colour,smooth(.3,.56,facing))
        return mix(colour,(254,255,213),smooth(.26,.08,np.hypot(side+.28,b-.24))*(facing>.5))
    if p.material in {"jaw","sac"}:
        stripe=np.exp(-((y-.236+.14*(z-.32))/.011)**2)
        shade=.47+.31*n[...,1]+.09*np.sin(180*x)+.11*n[...,2]
        colour=mix((144,100,43),(255,231,137),shade)
        return mix(colour,(52,62,34),.86*stripe)
    colour=coat(animal,p,s,t,rest,xyz,n)
    if p.material=="web":
        veins=.46+.23*np.sin(s*43)+.26*t
        return mix(colour,(229,148,47),veins)
    if p.material=="hide":
        # The pale lateral marking turns up across the folded hind thigh.
        band=np.exp(-((y+.22*z-.22)/.019)**2)
        colour=mix(colour,(238,206,100),.80*band*abs(n[...,0]))
    return colour


class Skipper(Creature):
    def anatomy(self):
        self.animal=replace(self.animal,budget=792)
        self.joint("trunk","root",(0,.202,0))
        self.lobe("trunk","hide",(0,.204,-.029),(.178,.151,.243),1.47,24)
        self.joint("neck","trunk",(0,.243,.086))
        self.lobe("neck","ruff",(0,.22,.128),(.148,.115,.142),1.13)
        self.joint("skull","neck",(0,.265,.148))
        self.lobe("skull","hide",(0,.283,.237),(.185,.108,.146),2.15,24)
        self.joint("jaw","skull",(0,.225,.157))
        self.lobe("jaw","jaw",(0,.211,.259),(.156,.048,.135),1.63)
        self.joint("throat","jaw",(0,.198,.181))
        self.lobe("throat","sac",(0,.165,.246),(.104,.067,.080),1.3,limit=2)
        for side in (-1,1):
            eye,cheek=f"eye_{side}",f"cheek_{side}"
            base=(side*.11,.353,.267)
            self.joint(eye,"skull",base)
            self.lobe(eye,"iris",base,(.06,.063,.059),2.8,20,3)
            self.joint(cheek,"skull",(side*.122,.24,.153))
            self.lobe(cheek,"cheek",(side*.159,.217,.21),(.058,.061,.075),1.1)
        self.groups={"upper":self.patches[:2],"head":self.patches[2:],"hands":[],"feet":[]}
        self.chains={}
        for side in (-1,1):
            for rear in (False,True):
                start=len(self.patches)
                if rear:
                    anchors=[(.119,.205,-.156),(.251,.119,-.016),(.235,.043,-.217),(.245,.029,-.136)]
                    radius=.082
                else:
                    anchors=[(.13,.228,.105),(.241,.116,.051),(.217,.038,.19),(.234,.026,.264)]
                    radius=.047
                hip,knee,heel,toe=[(side*x,y,z) for x,y,z in anchors]
                name=f"leg_{side}_{int(rear)}"
                self.chains[name]=(side,rear,hip,knee,heel)
                self.joint(name,"trunk",hip)
                self.joint(name+"_knee",name,knee)
                self.joint(name+"_heel",name+"_knee",heel)
                self.joint(name+"_toe",name+"_heel",toe)
                # One continuous sleeve through both bends. The seam rings
                # share the two adjoining bones, even at the flexed knee.
                r=radius
                self.tube(name,"haunch" if rear else "foreleg",
                          [hip,np.mean([hip,knee],axis=0),knee,np.mean([knee,heel],axis=0),heel,toe],
                          [(r,r),(1.22*r,r),(.79*r,.74*r),(.52*r,.47*r),
                           (.034,.029),(.026,.021)],1.0)
                patch=self.patches[-1]
                patch.ends=(True,True)
                # The rest channel carries the ring number for skinning.
                # The painter uses world coordinates from the separate surface.
                patch.rest=patch.xyz.copy()
                patch.rest[...,1]=np.arange(6)[:,None]
                def skin(v,base=self.index[name]):
                    i=(0,0,0,1,1,2)[round(v)]
                    w=(0,0,.55,0,.64,1)[round(v)]
                    return (base+i,base+i+1),w
                patch.skin=skin
                patch.taper_from=3
                patch.compact_root=True
                if rear:
                    patch.root_anchors={3:(self.index["trunk"],(side*.065,.202,-.103))}
                if not rear:
                    # Keep the shoulder inside the small angular torso.
                    patch.root_anchors={1:(self.index["trunk"],(side*.106,.228,.088)),
                                        3:(self.index["trunk"],(side*.072,.215,.060))}
                # The two outside lobes splay farther than the middle toe.
                for i in (-1,0,1):
                    x,y,z=toe
                    length=.104 if rear else .074
                    self.tube(name+"_toe","web",[toe,(x+i*.028,.021,z+.036),
                              (x+i*.057,.019,z+length-.019*abs(i))],
                              [(.018,.016),(.023,.012),(.009,.006)],.94,8,3 if not i else 1)
                    self.patches[-1].ends=(False,True)
                    self.patches[-1].compact_tip=True
                self.groups["feet" if rear else "hands"].extend(self.patches[start:])

    @staticmethod
    def bend(hip,knee,heel,lift,advance):
        # Work in the sagittal plane, keeping the sideways spread of each
        # leg. Select the knee solution on the same side as the bind pose.
        a,b=knee[1]-hip[1],knee[2]-hip[2]
        c,d=heel[1]-knee[1],heel[2]-knee[2]
        r,s=hypot(a,b),hypot(c,d)
        y,z=a+c+lift,b+d+advance
        elbow=acos(max(-1,min(1,(y*y+z*z-r*r-s*s)/(2*r*s))))
        if a*d<b*c:
            elbow=-elbow
        angle=atan2(z,y)-atan2(s*sin(elbow),r+s*cos(elbow))
        def delta(v):
            return (v+pi)%(2*pi)-pi
        return delta(angle-atan2(b,a)),delta(elbow-atan2(d,c)+atan2(b,a))

    def motion(self,action,t,name):
        phase=2*pi*t
        wave=sin(phase)
        pulse=sin(pi*t)**2
        fall=t*t*(3-2*t) if name=="die" else 0
        lift=turn=twist=0
        height=.006*wave
        nod=-.034*wave
        jaw=.034*pulse
        call=.18*pulse
        if name in ("run","bank_leap"):
            # Compress, leave the ground with the toes trailing, then pull
            # the heels forward before planting the front feet.
            u=max(0,min(1,(t-.18)/.61))
            lift=4*u*(1-u)
            height=(.31 if name=="bank_leap" else .128)*lift-.034*sin(phase)**4
            nod=-.27*lift*cos(pi*u)
        elif name=="walk":
            height=.012*sin(phase*2)
            twist=.041*wave
        elif name=="idle2":
            turn=.68*wave*pulse
            nod=-.18*pulse
            call=.53*sin(2*pi*t)**2
        elif name=="call":
            nod=-.27*pulse
            call=pulse*(.81-.17*cos(phase*3))
            jaw=.3*call
        elif name=="alert":
            height=.036*pulse
            nod=-.19*pulse
            turn=.38*pulse
        elif name=="land":
            height=-.038*sin(pi*t**.62)**2
            nod=.16*wave
        elif name in ("attack","attack2","feed"):
            side={"attack":1,"attack2":-1,"feed":0}[name]
            turn=side*.39*pulse
            twist=side*.12*pulse
            height=(.028 if side else -.025)*pulse
            nod=(.32 if side else .49)*pulse-.27*wave*pulse
            jaw=(.77 if side else .27)*sin(pi*min(t/.72,1))**2
        elif name=="hit":
            nod=-.42*pulse
            turn=-.38*pulse
            height=-.02*pulse
        elif name=="stun":
            nod=.27*pulse
            turn=.46*sin(phase*2)*pulse
            height=-.031*pulse
        elif name=="die":
            height=-.045*fall
            nod=.28*fall
            turn=.52*fall
            jaw=.29*fall
        joints={}
        def pose(bone,pitch,yaw=0):
            joints[self.index[bone]]=(pitch,yaw)
        pose("trunk",-.09*lift,twist)
        pose("neck",nod*.7,turn*.61)
        pose("skull",nod*.3,turn*.39)
        pose("jaw",jaw)
        pose("throat",.68*call)
        for sign in (-1,1):
            pose(f"cheek_{sign}",.14*call,sign*.58*call)
            pose(f"eye_{sign}",.23*wave*pulse-.33*fall,turn*.51+sign*.13*pulse)
        for leg,(side,rear,hip,knee,heel) in self.chains.items():
            stride=advance=curl=0
            if name=="walk":
                step=wave*side*(-1 if rear else 1)
                stride=.049*max(0,step)
                advance=-.059*cos(phase)*side*(-1 if rear else 1)
                curl=.28*max(0,step)
            elif name in ("bank_leap","run"):
                stride=max(0,height)+(.052 if rear else .046)*lift
                advance=(-.141 if rear else .08)*lift*cos(pi*u)
                curl=(.83 if rear else .31)*lift
            elif name in ("attack","attack2") and not rear:
                stride=.075*pulse*(1+side*turn)
                advance=.086*pulse
                curl=.29*pulse
            elif fall:
                advance=(-.031 if rear else .036)*fall
                stride=.017*fall
            upper,lower=self.bend(hip,knee,heel,stride-height,advance)
            pose(leg,upper)
            pose(leg+"_knee",lower)
            pose(leg+"_heel",curl-upper-lower)
            pose(leg+"_toe",-.81*curl,side*(.16*lift+.19*fall+.52*stride))
        return joints,height


if __name__=="__main__":
    skipper=Skipper("reed-skipper")
    skipper.anatomy()
    # Retain the wide middle contour of the torso and both eyes.
    # The tips taper beyond the toe ring that makes ground contact.
    export(skipper,skipper.groups,paint,[("idle2",71),("stun",39),("call",52),
                                         ("alert",28),("feed",46),("land",18)],
           {0:{"haunch":(5,5),"foreleg":(5,4),"iris":(4,6),"sac":(3,5)},
            1:{"haunch":(4,4),"foreleg":(4,3)},2:{"haunch":(4,3),"foreleg":(4,3),"web":(2,4),
               "hide":(4,6),"jaw":(2,4),"sac":(2,4),"iris":(3,5)},
            3:{"haunch":(4,3),"foreleg":(3,3),"hide":(3,4),"iris":(2,3),"jaw":(2,3),"web":(2,4)}},compact=True,compact_from=2)
