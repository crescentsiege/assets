"""Bellwater Reach world-space relief and route, in metres."""
from math import cos, exp, hypot, sin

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
    def hill(cx,cz,rx,rz,h):
        return h*exp(-((x-cx)/rx)**2-((z-cz)/rz)**2)
    return (3.7+.017*z+.012*x+.56*sin(x/12)*cos(z/11)
            +hill(96,111,31,19,16)+hill(18,103,24,34,7)
            +hill(119,86,19,19,11)+hill(80,80,11,13,3)
            -hill(88,23,28,22,4.9)+.22*cos((x+z)/6))

def ground(x,z):
    # Sample the same alternating triangle diagonal as TER-003.
    from math import floor
    i,j = floor(x/2),floor(z/2)
    u,v = x/2-i,z/2-j
    def h(dx,dz): return elevation(2*(i+dx),2*(j+dz))
    a,b,c,d = h(0,0),h(1,0),h(0,1),h(1,1)
    if (i+j)%2==0:
        return a+u*(b-a)+v*(d-b) if u>=v else a+v*(c-a)+u*(d-c)
    return a+u*(b-a)+v*(c-a) if u+v<=1 else d+(1-u)*(c-d)+(1-v)*(b-d)
