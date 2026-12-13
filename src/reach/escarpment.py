"""Bedded stone and hanging turf fitted to the four outer slopes of Bellwater."""
from math import cos, pi, sin
import numpy as np
from PIL import Image

from landscape import ground
from shapes import PACKAGE, Surface, export
from banks import small_shape
from verges import place

ATLAS = "obj/decor/escarpment/strata.ktx2"
SEED = 3741
SHALE, OCHRE, SHADE, TURF = range(4)


def pigments():
    """Iron seams, stepped joints and pale chipped edges over fractured slate."""
    rng = np.random.default_rng(SEED)
    canvas = Image.new("RGB",(1024,1024))
    y,x = np.mgrid[0:1:512j,0:1:512j]

    def field(w,h):
        image = Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
        return np.asarray(image.resize((512,512),Image.Resampling.BICUBIC))/127.5-1

    for i,colour in enumerate([(119,117,111),(129,118,100),(96,93,87),(95,115,53)]):
        grit = field(411,389)*9+field(168,152)*10+field(73,65)*8
        grain = field(23,23)*13+field(7,7)*14+field(4,6)*15
        warp = field(12,16)*.009+field(76,63)*.003
        u = x+warp+.04*np.sin(15*y+6*x)+y*(.41 if i==1 else -.22)
        v = y+warp+.028*np.sin(x*9+y*3)+.08*x
        value = grit+grain*.8
        if i!=TURF:
            value += 14*field(6,39)+8*field(9,130)
            for j,level in enumerate(np.cumsum(rng.uniform(.026,.16,16))):
                # Discontinuous bedding planes, lit on one edge.
                dist = (v-level)*rng.uniform(65,230)
                weight = np.clip(.7+.54*np.sin(14*x+j),0,1)
                value += weight*(26*np.exp(-(dist+.94)**2)-65*np.exp(-dist**2))
            for j in range(15):
                crack = u-rng.uniform(-.2,1.2)+v*rng.uniform(-.29,.29)
                length = np.clip(2-9*abs(v-rng.random()),0,1)
                value += length*(29*np.exp(-((crack-.006)*166)**2)-63*np.exp(-(crack*184)**2))
            rgb = colour+value[:,:,None]
            stain = np.clip(.52*field(13,9)+.34*field(87,76)+.24*grain/24-.31,0,1)
            rgb += stain[:,:,None]*[-26,13,-42]
        else:
            rgb = colour+(value+22*field(200,30)+12*field(102,63))[:,:,None]
        canvas.paste(Image.fromarray(np.uint8(np.clip(rgb,0,255))),(512*(i%2),512*(i//2)))
    canvas.save(PACKAGE/"obj/decor/escarpment/strata.png")


class Bedding(Surface):
    @staticmethod
    def map_uv(mat,u,v):
        return ((mat%2+.02+.96*u)/2,(mat//2+.02+.96*v)/2)

    def facet(self,points,mat,offset):
        # Project in metres on the dominant plane. A vertical face gets height
        # as its V axis even where it only occupies centimetres on the map.
        p = np.array(points)
        a,b,c = p[:3]
        along = b-a
        axis = np.argmax(abs(np.cross(along,c-a)))
        u = p[:,2 if axis==0 else 0]
        v = p[:,2] if axis==1 else -p[:,1]
        size = max(7.5,np.ptp(u),np.ptp(v))
        def fit(t,shift):
            return (t-t.min()+shift*(size-np.ptp(t)))/size
        self.simple_face(points,mat,zip(fit(u,offset[0]),fit(v,offset[1])))


def sections():
    # Along X with the visible face towards +Z. All four rotations keep
    # the slab backs outside and the toes behind the arrival wall at 15 m.
    for side,label in enumerate(("south","east","north","west")):
        for i in range(25):
            mid = 32+40*i
            x,z = ((mid,10),(1014,mid),(1024-mid,1014),(10,1024-mid))[side]
            yield f"{label}-{i:02}",x,z,-90*side


# The broken ridge above the ferry, cave shoulder and forest saddle.
# Half-width, half-depth, exposed height, lean, sides and course heights.
TORS = {
    "pulpit": (4.5,3.6,8.8,.74,8,(.33,.69,1)),
    "slate-ladder": (5.4,3.5,5.6,-.91,7,(.25,.42,.77,1)),
    "brow": (4.9,3.2,4.3,-.63,8,(.48,1)),
    "sentry": (3.1,2.5,7.4,.49,6,(.35,.83,1)),
    "long-barrow": (6.6,3.8,3.8,.31,9,(.58,.84,1)),
    "flint-back": (3.8,3.3,6.3,-.45,7,(.39,.57,1)),
    "shoulder": (4.3,2.2,3.5,-.67,6,(.32,.75,1)),
    "bluff": (5.7,3.6,7.1,1.05,9,(.4,.66,.87,1)),
}

RIDGE = [
    ("shoulder",23.92,23.58,136,.59),("brow",26.74,22.41,151,.71),
    ("sentry",44.8,58.7,108,1.18),("bluff",41.2,60.7,171,1.17),
    ("pulpit",19.6,51.2,6,.87),("slate-ladder",35.1,54.3,12,.83),
    ("pulpit",67,105,31,1.68),("slate-ladder",38,18,153,.87),
    ("shoulder",32,17,138,.91),("brow",25,17,59,.62),
    ("bluff",108.7,15.7,42,1.33),("brow",116,18,108,1.25),
    ("long-barrow",111,50,28,1.21),("brow",105,62,35,1.07),
    ("pulpit",113,23,24,1.04),("slate-ladder",114,30,86,1.24),
    ("brow",109,38,45,1.22),("flint-back",117,45,27,1.11),
    ("shoulder",103,42,152,1.1),("long-barrow",100,49,61,1.04),
    ("bluff",112,59,18,1.21),("sentry",106,54,76,1.27),
    ("slate-ladder",75,102,8,1.33),("brow",66,97,47,1.31),
    ("sentry",61,101,71,1.14),("long-barrow",54,98,31,1.16),
    ("shoulder",58,92,22,1.13),("bluff",49,104,129,1.34),
    ("pulpit",88,102,21,1.22),("brow",96,100,150,1.12),
    ("flint-back",106,103,18,1.32),("sentry",112,98,63,1.34),
    ("slate-ladder",116,88,66,1.38),("bluff",111,80,64,1.16),
    ("shoulder",104,76,20,1.27),("long-barrow",99,71,68,1.2),
    ("sentry",93,72,7,.93),("brow",84,70,32,.91),
    ("long-barrow",21,77,81,1.12),("brow",19,69,24,1.04),
    ("pulpit",21,87,56,.9),("slate-ladder",19,56,91,.96),
]


def tor(mesh,rng,design):
    w,d,h,lean,n,levels = design
    angles = np.arange(n)*2*pi/n+rng.uniform(-.14,.14,n)
    radii = rng.uniform(.82,1.08,n)
    def loop(y,scale,shift):
        r = y/h
        return [(lean*r+w*scale*radius*sin(t+shift),y+.36*cos(t)+.28*sin(t*3+shift),
                 d*scale*radius*cos(t+shift)) for t,radius in zip(angles,radii)]

    floor = -5.1
    for i,f in enumerate(levels):
        y = f*h
        shift = rng.uniform(-.08,.08)
        size = 1.02-.29*f
        base = loop(floor,size-.04,shift)
        lip = loop(y-.22,size+.07,shift)
        cap = loop(y,size-.069,shift)
        for j in range(n):
            mat = (SHADE,OCHRE,SHALE,SHALE)[i]
            uv = rng.random(2)
            mesh.facet([base[j-1],base[j],lip[j],lip[j-1]],mat,uv)
            mesh.facet([lip[j-1],lip[j],cap[j],cap[j-1]],SHALE if f<1 else TURF,uv)
            mesh.facet([cap[j-1],cap[j],(lean*f,y+.15,0)],TURF if f==1 else SHALE,uv)
            mesh.facet([base[j],base[j-1],(0,floor,0)],SHADE,uv)
        floor = y-.25
    yield

    for k,t in enumerate(angles):
        x,z = .94*w*sin(t),.94*d*cos(t)
        width = rng.uniform(.56,1.64)
        peak = width*rng.uniform(.68,1.77)
        start = len(mesh.positions)
        mesh.loft([(-1.87,x,z,width,width*.92),(.45*peak,x,z,width,.84*width),
                   (peak,x+.21,z,.57*width,.46*width)],6,k%3)
        for j in range(start,len(mesh.positions)):
            a,b,c = mesh.positions[j]
            mesh.positions[j] = (a,b+.18*(a-x)-.23*(c-z),c)
    yield


def rockwork(rng):
    for name,design in TORS.items():
        w,d,h,lean,n,_ = design
        def collision(mesh):
            mesh.loft([(-3.3,0,0,w*.88,d*.88),(.33*h,0,0,w*.83,d*.81),
                       (h,lean,0,w*.59,d*.58)],n,SHALE)
        export("tor",name,lambda mesh: tor(mesh,rng,design),collision,ATLAS,Bedding())


def dress(rows):
    for name,x,z,angle,size in RIDGE:
        place(rows,ground,"blocking/tor",name,x,z,angle,size)
    for name,x,z,angle in sections():
        place(rows,ground,"decor/escarpment",name,x,z,angle)


def section(mesh,rng,x,z,angle):
    centre = float(ground(x,z))
    turn = angle*pi/180
    stations = np.arange(-24,25)
    def profile(depth):
        a = x+stations*cos(turn)+(depth-10)*sin(turn)
        b = z-stations*sin(turn)+(depth-10)*cos(turn)
        return ground(a,b)-centre
    low,high = profile(15),profile(6)
    high += .95+1.36*np.sin(.18*stations+rng.uniform(0,6))+.6*np.cos(.43*stations)
    high = np.maximum(high,profile(6)+.22)

    def bounds(t):
        return np.interp(t,stations,low),np.interp(t,stations,high)

    def edge(t,f):
        a,b = bounds(t)
        return a+(b-a)*f

    # A dark recessed backing between buttresses. The rising beds step back
    # towards the crest. No collision is needed outside the closed walk band.
    def depth(f):
        return 3.58-2.1*f-2.46*f*f

    for j in range(11):
        t = -22+4*j
        for f,g in ((-.14,.24),(.24,.6),(.6,.9),(.9,1)):
            mesh.facet([(u,edge(u,r),min(4.95,depth(r)-.65))
                        for u,r in ((t,f),(t+4,f),(t+4,g),(t,g))],SHADE,(.42,.33))
    count = int(rng.integers(6,10))
    cuts = np.linspace(-21,21,count+1)
    cuts[1:-1] += rng.uniform(-1.08,1.08,count-1)
    seams = [0,.18,.39,.68,.86,1]
    for i,(left,right) in enumerate(zip(cuts,cuts[1:])):
        w = right-left
        jog = rng.uniform(-.92,.92)
        phase = rng.uniform(0,6)
        steps = np.array(seams)
        steps[1:-1] += rng.uniform(-.057,.057,len(steps)-2)
        for j,(f,g) in enumerate(zip(steps,steps[1:])):
            slope = rng.uniform(-.29,.29)
            push = rng.uniform(.22,1.43)
            colour = (SHADE,SHALE,OCHRE,SHALE,SHALE)[j]
            offset = rng.random(2)
            lip = j==len(steps)-2 or rng.random()<.34

            def loop(r,inset):
                start = left+jog*r-.31+inset
                end = right+jog*r+.31-inset
                chain = ((start,-1.84),(start+.14*w,-.3),
                         (start+.42*w,.19),(end-.13*w,-.21),(end,-2.2))
                points = []
                for t,dz in chain:
                    a = t+.18*sin(phase+t+3*r)
                    y = edge(a,r)+.24*sin(.53*a+phase)+slope*(a-left)/w
                    d = min(4.94,depth(r)+push+dz-inset)
                    points.append((a,y,d))
                return points

            base = loop(f-(.24 if j==0 else .035),.17)
            brow = loop(g-.024,0)
            cap = loop(g,.21)
            for k in range(4):
                mesh.facet([base[k],base[k+1],brow[k+1],brow[k]],colour,offset)
                mesh.facet([brow[k],brow[k+1],cap[k+1],cap[k]],TURF if lip else SHALE,offset)
            for k in range(1,4):
                mesh.facet([cap[0],cap[k],cap[k+1]],TURF if lip else OCHRE,offset)
                mesh.facet([base[0],base[k+1],base[k]],SHADE,offset)
    yield

    # Fan of shattered rock along the toe, mixed with larger half-buried blocks.
    for k in range(26):
        a = rng.uniform(-20,20)
        width = rng.uniform(.57,1.72)
        y = edge(a,0)
        rise = width*rng.uniform(.75,1.84)
        stone = int(rng.choice([SHALE,SHADE,OCHRE]))
        offset = rng.random(2)
        def ring(r,h):
            return [(a+width*r*cos(t),y+h+.16*sin(t*2+k),4.12+.82*r*sin(t))
                    for t in np.arange(6)*pi/3]
        bottom,mid,top = ring(.91,-2.7),ring(1.04,.35*rise),ring(.61,rise)
        for i in range(6):
            for u,v in ((bottom,mid),(mid,top)):
                mesh.facet([u[i],u[i-1],v[i-1],v[i]],stone,offset)
        for i in range(1,5):
            mesh.facet([top[0],top[i+1],top[i]],TURF if k%4==0 else SHALE,offset)
    yield


def build():
    pigments()
    rng = np.random.default_rng(SEED)
    for name,x,z,angle in sections():
        mesh = Bedding()
        small_shape(name,mesh,section(mesh,rng,x,z,angle),ATLAS,"escarpment")
        assert all(p[2]<5 for p in mesh.positions)
    rockwork(rng)


if __name__=="__main__":
    build()
