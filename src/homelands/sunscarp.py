"""Raked orange beds, dark chimney joints and crumbling fans above Embercut."""
from math import sin, cos, radians, pi
import numpy as np
from PIL import Image

from land import ground, terrain_sampler, P
from country import trail_distance
from banks import small_shape
from escarpment import Bedding
from shapes import export
from verges import place

SEED=5298
ATLAS="obj/decor/sunscarp/iron.ktx2"
RUST, OCHRE, SHADE, SALT=range(4)


def paint():
    rng=np.random.default_rng(SEED)
    atlas=Image.new("RGB",(1024,1024))
    v,u=np.mgrid[0:1:512j,0:1:512j]
    def noise(w,h):
        im=Image.fromarray(rng.integers(256,size=(h,w),dtype=np.uint8))
        return np.asarray(im.resize((512,512),Image.Resampling.BICUBIC))/127.5-1

    for i,base in enumerate(((169,97,64),(193,124,79),(111,67,54),(208,154,104))):
        grit=17*noise(356,492)+10*noise(146,163)+11*noise(36,47)+12*noise(6,7)
        y=v+.13*u+.024*np.sin(6*u-3*v)+.009*noise(16,9)+.005*noise(76,87)
        for k in range(38):
            s=y-rng.uniform(-.07,1.17)
            d=s*rng.uniform(61,169)
            grit+=(24*np.exp(-(d+1)**2)-43*np.exp(-d*d))*np.clip(.43+.71*np.sin(u*8+k),0,1)
        for k in range(9):
            x=u+.04*np.sin(7*v+k)-rng.random()+.009*noise(18,28)
            grit-=69*np.exp(-(x*182)**2)*np.clip(1.4-3*abs(v-rng.random()),0,1)
        oxide=np.clip(.43*noise(27,4)+.74*noise(61,5)+.24*noise(171,125)-.17,0,1)
        salt=np.clip(noise(9,34)+.59*noise(59,76)-.87,0,1)
        # Bleached washes cut through the bedding. A few pale seams
        # survive in the leached stone, with iron at their lower edges.
        flow=noise(33,4)*.43+noise(10,2)*.56+.18*noise(71,13)
        fade=np.clip(flow+.41,0,1)[...,None]
        bed=base*(1-fade)+[181,112,77]*fade
        grit+=19*flow+9*noise(6,17)
        rgb=bed+grit[...,None]+oxide[...,None]*[-34,-43,-42]+salt[...,None]*[31,43,48]
        atlas.paste(Image.fromarray(np.uint8(rgb.clip(0,255))),(512*(i%2),512*(i//2)))
    atlas.save(P/"obj/decor/sunscarp/iron.png")


def elevation(x,z):
    return ground("embercut",x,z)


def faces():
    for side,key in enumerate(("dawn","mantle","kiln","glow")):
        for j in range(28):
            s=36+40*j
            x,z=((s,12),(1140,s),(1152-s,1140),(12,1152-s))[side]
            yield f"{key}-{j:02}",x,z,-90*side


def wall(m,rng,x,z,yaw):
    a=radians(yaw)
    t=np.arange(-25,26)
    origin=elevation(x,z)
    def profile(depth):
        return elevation(x+t*cos(a)+(depth-12)*sin(a),z-t*sin(a)+(depth-12)*cos(a))-origin
    base=profile(18)
    top=np.maximum(base+3,profile(7)+1.87+1.41*np.sin(t*.34+z))
    def y(s,f):
        return np.interp(s,t,base+(top-base)*f)

    def face(f):
        return 4.57-2.28*f-3.46*f*f
    # An uninterrupted face inside the joints. Its bottom course disappears
    # below the footing, its upper edge just behind the sloping caps.
    for i in range(-22,22,4):
        for k in range(-1,5):
            m.facet([(s,y(s,f),face(max(0,f))-1.02) for s,f in
                    ((i,k/5),(i+4,k/5),(i+4,(k+1)/5),(i,(k+1)/5))],SHADE,rng.random(2))

    joints=np.linspace(-22,22,int(rng.integers(8,12)))
    joints[1:-1]+=rng.uniform(-1.31,1.31,len(joints)-2)
    for left,right in zip(joints,joints[1:]):
        phase=rng.uniform(-pi,pi)
        lean=rng.uniform(-1.51,1.51)
        high=rng.uniform(.91,1.14)
        fraction=rng.uniform(.49,.68)
        # Pinch out the thin white layer on some ribs and expose it in
        # others. Keep the lips of adjacent courses beneath the next face.
        width=.028+.042*(.5+.5*sin(phase*3.1))
        levels=(0,.106+.029*sin(phase),.238+.051*cos(phase),.369+.046*sin(2*phase),
                fraction,fraction+width,.848+.043*cos(phase),1)
        for j,(low,up) in enumerate(zip(levels,levels[1:])):
            pale=SALT if cos(phase*3.7)>.21 else OCHRE
            middle=OCHRE if sin(phase)>.25 else RUST
            colour=(RUST,middle,RUST,middle,pale,OCHRE,RUST)[j]
            uv=rng.random(2)
            push=rng.uniform(-.28,.68)
            def edge(f,cut):
                points=[]
                for w,d in ((0,-2.03),(.13,-.35),(.29,.14),(.65,.33),(.86,.07),(1,-1.71)):
                    s=left-.34+w*(right-left+.68)+lean*f
                    offset=.47*np.cos(phase+s*.68)+.61*(w-.5)+.31*sin(s*.26)
                    points.append((s,y(s,f*high)+offset,face(max(f,0))+d+push-cut))
                return points
            ledge=[edge(low-(.19 if j==0 else .039),.58),edge(up-.021,0),
                   edge(up,.27),edge(up+.013,3.31 if j==6 else 1.12)]
            for k,(bottom,upper) in enumerate(zip(ledge,ledge[1:])):
                for i in range(5):
                    lip=SALT if sin(phase+j*7.3)>.55 else OCHRE
                    coat=RUST if k==0 and i in (0,4) and colour==SALT else colour
                    m.facet((bottom[i],bottom[i+1],upper[i+1],upper[i]),(coat,lip,SHADE)[k],uv)
    yield
    last=None
    for s in np.linspace(-22,22,43):
        height=rng.uniform(.56,2.12)
        width=rng.uniform(5.61,5.94)
        edge=[(s,y(s,0)-2,width),(s,y(s,0)+height*.57,width),
              (s,y(s,0)+height,4.57),(s,y(s,0)+height+.28,2.92)]
        if last:
            for i in range(3):
                m.facet((last[i],edge[i],edge[i+1],last[i+1]),(RUST,OCHRE,SALT)[i],rng.random(2))
        last=edge
    yield


# Radii and offsets at each visible break, from the wash to the cap.
STACKS={
    "rampart":(6.91,3.67,6.36,[(.23,.92,-.06),(.43,.76,-.08),(.83,.66,-.17),(1,.49,-.28)]),
    "kiln-stack":(3.81,3.11,10.31,[(.24,.84,.04),(.72,.52,.07),(.81,.73,.14),(1,.58,.11)]),
    "bent-spur":(5.26,3.75,7.72,[(.31,.89,.06),(.54,.81,.14),(.67,.71,.23),(1,.32,.31)]),
    "reed-pipe":(3.58,2.65,6.84,[(.23,.85,-.09),(.47,.91,-.14),(.82,.58,-.17),(1,.34,-.19)]),
    "salt-ridge":(6.19,3.41,4.27,[(.21,.91,.02),(.76,.84,.14),(1,.59,.11)]),
    "twin-caps":(5.31,3.19,8.74,[(.37,.84,0),(.72,.54,-.26),(.86,.61,-.28),(1,.42,-.32)]),
    "wind-arch":(4.62,3.19,6.73,[(.27,.72,.14),(.69,.51,.29),(.84,.69,.27),(1,.51,.25)]),
}


def stack(m,rng,design):
    w,d,h,courses=design
    tilt=rng.uniform(-.24,.27)
    angles=np.arange(8)*pi/4+rng.uniform(-.14,.14,8)
    cuts=rng.uniform(.77,1.08,8)
    def ring(y,r,o):
        return [(w*(o+r*f*sin(a)),y+tilt*w*r*sin(a)+.23*cos(3*a),d*r*f*cos(a)) for a,f in zip(angles,cuts)]
    lower=ring(-3.6,.97,0)
    for i,(f,r,o) in enumerate(courses):
        lip=ring(h*f-.22,r+.061,o)
        top=ring(h*f,r,o)
        for j in range(8):
            uv=rng.random(2)
            m.facet((lower[j-1],lower[j],lip[j],lip[j-1]),(RUST,OCHRE,RUST,OCHRE)[i],uv)
            m.facet((lip[j-1],lip[j],top[j],top[j-1]),SALT,uv)
            m.facet((top[j-1],top[j],(w*o,h*f+.17,0)),OCHRE,uv)
        lower=ring(h*f-.28,r-.11,o)
    yield
    for i,t in enumerate(angles):
        x,z=.78*w*sin(t),.75*d*cos(t)
        rise=rng.uniform(.19,.59)*h
        r=rng.uniform(.73,1.38)
        if i==2 and courses[-1][2]<-.3:
            rise=.83*h
        m.loft([(-3,x,z,r,r),(.37*rise,x,z,r*.91,r*.86),
                (rise-.17,x*.88,z*.83,r*.64,r*.67),(rise,x*.88,z*.83,r*.55,r*.48)],6,i%3)
    yield


def dress(rows,walk):
    from zones.groves import restrictions, reserve
    blocked=~walk.copy()
    for l,t,r,b in restrictions("embercut"):
        blocked[t:b+1,l:r+1]=True
    sample=terrain_sampler("embercut")
    locations=[
        (30,36),(42,34),(51,33),(93,36),(102,41),(124,48),(134,42),(148,47),
        (161,63),(169,84),(171,116),(164,153),(136,152),(110,148),(89,141),(56,139),
        (529,450),(541,451),(520,443),(523,433),(550,458),(574,409),(580,420),
        (871,841),(862,837),(845,835),(858,845),(838,826),(893,852),(904,854),(917,859),
    ]
    rng=np.random.default_rng(SEED)
    for i,(a,b) in enumerate(locations):
        name=tuple(STACKS)[i%len(STACKS)]
        for attempt in range(29):
            x,z=np.rint(rng.normal((a,b),1+.23*attempt)).astype(int)
            if min(x,z)<31 or trail_distance("embercut",x,z)<16:
                continue
            yaw=int(rng.integers(180))
            scale=round(float(rng.uniform(.71,1.21) if x<200 else rng.uniform(1.08,1.69)),3)
            if reserve(walk,blocked,f"obj/blocking/sunscarp/{name}.glb",x,z,yaw,scale):
                place(rows,sample,"blocking/sunscarp",name,int(x),int(z),yaw,scale)
                break
    for name,x,z,yaw in faces():
        place(rows,elevation,"decor/sunscarp",name,x,z,yaw)


if __name__=="__main__":
    paint()
    rng=np.random.default_rng(SEED)
    for name,x,z,yaw in faces():
        mesh=Bedding()
        small_shape(name,mesh,wall(mesh,rng,x,z,yaw),ATLAS,"sunscarp")
        assert max(p[2] for p in mesh.positions)<6
    for name,design in STACKS.items():
        w,d,h,courses=design
        def hull(m):
            rings=[(-3.42,0,0,w*.87,d*.87)]
            rings.extend((h*f,w*o,0,w*r*.88,d*r*.88) for f,r,o in courses)
            m.loft(rings,8,RUST)
        export("sunscarp",name,lambda m:stack(m,rng,design),hull,ATLAS,Bedding(),always_lods=True)
