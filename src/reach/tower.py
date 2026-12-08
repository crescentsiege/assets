"""A shattered ring tower with an open gate and loose fallen masonry."""
from math import pi,cos,sin,atan2,hypot
from shapes import *
from ruin_paint import tower_atlas

ATLAS_ID="obj/blocking/tower/ruin-masonry.ktx2"

class RuinSurface(Surface):
    map_uv=staticmethod(lambda material,u,v:(u,v))

    def face(self,points,mat,coords=None):
        angles=[((atan2(x,z)+pi/16)/(2*pi))%1 for x,y,z in points]
        if max(angles)-min(angles)>.5:
            if sum(u>.5 for u in angles)>len(angles)/2:
                angles=[1 if u<.5 else u for u in angles]
            else:
                angles=[0 if u>.5 else u for u in angles]
        a,b,c=points[:3]
        ab=[b[i]-a[i] for i in range(3)]
        ac=[c[i]-a[i] for i in range(3)]
        nx=ab[1]*ac[2]-ab[2]*ac[1]
        ny=ab[2]*ac[0]-ab[0]*ac[2]
        nz=ab[0]*ac[1]-ab[1]*ac[0]
        radii=[hypot(x,z) for x,y,z in points]
        if mat==WOOD:
            coords=[(.5+z/5+x*.12,.95+y*.002) for x,y,z in points]
        elif abs(ny)>1.2*hypot(nx,nz):
            coords=[(.64+x/28,.27+z/14) for x,y,z in points]
        else:
            if max(radii)-min(radii)>(max(angles)-min(angles))*20:
                # Cut ends face along the wall. Unwrap their thickness in metres.
                anchor=.13+.71*sum(angles)/len(angles)
                angles=[anchor+(r-2.5)/20 for r in radii]
            coords=[(u,.004+.895*(9.8-y)/10.4) for u,(x,y,z) in zip(angles,points)]
        self.simple_face(points,mat,coords)

    def loft(self,rows,sides,mat):
        start=len(self.uv)
        self.rings(rows,sides)
        _,x,z,_,_=rows[0]
        self.uv[start:]=[(.42+.18*x+.095*u,.53+.075*z+.085*v) for u,v in self.uv[start:]]


def wedge(m,a,b,inner,outer,low,high,mat):
    def p(t,r,y): return (r*sin(t),y,r*cos(t))
    A,B,C,D=p(a,outer,low),p(b,outer,low),p(b,outer,high),p(a,outer,high)
    E,F,G,H=p(a,inner,low),p(b,inner,low),p(b,inner,high),p(a,inner,high)
    for face in ((A,B,C,D),(F,E,H,G),(D,C,G,H),(B,A,E,F),(E,A,D,H),(B,F,G,C)):
        m.face(face,mat)

def crown(m,a,b,base,crest):
    # Each broken cap exposes a slanting fracture and an irregular inner lip.
    outline=[(a,3.32),(b-.035,3.35),(b,3.03),(b-.024,2.48),(a+.04,2.43),(a,2.74)]
    bottom=[(r*sin(t),base,r*cos(t)) for t,r in outline]
    top=[((r-.05)*sin(t+.012),crest+offset,(r-.05)*cos(t+.012))
         for (t,r),offset in zip(outline,(.12,-.16,-.29,-.19,.04,.09))]
    for i in range(len(top)):
        j=(i+1)%len(top)
        m.face([bottom[i],bottom[j],top[j],top[i]],STONE)
    m.face(top[::-1],STONE)

def courses(m):
    peaks=[3,3,5,5,6,8,9,9,8,7,5,4,4,2,2,3]
    for k,height in enumerate(peaks):
        a=(k-.5)*2*pi/16;b=(k+.5)*2*pi/16
        # The missing southern stones open a through-door beneath the lintel.
        low=2.55 if k in (0,1,15) else -.45
        wedge(m,a,b,2.46,3.28,low,height*.89+.25,STONE)

def ruin(m):
    courses(m)
    yield
    for k in range(16):
        a=(k-.5)*2*pi/16;b=(k+.5)*2*pi/16
        if k not in (0,1,15):
            wedge(m,a,b,3.17,3.53,-.35,.54,STONE)
        if k in (4,5,6,7,8,9):
            top=[6,8,9,9,8,7][k-4]*.89+.25
            wedge(m,a,b,2.36,3.46,top-.28,top+.07,STONE)
            crown(m,a+.04,b-.025,top+.025,top+.58+.26*sin(3*k))
        if k in (2,3,10,11,12,13):
            top=[3,3,5,5,6,8,9,9,8,7,5,4,4,2,2,3][k]*.89+.25
            crown(m,a+.012,b-.06,top-.045,top+.28+.12*cos(k))
        yield
    for k in (2,4,6,8,10,12,14):
        a=2*pi*k/16
        for y in (0.,.75,1.50,2.25):
            wedge(m,a-.10,a+.10,3.1,3.76-.12*y,y-.05,y+.75,STONE)
        yield
    m.box(0,2.35,2.76,3.10,.43,.85,STONE)
    for i in range(3):
        # Exposed joist ends project from the back wall into the collapsed floor.
        m.box(-.81+i*.67,3.36,-2.34,.21,.24,1.32-.24*i,WOOD)
    yield

def scree(m):
    for i in range(7):
        a=i*2.4;x=1.07*cos(a);z=.78*sin(a);s=.38+.11*(i%3)
        m.loft([(-.18,x,z,.76*s,.55*s),(.15,x+.10,z,s,.76*s),
                (.48+.08*(i%3),x+.07,z,.75*s,.60*s)],5,STONE)
        yield

def build():
    tower_atlas().save(PACKAGE/"obj/blocking/tower/ruin-masonry.png")
    export("tower","broken-ring",ruin,courses,ATLAS_ID,RuinSurface())
    export("tower","fallen-ashlar",scree,lambda m:m.box(0,-.18,0,2.12,.64,1.38,STONE),ATLAS_ID,RuinSurface())
if __name__=="__main__":build()
