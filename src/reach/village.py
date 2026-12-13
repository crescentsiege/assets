"""Bellwater cottages, indigo market awning and the village well."""
from math import sin,cos,pi
from PIL import Image
from shapes import *
from building_paint import cottage_atlas

BUILDING_ATLAS="obj/blocking/village/building-materials.ktx2"

class VillageSurface(Surface):
    def __init__(self, variant):
        super().__init__()
        self.variant=variant

    @staticmethod
    def map_uv(slot,u,v):
        def inset(value):
            return .006+.988*max(0,min(1,value))
        return ((slot%4+inset(u))/4,(slot//4+inset(v))/4)

    def face(self,points,mat,coords=None):
        axes=list(zip(*points))
        spans=[max(axis)-min(axis) for axis in axes]
        horizontal=0 if spans[0]>=spans[2] else 2
        side=0 if horizontal==0 else 1
        variant=(self.variant+side+(sum(axes[2-horizontal])<0))%3
        if mat==PLASTER:
            # The wall and gable triangle use a single vertical elevation drawing.
            slot=variant+4*side
            coords=[(.5+p[horizontal]/6.4,1-(p[1]+.5)/6.4) for p in points]
        elif mat==STONE:
            slot=8+variant
            footing=max(axes[1])<1.2
            coords=[(.5+p[horizontal]/5.8,1-(p[1]+.16)/2.1 if footing else
                     .16+(max(axes[1])-p[1])/3.8) for p in points]
            if spans[1]<.01:
                coords=[(.5+p[0]/6,.45+p[2]/6) for p in points]
        elif mat==WOOD:
            longest,across=sorted(range(3),key=lambda a:spans[a],reverse=True)[:2]
            slot=12+variant
            coords=[(.18+(p[across]-min(axes[across]))/max(1.38,spans[across]*1.4),
                     .9-(p[longest]-min(axes[longest]))/max(2.9,spans[longest]*1.2)) for p in points]
        else:
            slot={ROOF:3,WINDOW:7,CLOTH:11,LEAF:15}[mat]
            if mat==ROOF:
                # A roof slope runs from ridge to eave. Sample along its whole length.
                coords=[(.5+p[2]/5.1,min(abs(p[0])/3.1,1)) for p in points]
        self.simple_face(points,slot,coords)

    def loft(self,rows,sides,mat):
        slot={WOOD:12+self.variant,PLASTER:0,LEAF:15}[mat]
        super().loft(rows,sides,slot)


def roof(m,w,d,eave,ridge,mat=ROOF,gable_depth=None):
    for side in (-1,1):
        outer=side*w
        pts=[(outer,eave,d),(outer,eave,-d),(0,ridge,-d),(0,ridge,d)]
        if side<0:pts.reverse()
        m.face(pts,mat)
    for side in (-1,1):
        end=side*(d if gable_depth is None else gable_depth)
        pts=[(-w,eave,end),(w,eave,end),(0,ridge,end)]
        m.face(pts if side==1 else pts[::-1],PLASTER)

def cottage(m):
    # A projecting plinth follows the corner posts down into the slope.
    m.box(0,-.53,0,5.61,.75,4.61,STONE)
    m.box(0,.22,0,5.43,.24,4.43,STONE)
    m.box(0,.46,0,5.29,.29,4.27,STONE)
    m.box(0,.75,0,5.05,2.55,4.02,PLASTER)
    roof(m,3.05,2.4,3.12,5.25,gable_depth=2.035)
    m.box(1.65,3,-.81,.70,2.55,.76,STONE)
    yield
    for x in (-2.47,0,2.47):
        for z in (-2.025,2.025):m.box(x,.68,z,.15,2.53,.14,WOOD)
    for z in (-2.04,2.04):
        for y in (.72,2.98):m.box(0,y,z,5.14,.16,.15,WOOD)
        for x in (-1.34,1.34):
            m.box(x,1.34,z*1.017,1.09,1.37,.125,WINDOW)
            m.box(x,1.25,z*1.034,1.26,.115,.23,WOOD)
    m.box(0,.13,2.13,1.02,2.24,.18,WOOD)
    m.box(0,-.10,2.31,1.4,.36,.43,STONE)
    yield
    for side in (-1,1):
        for z in (-1.07,1.07):
            m.box(side*2.55,1.40,z,.13,1.24,1.03,WINDOW)
        for z in (-2.40,2.40):
            # Continuous sloping bargeboards cover the ends of the roof battens.
            x=3.08*side
            for dz in (-.07,.07):
                points=[(0,5.34,z+dz),(x,3.19,z+dz),(x,3.02,z+dz),(0,5.17,z+dz)]
                m.face(points if side*dz<0 else points[::-1],WOOD)
            lip=[(0,5.17,z),(x,3.02,z),(x,3.02,z*.84),(0,5.17,z*.84)]
            m.face(lip if side*z<0 else lip[::-1],WOOD)
            m.face([(0,5.34,z-.07),(0,5.34,z+.07),(x,3.19,z+.07),(x,3.19,z-.07)],WOOD)
    for z in (-2.065,2.065):
        m.box(0,3.06,z,5.18,.16,.15,WOOD)
        m.box(0,3.17,z,.14,2.00,.12,WOOD)
    for y in (.57,1.87):
        m.box(0,y,2.235,.93,.09,.065,WOOD)
    m.box(.34,1.08,2.27,.065,.20,.085,WOOD)
    m.box(1.65,5.5,-.81,.86,.19,.90,STONE)
    for side in (-1,1):
        # Exposed rafter tails, drip rails, sill brackets and shutter boards.
        m.box(side*2.96,3.02,0,.16,.19,4.76,WOOD)
        for j in range(7):
            m.box(side*2.75,2.93,-1.95+.65*j,.57,.18,.14,WOOD)
        for j in (-1,1):
            z=1.07*j
            m.box(side*2.64,1.26,z,.31,.15,1.28,WOOD)
            m.box(side*2.59,2.64,z,.17,.13,1.28,WOOD)
            m.box(side*2.61,1.39,z+j*.78,.12,1.21,.39,WOOD)
            m.box(side*1.34,2.68,j*2.12,1.32,.14,.21,WOOD)
            for k in (-1,1):
                m.box(side*1.34+.43*k,1.06,j*2.14,.12,.27,.18,WOOD)
                m.box(side*1.34+.69*k,1.38,j*2.09,.18,1.27,.14,WOOD)
        for q in (-1,1):
            for j in range(3):
                m.box(side*(2.52-.05*j),.011+.22*j,q*2.08,.56,.2,.46,STONE)
    # A short stair below the threshold. The bottom course can settle in grass.
    m.box(0,-.34,2.55,1.86,.43,.65,STONE)
    m.box(0,.09,2.52,1.61,.09,.47,STONE)
    yield

def market(m):
    for x in (-2.3,2.3):
        for z in (-1.45,1.45):m.box(x,-.22,z,.15,3.28,.15,WOOD)
    for sign in (-1,1):
        for k in range(5):
            a=-2.68+1.072*k;b=a+1.072
            points=[(a,2.65,sign*1.84),(b,2.65,sign*1.84),(b,3.72,0),(a,3.72,0)]
            m.face(points if sign==1 else points[::-1],CLOTH)
            hem=[(a,2.67,sign*1.84),(a+.536,2.32,sign*1.84),(b,2.67,sign*1.84)]
            m.face(hem if sign==1 else hem[::-1],CLOTH)
    yield
    for x in (-2.3,2.3):
        for z in (-1.45,1.45):
            m.box(x,-.3,z,.39,.49,.39,STONE)
            m.box(x,.19,z,.29,.15,.29,STONE)
            m.box(x,2.51,z,.25,.14,.25,WOOD)
    m.box(0,.82,.58,3.94,.19,1.07,WOOD)
    for x in (-1.6,1.6):
        for z in (.15,.98):m.box(x,0,z,.18,.83,.18,WOOD)
    for k in range(4):
        x=-1.47+k*.94
        m.box(x,.98,.55,.73,.25,.55,WOOD)
        for j in range(3):
            m.loft([(1.20,x-.23+.22*j,.55,.07,.07),(1.35,x-.23+.22*j,.55,.115,.10),
                    (1.43,x-.23+.22*j,.55,.06,.06)],6,PLASTER if k%2 else LEAF)
    yield

def well(m):
    for i in range(12):
        a=2*pi*i/12;b=2*pi*(i+1)/12
        def pt(r,y,t):return (r*cos(t),y,r*sin(t))
        for r,R,y,Y in ((1.,1.,-.14,.76),(1.09,1.09,.76,.98)):
            m.face([pt(r,y,b),pt(r,y,a),pt(R,Y,a),pt(R,Y,b)],STONE)
        m.face([pt(1.09,.98,b),pt(1.09,.98,a),pt(.68,.98,a),pt(.68,.98,b)],STONE)
        m.face([pt(.68,.98,b),pt(.68,.98,a),pt(.68,0,a),pt(.68,0,b)],STONE)
    for x in (-1.,1.):m.box(x,0,0,.19,2.78,.21,WOOD)
    roof(m,1.48,.99,2.50,3.40)
    yield
    m.box(0,1.93,0,2.17,.18,.18,WOOD)
    m.box(.26,.45,0,.041,1.53,.044,WOOD)
    m.loft([(.42,.26,0,.15,.15),(.74,.26,0,.21,.21)],10,WOOD)
    yield

def build():
    dest=PACKAGE/"obj/blocking/village"
    dest.mkdir(parents=True,exist_ok=True)
    Image.open(HERE/"paint/reach.png").convert("RGB").resize((1024,1024),Image.Resampling.LANCZOS).save(dest/"reach-materials.png")
    with Image.open(HERE/"paint/reach.png") as original:
        cottage_atlas(original.convert("RGB")).save(dest/"building-materials.png")
    for variant,name in enumerate(("slate-cottage","ridge-cottage","green-cottage")):
        export("village",name,cottage,lambda m:m.box(0,-.28,0,5.11,3.7,4.13,STONE),
               BUILDING_ATLAS,VillageSurface(variant))
    def market_hull(m):
        for x in (-2.3,2.3):
            for z in (-1.45,1.45):m.box(x,-.22,z,.15,3.28,.15,WOOD)
        m.box(0,0,.58,3.94,1.0,1.07,WOOD)
    export("village","dyers-stall",market,market_hull,BUILDING_ATLAS,VillageSurface(1))
    export("village","covered-well",well,lambda m:m.loft([(-.12,0,0,1,1),(.98,0,0,1,1)],12,STONE),BUILDING_ATLAS,VillageSurface(2))
if __name__=="__main__": build()
