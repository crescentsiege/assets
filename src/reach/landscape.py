"""Bellwater Reach world-space relief and route, in metres."""
from math import cos, exp, hypot, sin

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zones import hunting
import numpy as np

ROAD = ((1,12),(17,21),(30,37),(42,41),(58,43),(69,53),(72,68),(76,77),(80,79),(84,80),(88,86),(95,89),(103,89),(105,92))
TRAIL = ((30,37),(31,40),(27,46),(25,48),(32,62),(39,72),(53,79),(70,83),(78,83))

def distance(x,z,line):
    nearest = float("inf")
    for (a,b),(c,d) in zip(line,line[1:]):
        dx,dz = c-a,d-b
        t = max(0,min(1,((x-a)*dx+(z-b)*dz)/(dx*dx+dz*dz)))
        nearest = min(nearest,hypot(x-a-t*dx,z-b-t*dz))
    return nearest

def elevation(x,z):
    exp, sin, cos = np.exp, np.sin, np.cos
    def hill(cx,cz,rx,rz,h):
        return h*exp(-((x-cx)/rx)**2-((z-cz)/rz)**2)
    return (3.7+.017*z+.012*x+.56*sin(x/12)*cos(z/11)
            +hill(96,111,31,19,16)+hill(18,103,24,34,7)
            +hill(119,86,19,19,11)+hill(80,80,11,13,3)
            -hill(88,23,28,22,4.9)+.22*cos((x+z)/6))


def town_ground(x, z):
    i, j = np.floor(x/2), np.floor(z/2)
    u, v = x/2-i, z/2-j
    def sample(dx, dz):
        a, b = 2*(i+dx), 2*(j+dz)
        # The old banks at the west and south roads remain visible.
        from zones.boundaries import outer_bank
        return outer_bank(a, b, elevation(a,b), 128, 15, 29, (1,15))
    a, b, c, d = sample(0,0), sample(1,0), sample(0,1), sample(1,1)
    k = np.where((i+j)%2 == 0, np.minimum(u,v), np.maximum(u+v-1,0))
    return (1-u-v+k)*a + (u-k)*b + (v-k)*c + k*d


def ground(x, z):
    height = hunting.height("reach", x, z, town_ground)
    # The terrain renderer coarsens the hillside into long triangles. Recess
    # the hidden bank behind the rock faces, retaining the original crest
    # and every walkable sample up to the wall at 15 metres.
    depth = np.minimum(np.minimum(x,1024-x),np.minimum(z,1024-z))
    if np.ndim(depth)==0 and (depth>=15 or depth<=6):
        return height
    foot_x = np.clip(x,15,1009)
    foot_z = np.clip(z,15,1009)
    foot = hunting.height("reach",foot_x,foot_z,town_ground)
    recess = np.clip((depth-6)/2,0,1)*np.clip(15-depth,0,1)
    return height-recess*np.maximum(height-foot,0)*.91
