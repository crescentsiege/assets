"""Jointed mammal gait library. Keep paws level while the body rises and turns."""
from dataclasses import replace
from math import pi, sin, cos, atan2, hypot, acos

import numpy as np

from articulation import export
from fauna import Creature
from pelage import paint as coat, sculpt
from sculpt import fixed
from wildlife import mix, smooth


def paint(animal,p,s,t,rest,xyz,n):
    x,y,z=np.moveaxis(xyz,-1,0)
    if p.material=="jaw":
        pale=(230,193,142) if animal.special=="feint" else (157,122,96)
        return mix(pale,(50,32,31),smooth(-.13,.63,n[...,1]))
    if p.material=="paw":
        if animal.special=="feint":
            colour=mix((31,25,26),(81,54,39),smooth(-.41,.94,n[...,1]))
            groove=np.exp(-((abs(n[...,0])-.36)/.07)**2)
            return colour*(1-.54*groove*smooth(.4,.73,n[...,2]))[...,None]
        return mix((34,33,33),(109,96,83),smooth(-.3,.86,n[...,1]))
    rgb=coat(animal,p,s,t,rest,xyz,n)
    if p.material in ("foreleg","haunch"):
        if animal.special=="feint":
            dark=smooth(.25,.119,y+.018*np.cos(110*x))
            rgb=mix(rgb,(48,34,31),dark*.88)
        else:
            rgb*=smooth(-.035,.24,y)[...,None]*.53+.47
    if p.material=="ear":
        rgb=mix(rgb,(41,31,37),smooth(.55,.84,t))
    return rgb


# Half-width at ribcage, body length from spine centre to hip, leg origin,
# leg girth, sole depth and budget.
BUILD={
    "bramble-vixen":(.17,.209,.52,.058,.044,1536),
    "slateback-boar":(.29,.31,.60,.094,.066,1756),
    "scree-ram":(.26,.223,.79,.082,.061,2156),
}


class Runner(Creature):
    fall_depth=.39

    def anatomy(self):
        old=Creature(self.key)
        old.anatomy()
        sculpt(old)
        width,depth,h,r,sole,budget=BUILD[self.key]
        self.animal=replace(self.animal,budget=budget)
        self.groups={"upper":[],"head":[],"lower":[],"hands":[],"feet":[]}
        fox=self.key=="bramble-vixen"
        boar=self.key=="slateback-boar"
        self.h=h
        for i in (1,2,3):
            name,parent,position=old.rig[i]
            self.joint(name,old.rig[parent][0],position)
        _,y,z=old.rig[3][2]
        self.joint("jaw","skull",(0,y-.25*width,z+.13*width))
        self.lobe("jaw","jaw",(0,y-.481*width,z+(.15 if fox else .179 if boar else .142)),
                  (.51*width,.244*width,.146 if fox else .15),1.44,16,2)
        self.groups["head"].append(self.patches[-1])
        for side in (-1,1):
            self.joint(f"ear_{side}","skull",(side*.56*width,y+.36*width,z))
        for part in old.patches:
            bone=old.rig[part.skin(None)[0][0]][0]
            if bone.startswith(("leg_","tail")):
                continue
            if part.material=="ear":
                bone="ear_1" if part.xyz[...,0].mean()>0 else "ear_-1"
            part.skin=fixed(self.index[bone])
            self.patches.append(part)
            self.groups["upper" if bone in ("trunk","neck") else "head"].append(part)
        # Three pivots carry the brush from the rump to the pale tip. The
        # shorter curls and docked tails use the same delayed motion.
        start=-depth*1.15
        length=.65 if fox else .30 if boar else .244
        def spine(t):
            lift=.115*sin(pi*t)-.128*t if fox else (.061*sin(2*pi*t)-.118*t)
            return (.046*sin(3*t),h+.036+lift,start-t*length)
        for i in range(3):
            self.joint(f"brush_{i}","trunk" if i==0 else f"brush_{i-1}",spine(i/3))
        widths=(.057,.099,.118,.129,.118,.079,.014) if fox else (
                (.043,.038,.025,.024,.032,.046,.013) if boar else (.069,.087,.095,.087,.074,.043,.015))
        self.tube("brush_0","tail",[spine(i/6) for i in range(7)],[(w,.92*w) for w in widths],1.92)
        tail=self.patches[-1]
        tail.rest=tail.xyz.copy()
        tail.rest[...,1]=np.arange(7)[:,None]
        def brush(v):
            a=self.index["brush_0"]+int(v>3)
            return (a,a+1),(.0,.0,.5,1,.5,1,1)[round(v)]
        tail.skin=brush
        self.groups["lower"].append(tail)
        self.legs_and_paws(width,depth,h,r,sole)

    def legs_and_paws(self,width,depth,h,r,sole,digits=None,*,root_inset=None):
        self.chains={}
        for side in (-1,1):
            for rear in (False,True):
                limb=f"leg_{side}_{int(rear)}"
                slot="feet" if rear else "hands"
                x=side*width*.756
                z=(-1 if rear else 1)*depth
                hip=(x,h,z)
                knee=(x*1.19,h*.63,z+h*(.172 if rear else -.163))
                ankle=(x*1.08,h*.25,z+h*(-.163 if rear else .087))
                paw=(x*1.08,sole+.007,ankle[2]+.04)
                self.chains[limb]=(side,rear,hip,knee,ankle,paw)
                self.joint(limb,"trunk",hip)
                self.joint(limb+"_knee",limb,knee)
                self.joint(limb+"_ankle",limb+"_knee",ankle)
                self.joint(limb+"_pad",limb+"_ankle",paw)
                rings=[hip,np.mean([hip,knee],0),knee,np.mean([knee,ankle],0),ankle,paw]
                if root_inset:
                    # A wide stance can put the hip pivot outside the flank.
                    # Seat the shoulder ring inside without moving the joint or foot.
                    rings[0]=(x-side*root_inset[int(rear)],h,z)
                girth=[1.67,1.68,1,.75,.62,.55] if rear else [1.25,1.31,1,.69,.62,.57]
                self.tube(limb,"haunch" if rear else "foreleg",rings,
                          [(r*w,r*w*(1.24 if i<=2 else 1)) for i,w in enumerate(girth)],1.67)
                skin=self.patches[-1]
                skin.ends=(True,True)
                skin.rest=skin.xyz.copy()
                skin.rest[...,1]=np.arange(6)[:,None]
                def weights(v,base=self.index[limb]):
                    j=base+(0,0,0,1,1,2)[round(v)]
                    return (j,j+1),(0,0,.56,0,.61,0)[round(v)]
                skin.skin=weights
                self.lobe(limb+"_pad","paw",(paw[0],paw[1],paw[2]+.026),
                          (r*.94,sole,r*1.39),1.44,16,3)
                self.groups[slot].extend(self.patches[-2:])
                if digits:
                    digits(limb,paw,self.groups[slot])

    def seat_legs(self,anchors):
        """Set the shoulder and hip ring centres relative to the standing hips."""
        for p in self.patches:
            if p.material in ("foreleg","haunch"):
                center=p.xyz[0,:-1].mean(axis=0)
                p.root_anchors={level:(self.index["trunk"],center*(width,1,depth))
                                for level,(width,depth) in anchors.items()}

    @staticmethod
    def solve(hip,knee,ankle,lift,forward):
        # Two planar segments with a fixed lateral offset. The elbow and
        # stifle bend to opposite sides of the shoulder-to-ankle line.
        a,b=knee[1]-hip[1],knee[2]-hip[2]
        c,d=ankle[1]-knee[1],ankle[2]-knee[2]
        l,r=hypot(a,b),hypot(c,d)
        y,z=a+c+lift,b+d+forward
        theta=acos(min(1,max(-1,(y*y+z*z-l*l-r*r)/(2*l*r))))
        if a*d<b*c:
            theta=-theta
        angle=atan2(z,y)-atan2(r*sin(theta),l+r*cos(theta))
        def delta(x):
            return (x+pi)%(2*pi)-pi
        return delta(angle-atan2(b,a)),delta(theta-atan2(d,c)+atan2(b,a))

    def motion(self,action,t,name):
        wave=sin(2*pi*t)
        pulse=sin(pi*t)**2
        fall=t**2*(3-2*t) if name=="die" else 0
        h=self.h
        rise=.008*h*wave
        pitch=turn=scan=roll=air=0
        nod=-.052*wave
        gape=.025*pulse
        fox=self.key=="bramble-vixen"
        boar=self.key=="slateback-boar"
        if name=="walk":
            rise=.024*h*sin(4*pi*t)
            nod=.075*sin(4*pi*t)
        elif name=="run":
            air=max(0,sin(2*pi*t))
            rise=h*(.18*air+.055*wave)
            pitch=-.122*cos(2*pi*t)
        elif name=="idle2":
            scan=.83*wave*pulse
            nod=-.15*pulse
        elif name=="alert":
            rise=.042*h*pulse
            nod=-.21*pulse
            scan=.49*pulse
        elif name=="call":
            nod=(-.83 if fox else -.43)*pulse
            gape=.41*pulse*(.84-.16*cos(6*pi*t))
        elif name=="sniff":
            pitch=.14*pulse
            nod=(.461 if boar else .87)*pulse
            rise=-.092*h*pulse
            scan=.27*pulse*sin(6*pi*t)
        elif name=="shake":
            roll=.41*sin(8*pi*t)*pulse
            scan=.42*sin(8*pi*t-.16)*pulse
        elif name in ("attack","attack2"):
            side=1 if name=="attack" else -1
            scan=side*.51*pulse
            pitch=.16*pulse
            turn=.12*side*pulse
            nod=.28*wave*pulse
            gape=.53*sin(pi*min(1,t/.78))**2
        elif name=="hit":
            rise=-.089*h*pulse
            nod=-.48*pulse
            scan=-.36*pulse
        elif name=="stun":
            rise=-.14*h*pulse
            nod=.32*pulse
            roll=.25*sin(4*pi*t)*pulse
        elif name=="die":
            rise=-self.fall_depth*h*fall
            nod=(.26 if boar else .46)*fall
            scan=.81*fall
            roll=.36*fall
        elif name==self.animal.special:
            if fox:
                turn=-.47*wave*pulse
                scan=.68*wave*pulse
                rise=-.139*h*pulse
            elif boar:
                pitch=.25*pulse
                nod=.21*pulse
            else:
                pitch=.18*pulse
                nod=.64*pulse
                rise=-.061*h*pulse
        joints={}
        def pose(key,x,y=0,z=0):
            joints[self.index[key]]=(x,y,z)
        pose("trunk",pitch,turn)
        pose("neck",.63*nod,.5*scan)
        pose("skull",.37*nod,.5*scan,roll)
        pose("jaw",gape)
        for side in (-1,1):
            flick=sin(4*pi*t+side*.73)*pulse
            pose(f"ear_{side}",.22*flick-.54*fall,side*(.19*flick+.5*fall),.18*roll)
        for i in range(3):
            wag=(.24 if fox else .46)*sin(2*pi*t-.53*i)
            pose(f"brush_{i}",(.16*cos(2*pi*t-.61*i)-.14*fall),wag-.48*turn)
        for limb,(side,rear,hip,knee,ankle,paw) in self.chains.items():
            lift=travel=curl=0
            if name in ("walk","run"):
                if name=="walk":
                    phase=2*pi*t+side*pi*.5+(.79*pi if rear else 0)
                    step=.29
                else:
                    phase=2*pi*t+.34*side+(pi if rear else 0)
                    step=.52
                lift=h*(.184*max(0,sin(phase))**2+.166*air)
                travel=-step*h*cos(phase)
                curl=.39*max(0,sin(phase))
            elif name=="die":
                travel=(.29 if rear else .41)*h*fall
            elif name in ("attack","attack2") and not rear:
                lift=.17*h*pulse
                travel=.18*h*pulse
            # Account for the trunk's current pitch at the hip before
            # solving the sagittal chain down to the planted ankle.
            delta=rise-hip[2]*sin(pitch)
            upper,lower=self.solve(hip,knee,ankle,lift-delta,travel)
            pose(limb,upper-pitch)
            pose(limb+"_knee",lower)
            pose(limb+"_ankle",-upper-lower)
            pose(limb+"_pad",curl)
        return joints,rise


def build(key):
    animal=Runner(key)
    animal.anatomy()
    # Keep a short ridge of bristles in silhouette. Keeping every
    # tip at this scale costs the width of the boar's chest.
    crests=[p for p in animal.patches if p.material=="crest"]
    for p in crests[1::2]:
        p.limit=2
    # Keep at least one middle ring on the pads, jaw and ruff.
    # The ram needs a wider brow to carry its horns. The vixen
    # needs more sections along its long brush than the docked tails.
    middle={"foreleg":(3,4),"haunch":(3,4),"tail":(3,4),
            "jaw":(2,4),"hide":(5,7),"ruff":(2,4)}
    far={"foreleg":(2,3),"haunch":(2,3),"tail":(2,3),"paw":(2,3),
         "hide":(3,5),"ruff":(2,4),"skull":(3,5),"snout":(2,3)}
    near={}
    budgets={}
    if key=="bramble-vixen":
        middle.update(paw=(3,4),tail=(5,4),skull=(4,7),snout=(2,4))
        far.update(skull=(2,4),ruff=(2,3),tail=(3,3),snout=(2,4))
    elif key=="scree-ram":
        # Keep both coils and the outer ear rims through the first
        # reduction. A seventh section carries the curl over the brow.
        near.update(horn=(12,5),ear=(2,5))
        budgets[1]=1442
        middle.update(paw=(3,4),hide=(6,9),ruff=(2,5),skull=(6,9),
                      horn=(7,4),ear=(2,4),snout=(2,5),foreleg=(4,4),haunch=(4,4))
        for p in animal.patches:
            if p.material in ("foreleg","haunch","horn","ear","tail","ruff"):
                p.convex_caps=True
        far.update(horn=(6,4),hide=(5,7),skull=(5,8),snout=(2,5),tail=(3,3),ear=(2,3),
                   foreleg=(3,4),haunch=(3,4),paw=(2,4))
    else:
        # Keep the upward turn of the tusks in the smallest silhouette.
        middle.update(paw=(2,4),skull=(5,8),horn=(3,3))
        middle["tusk-snout"]=(2,5)
        far.update(horn=(2,3))
        far["tusk-snout"]=(2,3)
    if key=="bramble-vixen":
        animal.seat_legs({3:(.84,.91)})
        for p in animal.patches:
            if p.material in ("foreleg","haunch","tail","ruff"):
                p.convex_caps=True
        far.update(hide=(4,7),foreleg=(3,4),haunch=(3,4),paw=(2,4),skull=(4,6),tail=(4,4))
    # A nostril needs one full-width ring between its end discs
    # to reach the muzzle. A single strip floats above the nose.
    nostrils={}
    if key=="slateback-boar":
        nostrils={"nostril":(2,5)}
        # Two extra 18-triangle rims leave the first reduction’s
        # jaw, ruff and tusk sections intact.
        budgets[1]=int(animal.animal.budget*.60)+36
        animal.seat_legs({3:(.76,.89)})
        for p in animal.patches:
            if p.material in ("foreleg","haunch","tail","horn","crest"):
                p.convex_caps=True
        far.update(hide=(5,8),foreleg=(3,4),haunch=(3,4),paw=(2,4),skull=(4,7))
    export(animal,animal.groups,paint,[("idle2",72),("stun",36),("alert",34),
                                       ("call",59),("sniff",56),("shake",32)],
           {0:{**nostrils,"foreleg":(5,6),"haunch":(5,7),"tail":(6,6),"paw":(3,5),"ear":(2,5)},
            1:{**near,**nostrils,"foreleg":(4,4),"haunch":(4,5),"tail":(5,4),"paw":(2,4)},
            2:middle,3:far},level_budgets=budgets,compact=True)


if __name__=="__main__":
    import sys
    build(sys.argv[1])
