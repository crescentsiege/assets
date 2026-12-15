"""Find clear spaces for scenery along the field roads and reserve prop hulls."""
from functools import cache
from math import ceil, cos, radians, sin
import tomllib
import numpy as np

from .hunting import FIELDS, ROOT, P, track_distance


def restrictions(zone):
    for r in tomllib.loads((ROOT/f"src/zones/{zone}.cszsrv").read_text())["spawn"]:
        if "confine" in r:
            yield r["confine"]
        if "position" in r:
            x,_,z = r["position"]
            yield int(x)-2,int(z)-2,int(x)+2,int(z)+2


def islands(zone,objects,motifs,seed,count,extra=(),*,field=None):
    """Each new cluster goes into one of the widest remaining gaps."""
    if field is None:
        field = FIELDS[zone]
    avoid = [*restrictions(zone),*extra]
    rng = np.random.default_rng(seed)
    edge = field["inset"]+15
    samples = rng.uniform(edge,field["side"]-edge,(23000,2))
    x,z = samples.T
    clear = (np.maximum(x,z)>field["town"]+23)&(track_distance(field,x,z)>21)
    for l,t,r,b in avoid:
        clear &= (x<l-17)|(x>r+17)|(z<t-17)|(z>b+17)
    samples = samples[clear]
    nearest = np.full(len(samples),np.inf)

    def occupy(a,b):
        square = (samples[:,0]-a)**2+(samples[:,1]-b)**2
        np.minimum(nearest,square,out=nearest)

    for obj in objects:
        x,_,z = obj["position"]
        occupy(x,z)
    for i in range(count):
        x,z = samples[rng.choice(np.argpartition(nearest,-13)[-13:])]
        turn = .61*sin(x/29+z/55)+rng.uniform(-.53,.75)
        c,s = cos(turn),sin(turn)
        for j,family in enumerate(motifs[i%len(motifs)]):
            along = (0,6,-5,10,-8,12)[j]+rng.uniform(-.51,.51)
            offset = rng.uniform(-3.3,3.3)
            a = round(float(x+along*c-offset*s),3)
            b = round(float(z+along*s+offset*c),3)
            if track_distance(field,a,b)<7 or any(l-4<a<r+4 and t-4<b<d+4 for l,t,r,d in avoid):
                continue
            name = str(rng.choice(tuple(family)))
            yaw = int(rng.integers(360))
            scale = round(float(rng.uniform(.82,1.48)),3)
            yield name,a,b,yaw,scale
            occupy(a,b)


@cache
def footprint(path):
    from check_reach import collision_mesh
    vertices = collision_mesh(P/path).reshape(-1,3)[:,[0,2]]
    return vertices.min(0),vertices.max(0)


def reserve(walk,blocked,path,x,z,yaw,scale,*,margin=.34):
    """Mark a rotated prop in the walk grid only if the whole site is clear."""
    low,high = footprint(path)
    low,high = low*scale-margin,high*scale+margin
    r = ceil(np.linalg.norm(np.maximum(-low,high))+1)
    rows,cols = np.mgrid[int(z)-r:int(z)+r+1,int(x)-r:int(x)+r+1]
    c,s = cos(radians(yaw)),sin(radians(yaw))
    u = (cols+.5-x)*c-(rows+.5-z)*s
    v = (cols+.5-x)*s+(rows+.5-z)*c
    inside = (u>=low[0])&(u<=high[0])&(v>=low[1])&(v<=high[1])
    region = rows[inside],cols[inside]
    if blocked[region].any():
        return False
    blocked[region] = True
    walk[region] = False
    return True
