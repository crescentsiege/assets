"""Fractured ore from the cutting, from the old spoil heaps to the road grit."""
from math import cos, pi, sin
import tomllib

import numpy as np

from oxides import ATLAS, RUST, SAND, ORE
from banks import small_shape
from escarpment import Bedding
from shapes import STONE, export
from talus import CHIPS, OUTCROPS

SEED = 2689


def shatter(m, group, seed):
    rng = np.random.default_rng(seed)

    def seam(x, z, w, d, h, lean, n, stone):
        # Split each block on a different incline. A thin broken ore band
        # crosses the facets just under the weathered cap.
        phase, dip = rng.uniform(0, 2*pi, 2)
        angles = [phase-2*pi*(i+rng.uniform(-.16,.16))/n for i in range(n)]
        cut = [(cos(t), sin(t), cos(t-dip)) for t in angles]
        rings = []
        for radius, level, tilt in ((.86,-.57,0), (1,.24,.1), (.86,.58,.21),
                                    (.94,.67,.21), (.55,1,.23)):
            row = []
            for u,v,slope in cut:
                r = radius*rng.uniform(.88,1.08)
                row.append((x+u*w*r+max(level,0)*lean, h*(level+tilt*slope), z+v*d*r))
            rings.append(row)
        shift = rng.random(2)
        for a,b,slot in zip(rings,rings[1:],(ORE,stone,ORE,stone)):
            for i in range(n):
                m.facet((a[i-1],a[i],b[i]),slot,shift)
                m.facet((a[i-1],b[i],b[i-1]),slot,shift)
        for i in range(n):
            m.facet((rings[-1][i-1],rings[-1][i],(x+lean,h*1.11,z)),stone,shift)
            m.facet((rings[0][i],rings[0][i-1],(x,-.57*h,z)),ORE,shift)

    for i,profile in enumerate(group):
        seam(*profile,5+i,(RUST,SAND,RUST,ORE)[(seed+i)%4])
    yield
    # Fallen plates surround the larger blocks, with a few fresh pale breaks.
    for x,z,w,d,h,lean in group:
        for sign in (-1,1):
            seam(x+rng.uniform(-.46,.46)*w,z+sign*.74*d,.41*w,.34*d,
                 min(.44*h,.57*d),-.24*lean,5,SAND if rng.random()<.23 else RUST)
    yield


def build():
    for i,(name,group) in enumerate(OUTCROPS.items()):
        export("spoil",name,lambda m: shatter(m,group,SEED+i),
               lambda m: m.box(-.31,-.18,.08,3.55,1.31,1.57,STONE),ATLAS,Bedding())
    for i,(name,group) in enumerate(CHIPS.items()):
        mesh = Bedding()
        small_shape(name,mesh,shatter(mesh,group,SEED+100+i),ATLAS,"spoil")


def dress(rows):
    swaps = {f"obj/{kind}/{old}/{name}.glb": f"obj/{kind}/spoil/{name}.glb"
             for kind,old,profiles in (("blocking","talus",OUTCROPS),("decor","downland",CHIPS))
             for name in profiles}
    for i,row in enumerate(rows):
        if row.startswith("shape"):
            shape = tomllib.loads(row)["shape"]
            if shape in swaps:
                rows[i] = row.replace(shape,swaps[shape])


if __name__ == "__main__":
    build()
