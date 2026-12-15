"""Pool drakes. Rippling crests, movable cheek fans and webbed claws."""
from dataclasses import replace
from math import pi,sin,cos
import sys

import numpy as np

from articulation import export
from fauna import Creature
from pelage import sculpt,paint
from sculpt import fixed
from stride import Runner


class Drake(Runner):
    fall_depth=.35

    def anatomy(self):
        old=Creature(self.key)
        old.anatomy()
        sculpt(old)
        self.animal=replace(self.animal,budget=2864)
        self.h=.51
        self.groups={"upper":[],"head":[],"lower":[],"hands":[],"feet":[]}
        for name,parent,position in old.rig[1:4]:
            self.joint(name,old.rig[parent][0],position)
        self.joint("jaw","skull",(0,.635,.91))
        for side in (-1,1):
            self.joint(f"ear_{side}","skull",(side*.17,.741,.803))
        for p in old.patches:
            name=old.rig[p.skin(None)[0][0]][0]
            if name.startswith(("leg_","tail")) or p.material=="crest":
                continue
            # The far silhouette benefits more from both full jaws than six small teeth.
            if p.material=="fang":
                p.limit=2
            if p.material=="jaw":
                name="jaw"
            if p.material=="fin":
                name="ear_1" if p.xyz[...,0].mean()>0 else "ear_-1"
            p.skin=fixed(self.index[name])
            self.patches.append(p)
            self.groups["upper" if name in ("trunk","neck") else "head"].append(p)
        self.plates=[]
        for i,p in enumerate(p for p in old.patches if p.material=="crest"):
            bone=f"spine_{i}"
            self.plates.append(bone)
            self.joint(bone,"trunk",p.xyz[0].mean(0))
            p.skin=fixed(self.index[bone])
            self.patches.append(p)
            self.groups["upper"].append(p)
        # Start the articulated tail well inside the body. The far section
        # carries two sculling fins, with each outer edge driven separately.
        positions=[(0,.553,-.381),(0,.554,-.553),(.006,.581,-.72),
                   (.032,.603,-.91),(.061,.579,-1.078),(.109,.542,-1.26),(.161,.471,-1.449)]
        for i in range(3):
            self.joint(f"brush_{i}","trunk" if not i else f"brush_{i-1}",positions[i*2])
        self.tube("brush_0","tail",positions,[(w,w*.84) for w in (.216,.198,.148,.119,.089,.067,.024)],2)
        tail=self.patches[-1]
        tail.rest=tail.xyz.copy()
        tail.rest[...,1]=np.arange(7)[:,None]
        def sweep(v):
            base=self.index["brush_0"]+int(v>3)
            return (base,base+1),(0,0,.5,1,.5,1,1)[round(v)]
        tail.skin=sweep
        self.groups["lower"].append(tail)
        for side in (-1,1):
            fin=f"fluke_{side}"
            self.joint(fin,"brush_2",positions[-3])
            self.tube(fin,"fin",[positions[-3],(.128+side*.093,.521,-1.275),
                                 (.17+side*.207,.511,-1.442),(.17+side*.235,.49,-1.56)],
                      [(.058,.043),(.108,.032),(.06,.026),(.009,.008)],1.29,12,2)
            self.groups["lower"].append(self.patches[-1])
        self.legs_and_paws(.391,.384,self.h,.087,.053)
        for limb,(_,rear,_,_,_,paw) in self.chains.items():
            x,y,z=paw
            for i in (-1,0,1):
                self.point(limb+"_pad","claw",(x+i*.048,y+.013,z+.083),
                           (x+i*.071,y-.032,z+.214-.026*abs(i)),.028)
                self.groups["feet" if rear else "hands"].append(self.patches[-1])

    def motion(self,action,t,name):
        wave=sin(2*pi*t)
        pulse=sin(pi*t)**2
        fall=t*t*(3-2*t) if name=="die" else 0
        # Use the planted leg solver from the other quadrupeds. The long
        # neck turns up to breathe and the tail follows a slower lateral arc.
        special=name=="ripple_breath"
        joints,height=super().motion(action,t,"idle" if special or name=="sniff" else name)
        if special:
            joints[self.index["neck"]]=(-.279*pulse,.28*wave)
            joints[self.index["skull"]]=(.194*pulse,-.41*wave)
            joints[self.index["jaw"]]=(.62*pulse,0)
        if name=="sniff":
            joints[self.index["neck"]]=(.44*pulse,.27*wave)
            joints[self.index["skull"]]=(.24*pulse,-.12*wave)
        for i,bone in enumerate(self.plates):
            joints[self.index[bone]]=(.19*sin(4*pi*t+i*.71)-.58*fall+(.46*pulse if special else 0),0)
        for i in range(3):
            swing=sin(2*pi*t-.76*i)
            joints[self.index[f"brush_{i}"]]=(.086*wave,.36*swing*(1-.8*fall))
        for side in (-1,1):
            joints[self.index[f"fluke_{side}"]]=(.19*wave,side*(.14+.19*wave))
        return joints,height


if __name__=="__main__":
    animal=Drake(sys.argv[1])
    animal.anatomy()
    # Keep a broad ring in each pad where the three claws overlap.
    # Each pad needs 22 more triangles in the first reduction. Keep
    # the jaw meridians in the middle mesh to support all six teeth.
    export(animal,animal.groups,paint,[("idle2",68),("stun",38),("alert",31),
                                      ("call",54),("sniff",55),("shake",39)],
           {0:{"foreleg":(5,6),"haunch":(5,7),"tail":(6,9),"paw":(3,6)},
            1:{"foreleg":(5,5),"haunch":(5,5),"tail":(5,6),"paw":(3,5)},
            2:{"foreleg":(4,4),"haunch":(4,4),"tail":(4,4),"paw":(3,5),"upper-jaw":(4,8),"jaw":(3,6),
               "hide":(6,10),"skull":(7,10),"ruff":(3,5),"fin":(2,4),"brow":(3,4)},
            3:{"hide":(5,8),"skull":(5,8),"ruff":(3,5),"tail":(4,5),
               "jaw":(3,4),"upper-jaw":(3,5),"fin":(2,3),
               "brow":(3,4),"paw":(2,4)}},compact=True,
           level_budgets={1:int(animal.animal.budget*.60)+4*22})
