"""Lake limestone, with dark water stains and resistant flint seams."""
from math import sin, cos, pi, radians
import numpy as np
from PIL import Image

from land import uncut, P, terrain_sampler
from banks import small_shape
from escarpment import Bedding
from shapes import export
from verges import place

SEED=8397
ATLAS="obj/decor/limescar/seams.ktx2"
CHALK, GREY, FLINT, TURF=range(4)


def paint():
    rng=np.random.default_rng(SEED)
    atlas=Image.new("RGB",(1024,1024))
    v,u=np.mgrid[0:1:512j,0:1:512j]

    def cloud(w,h):
        source=Image.fromarray(rng.integers(256,size=(h,w),dtype=np.uint8))
        return np.asarray(source.resize((512,512),Image.Resampling.BICUBIC))/127.5-1

    for i,tone in enumerate(((183,177,147),(142,148,134),(87,99,103),(108,128,68))):
        sand=14*cloud(428,453)+12*cloud(137,178)+16*cloud(31,27)+16*cloud(7,8)
        if i==TURF:
            rgb=tone+(sand+26*cloud(86,211))[...,None]
        else:
            y=v+.083*u+.014*np.sin(8*u+v)+.006*cloud(32,9)+.002*cloud(103,63)
            for j in range(19):
                d=(y-rng.uniform(-.1,1.16))*rng.uniform(67,237)
                sand+=(28*np.exp(-(d+1)**2)-71*np.exp(-d*d))*np.clip(.7+.62*np.sin(11*u+j),0,1)
            nodules=cloud(25,87)+.44*cloud(134,199)+.57*np.cos(y*49)
            sand-=56*np.clip(2*(nodules-1.12),0,1)
            stain=np.clip(.72*cloud(17,4)+cloud(48,8)+.23*cloud(119,67)-.35,0,1)
            rgb=tone+sand[...,None]+stain[...,None]*[-62,-46,-42]
        atlas.paste(Image.fromarray(np.uint8(rgb.clip(0,255))),(512*(i%2),512*(i//2)))
    atlas.save(P/"obj/decor/limescar/seams.png")


def elevation(x,z):
    # Keep the local origin and rock profile on the original survey.
    return uncut("stillmere",x,z)


def faces():
    for side,key in enumerate(("scar","lime","flint","spur")):
        for j in range(28):
            s=36+40*j
            a,b=((s,12),(1140,s),(1152-s,1140),(12,1152-s))[side]
            yield f"{key}-{j:02}",a,b,-90*side


def limestone(m,rng,x,z,yaw):
    a=radians(yaw)
    t=np.arange(-26,27)
    origin=elevation(x,z)

    def profile(depth):
        return elevation(x+t*cos(a)+(depth-12)*sin(a),z-t*sin(a)+(depth-12)*cos(a))-origin

    foot=profile(18)
    crest=np.maximum(foot+4,profile(7)+1.64+1.24*np.cos(t*.51+x+z))
    def height(s,f):
        return np.interp(s,t,foot+f*(crest-foot))

    def front(f):
        return 5.12-4.1*f-1.52*f*f

    # Deep joints run across several courses. The sunken layer behind
    # them meets the ground and is retained at the coarsest level.
    for s in range(-22,22,4):
        for j in range(-1,6):
            m.facet([(u,height(u,f),front(max(0,f))-.71) for u,f in
                     ((s,j/6),(s+4,j/6),(s+4,(j+1)/6),(s,(j+1)/6))],FLINT,rng.random(2))

    tiers=[0,.13,.31,.38,.61,.77,.86,1]
    phase=rng.uniform(0,6)
    for j,(lo,hi) in enumerate(zip(tiers,tiers[1:])):
        width=(4.6,8,5.7,9,6.7,4.1,8)[j]
        breaks=np.linspace(-21.95,21.95,round(44/width)+1)
        breaks[1:-1]+=rng.uniform(-.99,.99,len(breaks)-2)
        for start,end in zip(breaks,breaks[1:]):
            colour=(GREY,CHALK,FLINT,GREY,CHALK,GREY,CHALK)[j]
            reach=rng.uniform(.01,.54)
            wedge=rng.uniform(-.46,.46)
            uv=rng.random(2)
            def ring(f,recess):
                pts=[]
                for w,d in zip((0,.095,.33,.74,.92,1),(-1.42,-.14,.15,.17,-.16,-1.48)):
                    s=start-.14+w*(end-start+.28)+wedge*(f-lo)*4
                    y=height(s,f)+.38*sin(phase+.32*s)+.34*sin(.61*s+f)
                    pts.append((s,y,min(5.91,front(max(0,f))+reach+d-recess)))
                return pts
            rows=(ring(lo-(.27 if j==0 else .04),.29),ring(hi-.026,0),
                  ring(hi,.11),ring(hi+.005,3.85 if j==6 else .87))
            for k,(lower,upper) in enumerate(zip(rows,rows[1:])):
                for n in range(5):
                    mat=(TURF if j==6 and k==2 else CHALK if k==1 else colour)
                    m.facet((lower[n],lower[n+1],upper[n+1],upper[n]),mat,uv)
    yield
    # Angular spalls lie along the toe, within the closed 18 metre margin.
    for i in range(23):
        s=rng.uniform(-21,21)
        w=rng.uniform(.39,1.52)
        lift=rng.uniform(.55,2.29)
        uv=rng.random(2)
        def ring(y,r):
            return [(s+w*r*cos(k*pi/3),height(s,0)+y*lift+.23*sin(k),5.04+.89*r*sin(k*pi/3))
                    for k in range(6)]
        base,rim,cap=ring(-1,.83),ring(.53,1),ring(1,.59)
        for l,h in ((base,rim),(rim,cap)):
            for k in range(6):
                m.facet((l[k],l[k-1],h[k-1],h[k]),i%3,uv)
        m.facet(cap[::-1],TURF if i%5==0 else CHALK,uv)
    yield


# Detached buttresses in the woods beyond the three lakes.
OUTCROPS={
    "sugarloaf":(4.1,3.7,11.3,-.63,8,(.36,.51,.85,1)),
    "undercliff":(6.3,3.2,6.9,1.21,9,(.41,.69,1)),
    "split-spire":(3.2,2.9,8.6,.84,7,(.28,.59,.73,1)),
    "grey-fan":(5.4,3.6,4.8,-.52,7,(.37,.78,1)),
    "pale-cap":(4.6,3.9,8.1,-.38,9,(.25,.77,.91,1)),
    "ice-step":(6.7,3.4,3.8,.25,8,(.56,.87,1)),
}


def buttress(m,rng,design):
    """Follow the inclined beds through the exposed end of a spur."""
    w,d,h,lean,n,beds=design
    steps=np.arange(n)*2*pi/n+rng.uniform(-.14,.14,n)
    size=rng.uniform(.83,1.05,n)
    dip=rng.uniform(.16,.33)*np.sign(lean)
    def rim(y,r):
        f=max(0,y/h)
        result=[]
        for a,v in zip(steps,size):
            taper=1-.33*f*f+.09*f*sin(3*a)
            x=lean*f+w*r*v*taper*sin(a)
            z=d*r*v*taper*cos(a)
            result.append((x,y+dip*x+.09*z+.23*sin(4*a),z))
        return result

    start=-5.1
    for j,f in enumerate(beds):
        y=h*f
        a,b,c,e=rim(start,.95),rim(y-.27,1.05),rim(y-.08,1),rim(y,.91)
        for i in range(n):
            uv=rng.random(2)
            for lo,hi,col in ((a,b,GREY if j==0 else CHALK),(b,c,FLINT),(c,e,GREY)):
                m.facet((lo[i-1],lo[i],hi[i],hi[i-1]),col,uv)
            m.facet((e[i-1],e[i],(lean*f,y+.09,0)),TURF if f==1 else CHALK,uv)
            m.facet((a[i],a[i-1],(0,start,0)),FLINT,uv)
        start=y-.31
    yield
    # Butt joints and russet seams break up the long bright courses.
    for i,a in enumerate(steps):
        x,z=w*.81*sin(a),d*.81*cos(a)
        u=rng.uniform(.61,1.64)
        peak=h*rng.uniform(.24,.82)
        m.loft([(-3.1,x,z,u,u),(.23*peak,x,z,u,.93*u),
                (peak-.35,x*.74,z*.74,.71*u,.61*u),
                (peak,x*.74,z*.74,.49*u,.46*u)],6,GREY if i%2 else CHALK)
    yield


def scree(rows,walk,blocked,sample,sites):
    from country import lake_distance, trail_distance
    from copse import ROCKS, BRAMBLES
    from lakewood import CYPRESS
    from woodlot import COPSE
    from zones.groves import reserve
    rng=np.random.default_rng(2337)
    planted=[]
    for name,x,z,yaw,scale in sites:
        if x<200:
            continue
        # A long broken slope below the ridge, a shorter one on the far
        # side. Keep the survey track clear even at its sharpest turn.
        turn=radians(yaw)
        for j in range(27):
            a=turn+rng.uniform(-.72,.72)+(pi if j%2 else 0)
            r=rng.uniform(4.8,19.4)
            u,v=round(x+r*cos(a),2),round(z-r*sin(a),2)
            if lake_distance(u,v)<3.6 or trail_distance("stillmere",u,v)<10:
                continue
            size=round(float(rng.uniform(.92,1.3)),3)
            if j%5==0:
                group,keys="decor/thickets",BRAMBLES
            elif j in (2,7,11,14):
                group,keys="blocking/lakewood",CYPRESS
            elif j%4==0:
                group,keys="blocking/woodlot",COPSE
            else:
                group,keys="blocking/copse",ROCKS
                size=round(size*(2.65-.092*r),3)
            key=str(rng.choice(tuple(keys)))
            angle=int(rng.integers(360))
            if group.startswith("blocking") and not reserve(walk,blocked,f"obj/{group}/{key}.glb",u,v,angle,size):
                continue
            place(rows,sample,group,key,u,v,angle,size)


def dress(rows,walk):
    from zones.groves import reserve, restrictions
    # Bluffs seen across the marina, the lower pier and the high lake.
    sites=[
        ("split-spire",42,174,143,1.1),("grey-fan",64,188,37,1.02),
        ("undercliff",88,190,20,1.14),("pale-cap",105,181,70,.92),
        ("split-spire",119,163,20,1.1),("sugarloaf",135,152,38,1.35),
        ("grey-fan",134,134,101,.89),("pale-cap",142,134,31,.82),
        ("split-spire",172,117,142,1.18),
        ("grey-fan",465,579,6,1.65),("sugarloaf",448,584,152,1.61),
        ("undercliff",424,586,8,1.51),("split-spire",396,580,31,1.54),
        ("ice-step",376,573,161,1.23),("pale-cap",324,553,81,1.27),
        ("sugarloaf",710,665,143,1.21),("ice-step",744,659,9,1.04),
        ("pale-cap",844,739,119,1.64),("undercliff",851,754,103,1.24),
        ("split-spire",835,786,119,1.55),("grey-fan",801,840,44,1.29),
        ("ice-step",777,851,18,1.31),("undercliff",736,871,14,1.39),
        ("sugarloaf",713,858,57,1.75),("pale-cap",680,824,114,1.24),
    ]
    blocked=~walk.copy()
    for l,t,r,b in restrictions("stillmere"):
        blocked[t:b+1,l:r+1]=True
    sample=terrain_sampler("stillmere")
    planted=[]
    for name,x,z,yaw,scale in sites:
        if reserve(walk,blocked,f"obj/blocking/limescar/{name}.glb",x,z,yaw,scale):
            place(rows,sample,"blocking/limescar",name,x,z,yaw,scale)
            planted.append((name,x,z,yaw,scale))
    scree(rows,walk,blocked,sample,planted)

    for name,x,z,yaw in faces():
        place(rows,elevation,"decor/limescar",name,x,z,yaw)


if __name__=="__main__":
    paint()
    rng=np.random.default_rng(SEED)
    for name,x,z,yaw in faces():
        mesh=Bedding()
        small_shape(name,mesh,limestone(mesh,rng,x,z,yaw),ATLAS,"limescar")
        assert max(p[2] for p in mesh.positions)<6
    for name,design in OUTCROPS.items():
        w,d,h,lean,n,_=design
        def hull(m):
            m.loft([(-3,0,0,w*.91,d*.91),(.37*h,0,0,w*.8,d*.78),(h,lean,0,w*.6,d*.6)],n,CHALK)
        export("limescar",name,lambda m:buttress(m,rng,design),hull,ATLAS,Bedding(),always_lods=True)
