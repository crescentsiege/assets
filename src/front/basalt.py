"""Split beds along the outside apron and both sides of the two muster ridges."""
from math import radians, sin, cos, pi

import numpy as np

from front_basin import heights, sample
from escarpment import ATLAS, SHALE, OCHRE, SHADE, TURF, Bedding
from banks import small_shape
from verges import place


def sections():
    for side,bank in enumerate(("silt","east","brick","west")):
        for n in range(16):
            u=46+28*n
            x,z=((u,22),(490,u),(512-u,490),(22,512-u))[side]
            yield f"{bank}-{n:02}",x,z,-side*90,"edge"
    for team,sign in (("moon",1),("sun",-1)):
        for n in range(5):
            z=200+28*n
            for kind,offset,yaw in (("pad",75,-90),("field",113,90)):
                x=offset if sign==1 else 512-offset
                yield f"{team}-{kind}-{n}",x,z,sign*yaw,kind


def ledges(m,rng,x,z,yaw,kind):
    a=radians(yaw)
    s,c=round(sin(a)),round(cos(a))
    origin=sample(x,z)
    # In local space the high bank is behind the face, at negative depth.
    # Match each cross-section against the same 2 m terrain triangles.
    along=np.arange(-18,19,2)
    depths=np.arange(-28,29,2) if kind=="edge" else np.arange(-29,30,2)
    u,d=np.meshgrid(along,depths)
    grid=heights(x+u*c+d*s,z-u*s+d*c)
    grid=np.rint(grid/48*65535)*48/65535-origin

    def sample_face(t,r):
        i=int((t-along[0])//2)
        j=int((r-depths[0])//2)
        p,q=(t-along[i])/2,(r-depths[j])/2
        xx=x+along[i]*c+depths[j]*s
        zz=z-along[i]*s+depths[j]*c
        even=(xx//2+zz//2)%2==0
        cross=min(p,q) if even else max(0,p+q-1)
        return (grid[j,i]*(1-p-q+cross)+grid[j,i+1]*(p-cross)
                +grid[j+1,i]*(q-cross)+grid[j+1,i+1]*cross)

    def limits(t):
        if kind=="edge":
            return 9.76,-8.3
        if kind=="pad":
            return 6.5,-4.3-1.27*sin((z-t*s-218)/21)
        # Follow the bends on the outer, wider shoulder.
        v=z-t*s
        bend=4*sin((v-218)/21)+2*cos((v-247)/13)
        return 9.4+bend,-11.3+bend

    def skin(t,f,lip):
        toe,head=limits(t)
        r=toe+(head-toe)*f
        y=sample_face(t,r)
        y+=lip+(.71+.61*sin(.41*t+z))*max(0,5*f-4)
        return (t,y,r)

    # The slab bases dive into the ground. Keep an unbroken dark outer skin
    # behind the projected beds so their joints never reveal turf streaks.
    for t in range(-16,16,2):
        for j in range(11):
            low,high=j/11,(j+1)/11
            def vertex(b,f):
                return skin(b,f,.51 if f>0 else -.64)
            m.facet([vertex(t,low),vertex(t+2,low),vertex(t+2,high),vertex(t,high)],
                    SHADE,rng.random(2))
    cuts=np.linspace(-15.54,15.54,int(rng.integers(7,10)))
    cuts[1:-1]+=rng.uniform(-.83,.83,len(cuts)-2)
    for left,right in zip(cuts,cuts[1:]):
        lean=rng.uniform(-.72,.72)
        seams=np.array([0,.18,.32,.52,.71,.88,1])
        seams[1:-1]+=rng.uniform(-.044,.044,len(seams)-2)
        for j,(f,g) in enumerate(zip(seams,seams[1:])):
            push=rng.uniform(1.23,2.56) if kind!="field" else rng.uniform(.97,1.78)
            brow=rng.uniform(.38,1.15)
            colour=(SHALE,SHADE,SHALE,OCHRE,SHALE,SHALE)[j]
            offset=rng.random(2)

            def profile(h,lift):
                lo=left+lean*h-.24
                hi=right+lean*h+.24
                w=hi-lo
                return [skin(t,h,lift*strength) for t,strength in
                        ((lo,-.4),(lo+.12*w,.84),(lo+.61*w,1),(hi-.16*w,.77),(hi,-.29))]

            foot=profile(f,push*.42 if j else -.52)
            browline=profile(g-.019,push)
            top=profile(g,brow)
            for k in range(4):
                m.facet([foot[k],foot[k+1],browline[k+1],browline[k]],colour,offset)
                m.facet([browline[k],browline[k+1],top[k+1],top[k]],
                        TURF if j==5 else SHALE,offset)
            if j==5:
                for k in range(4):
                    back=[(t,sample_face(t,r-1.7)-.37,r-1.7) for t,_,r in top[k:k+2]]
                    m.facet([top[k],top[k+1],back[1],back[0]],TURF,offset)
    if kind=="pad":
        # The lower-resolution terrain cuts through the first course at the
        # home roads. Run a buried skirt along the impassable strip at x=67
        # (mirrored on the east), with separate projecting faces above it.
        apron=np.random.default_rng(4810+x+z)
        prev=None
        for t in np.linspace(-15,15,33):
            if not 195<=z-t*s<=314:
                continue
            front=apron.uniform(7.51,7.88)
            base=sample_face(t,front)
            flare=apron.uniform(.22,.74)
            rim=[(t,base-2.13,front),(t,base+flare,front-.07),
                 (t,sample_face(t,6.79)+1.13+flare,7.19),
                 (t,sample_face(t,6.44)+1.49+flare,6.98),
                 (t,sample_face(t,5.97)+1.71,6.22),
                 (t,sample_face(t,5.35)-.33,5.35)]
            if prev:
                for k,slot in enumerate((SHADE,SHALE,OCHRE,SHALE,SHADE)):
                    m.facet([prev[k],rim[k],rim[k+1],prev[k+1]],slot,apron.random(2))
            prev=rim
        for t in np.linspace(-14,14,11):
            if not 197<=z-t*s<=312:
                continue
            y=sample_face(t,7.11)
            size=apron.uniform(.73,1.65)
            # Broken feet of the courses. The outermost point stays inside
            # the non-walkable slope on either side of the court.
            def fan(w,h):
                return [(t+size*w*cos(k*2*pi/6),y+h*size,7.11+.77*w*sin(k*2*pi/6))
                        for k in range(6)]
            a,b,crown=fan(1,-1.93),fan(.94,1.04),fan(.47,1.82)
            for lo,hi in ((a,b),(b,crown)):
                for k in range(6):
                    m.facet([lo[k],lo[k-1],hi[k-1],hi[k]],SHALE,apron.random(2))
            m.facet(crown[::-1],OCHRE,apron.random(2))
    yield
    for j in range(14):
        t=rng.uniform(-14,14)
        toe,head=limits(t)
        r=toe-rng.uniform(.94,3.76)
        h=sample_face(t,r)
        size=rng.uniform(.54,1.29)
        def ring(y,w):
            return [(t+size*w*cos(theta),h+y*size,r+.67*size*w*sin(theta))
                    for theta in np.arange(5)*1.256637]
        bottom,rim,top=ring(-1.76,.87),ring(.73,1.04),ring(1.44,.51)
        uv=rng.random(2)
        for lo,hi in ((bottom,rim),(rim,top)):
            for k in range(5):
                m.facet([lo[k],lo[k-1],hi[k-1],hi[k]],j%3,uv)
        m.facet(top[::-1],SHALE,uv)
    yield


def dress(rows):
    for name,x,z,yaw,_ in sections():
        place(rows,sample,"decor/basalt",name,x,z,yaw)


if __name__=="__main__":
    rng=np.random.default_rng(4716)
    for name,x,z,yaw,kind in sections():
        mesh=Bedding()
        small_shape(name,mesh,ledges(mesh,rng,x,z,yaw,kind),ATLAS,"basalt")
        if kind=="edge":
            assert max(p[2] for p in mesh.positions)<10
