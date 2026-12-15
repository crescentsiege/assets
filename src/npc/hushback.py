"""Split Crown's guardian, using the Hollow Warden joints and gait."""
from dataclasses import replace
from math import pi, sin, cos

import numpy as np

from articulation import export
from fauna import PACKAGE
from warden import Warden, mix, paint


def bronze(animal, patch, s, t, rest, xyz, normal):
    if patch.material != 'crown':
        return paint(animal,patch,s,t,rest,xyz,normal)
    x,y,z = np.moveaxis(xyz,-1,0)
    glint = .49+.28*normal[...,1]+.13*np.cos(17*x+7*z)
    metal = mix((118,52,14),(255,220,121),glint)
    pits = np.cos(57*z+12*x)+np.sin(67*x-45*y)+np.sin(112*z+99*y)
    return mix(metal,(40,117,106),.65*np.clip(pits-1.46,0,1))


def build():
    boss = Warden('hollow-warden')
    boss.anatomy()
    boss.key = 'hushback'
    boss.animal = replace(boss.animal,budget=2988,hide=(52,78,82),trim=(224,143,51))
    (PACKAGE/'npc'/boss.key).mkdir(parents=True,exist_ok=True)
    # The circlet is missing a segment over the right brow. Two short,
    # blunt prongs mark the fracture beside the taller swept points.
    def mount(points,radii,facets,limit=3):
        boss.tube('skull','crown',points,radii,1.7,facets,limit)
        boss.groups['head'].append(boss.patches[-1])

    angles = np.linspace(.88,2*pi+.29,17)
    mount([(.364*sin(a),2.36,.038+.32*cos(a)) for a in angles],
          [(.061,.088)]*len(angles),8)
    for angle,height in [(.95,.17),(1.52,.44),(2.49,.3),(3.22,.33),
                         (4.32,.48),(5.26,.36),(6.22,.23)]:
        mount([((.36+u*.11)*sin(angle),2.36+height*u,.038+(.32+u*.1)*cos(angle))
               for u in (0,.42,1)],[(.097,.079),(.077,.058),(.026,.018)],7,3 if height>.4 else 2)
    extras = [('idle2',76),('stun',46),('signal',58),('wake',64),('listen',45),('kneel',56)]
    export(boss,boss.groups,bronze,extras,
           {2:{'slab':(1,6),'stone':(1,6),'socket':(1,5),'ember':(1,4)},
            3:{'slab':(1,4),'stone':(1,4),'socket':(1,3),'ember':(1,3)}},
           patch_minimums={i:{id(boss.groups['head'][-8]):(n,4)} for i,n in enumerate((16,12,9,7))})


if __name__=='__main__':
    build()
