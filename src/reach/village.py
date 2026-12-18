"""Bellwater cottages, market awnings and the village well."""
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

def market_awning(m):
    # The low approaches see the lining. Reverse the UVs with the winding
    # so the embroidery meets at the seams on either side of the cloth.
    indigo, linen, gold = 11, 0, 7

    def cloth(points, slot=indigo):
        uv = [(0,1),(1,1),(.5,0)] if len(points)==3 else [(0,1),(1,1),(1,0),(0,0)]
        if slot == linen:
            # Undyed linen from the pale limewash swatch.
            uv = [(.63+.13*u,.43+.19*v) for u,v in uv]
        elif slot == gold:
            # The honey-coloured panel between the lead strips.
            uv = [(.39+.028*u,.61+.04*v) for u,v in uv]
        m.simple_face(points,slot,uv)
        m.simple_face(points[::-1],slot,uv[::-1])

    # Cut the chevrons into the cloth. The same hem runs across each
    # narrow roof panel and the full width of each end of the stall.
    def hem(a,b):
        def at(t,y):
            return (a[0]+t*(b[0]-a[0]), y, a[1]+t*(b[1]-a[1]))

        cloth([at(0,2.57),at(1,2.57),at(1,2.65),at(0,2.65)],gold)
        for edge in (0,1):
            cloth([at(.5,2.32),at(edge,2.57),at(.5,2.57)])
            cloth([at(.5,2.22),at(edge,2.47),at(edge,2.57),at(.5,2.32)],linen)
            cloth([at(.5,2.17),at(edge,2.42),at(edge,2.47),at(.5,2.22)],gold)

    for sign in (-1,1):
        z = sign*1.84
        for k in range(5):
            a = -2.68+1.072*k
            b = a+1.072
            cloth([(a,2.65,z),(b,2.65,z),(b,3.72,0),(a,3.72,0)])
            hem((a,z),(b,z))
        x = sign*2.68
        cloth([(x,2.65,-1.84),(x,2.65,1.84),(x,3.72,0)])
        hem((x,-1.84),(x,1.84))


def saffron_awning(m):
    # From the tower the stalls flank opposite roads. Reserve indigo
    # and the pointed hem for Pella. Round each bay of the east awning.
    saffron, linen, green = 7, 0, 15

    def panel(points,slot):
        # Sample the pane, whitewash and dark leaf on the village sheet.
        x,y,w,h = {saffron:(.39,.61,.028,.04), linen:(.63,.43,.13,.19),
                   green:(.57,.57,.054,.075)}[slot]
        corners = [(0,1),(1,1),(.5,0)] if len(points)==3 else [(0,1),(1,1),(1,0),(0,0)]
        uv = [(x+u*w,y+v*h) for u,v in corners]
        m.simple_face(points,slot,uv)
        m.simple_face(points[::-1],slot,uv[::-1])

    def scallop(a,b,colour):
        def at(t,h):
            return (a[0]+t*(b[0]-a[0]), h, a[2]+t*(b[2]-a[2]))

        # The dark facing follows the curve on both sides of the cloth.
        for i in range(4):
            u,v = i/4,(i+1)/4
            left,right = (2.41-.18*sin(t*pi) for t in (u,v))
            panel([at(u,left),at(v,right),at(v,2.65),at(u,2.65)],colour)
            panel([at(u,left-.06),at(v,right-.06),at(v,right),at(u,left)],green)

    for sign in (-1,1):
        z = sign*1.84
        for i in range(7):
            x0,x1 = (-2.68+5.36*j/7 for j in (i,i+1))
            a,b = (x0,2.65,z),(x1,2.65,z)
            colour = linen if i%2 else saffron
            panel([a,b,(x1,3.72,0),(x0,3.72,0)],colour)
            scallop(a,b,colour)
        x = sign*2.68
        for i in range(3):
            z0,z1 = (-1.84+3.68*j/3 for j in (i,i+1))
            a,b = (x,2.65,z0),(x,2.65,z1)
            colour = linen if i%2 else saffron
            panel([a,b,(x,3.72,0)],colour)
            scallop(a,b,colour)


def produce(m):
    for k in range(4):
        x=-1.47+k*.94
        m.box(x,.98,.55,.73,.25,.55,WOOD)
        for j in range(3):
            m.loft([(1.20,x-.23+.22*j,.55,.07,.07),(1.35,x-.23+.22*j,.55,.115,.10),
                    (1.43,x-.23+.22*j,.55,.06,.06)],6,PLASTER if k%2 else LEAF)


def silk_counter(m):
    # Match the indigo canopy and pick out the edges in unbleached silk
    # and honey gold, all from the existing building sheet.
    indigo, linen, gold, green, wood = 11, 0, 7, 15, 13

    def cloth(points, slot, uv):
        if slot == linen:
            uv = [(.63+.13*u, .43+.19*v) for u,v in uv]
        elif slot == gold:
            uv = [(.39+.028*u, .61+.04*v) for u,v in uv]
        elif slot == green:
            uv = [(.64+.12*u, .25+.3*v) for u,v in uv]
        m.simple_face(points,slot,uv)

    # Three samples laid over the table lip. The long one carries the
    # crescent pattern between two strips of binding.
    for centre,width,hem,slot in [(-.62,.34,.44,linen),(-.04,.76,.24,indigo),
                                  (.53,.30,.51,indigo)]:
        rows = [(.18,1.025,0), (1.08,1.025,.41), (1.13,1.004,.45),
                (1.15,.945,.49), (1.16,hem+.12,.90), (1.17,hem+.07,.95),
                (1.175,hem,1)]
        def at(row,k):
            z,y,v = rows[row]
            wave = sin(3*pi*k/4)
            return (centre+width*(k/8-.5), y-.024*abs(wave)*v,
                    z+.036*wave*max(0,2*v-1))
        for j in range(len(rows)-1):
            for k in range(8):
                corners = [(j,k),(j+1,k),(j+1,k+1),(j,k+1)]
                colour = gold if j==4 or k in (0,7) else slot
                points = [at(r,i) for r,i in corners]
                uv = [(i/8,rows[r][2]) for r,i in corners]
                cloth(points,colour,uv)
                if j>=3:
                    cloth(points[::-1],colour,uv[::-1])

    def bolt(x,y,z,r,length,slot,standing):
        # Bind the dyed ends in gold and leave the spindle just proud.
        def point(i,along,radius):
            a=2*pi*i/12
            u,v=radius*cos(a),radius*sin(a)
            return (x+u,y+along,z-v) if standing else (x+u,y+v,z+along)
        rings = [(0,r),(.62*length,r),(.7*length,r),(length,r),
                 (length,.91*r),(length,.23*r),(length+.035,.20*r)]
        for j,material in enumerate((slot,gold,slot,gold,slot,wood)):
            for i in range(12):
                corners = [(j,i),(j,i+1),(j+1,i+1),(j+1,i)]
                cloth([point(k,*rings[t]) for t,k in corners],material,
                      [(k/12,t-j) for t,k in corners] if j!=4 else
                      [(.5+.43*cos(2*pi*k/12)*rings[t][1]/r,
                        .5+.43*sin(2*pi*k/12)*rings[t][1]/r) for t,k in corners])
        for i in range(12):
            for along,radius,order in [(length+.035,.20*r,(i,i+1)),(0,r,(i+1,i))]:
                cloth([point(i,along,0)]+[point(k,along,radius) for k in order],
                      gold if along else slot,[(.5,.5),(0,0),(1,0)])

    # Face the cut ends toward Pella. A taller bundle marks the north end.
    for x,y,length,slot in [(-1.64,1.25,.81,indigo),(-1.16,1.25,.87,green),
                             (-1.40,1.25+.24*sqrt(3),.83,linen)]:
        bolt(x,y,.19,.24,length,slot,False)
    for x,z,height,slot in [(.98,.38,.94,linen),(1.51,.36,1.06,indigo),
                            (1.23,.82,.72,indigo),(1.72,.81,.87,green)]:
        bolt(x,1.01,z,.22,height,slot,True)


def market(m,awning=market_awning,wares=produce):
    for x in (-2.3,2.3):
        for z in (-1.45,1.45):
            m.box(x,-.22,z,.15,3.06,.15,WOOD)
    awning(m)
    yield
    # A ridgepole and two trestles carry the cloth between the posts.
    m.box(0,3.54,0,5.28,.13,.15,WOOD)
    for x in (-2.3,2.3):
        m.box(x,2.60,0,.16,.16,3.10,WOOD)
        m.box(x,2.76,0,.13,.82,.13,WOOD)
    for z in (-1.45,1.45):
        m.box(0,2.69,z,5.24,.12,.15,WOOD)
    for x in (-2.3,2.3):
        for z in (-1.45,1.45):
            m.box(x,-.3,z,.39,.49,.39,STONE)
            m.box(x,.19,z,.29,.15,.29,STONE)
            m.box(x,2.51,z,.25,.14,.25,WOOD)
    m.box(0,.82,.58,3.94,.19,1.07,WOOD)
    for x in (-1.6,1.6):
        for z in (.15,.98):m.box(x,0,z,.18,.83,.18,WOOD)
    wares(m)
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

    def indigo_hull(m):
        market_hull(m)
        # The shoulder camera passes between the posts on the turn to Orin.
        # Allow half a metre above the cloth for the near plane (ZON-046).
        hem = [(x,2.17,z) for x,z in ((-2.68,1.84),(2.68,1.84),
                                      (2.68,-1.84),(-2.68,-1.84))]
        eaves = [(x,3.15,z) for x,_,z in hem]
        left, right = (-2.68,4.22,0), (2.68,4.22,0)
        m.simple_face(hem[::-1],CLOTH)
        for i in range(4):
            j = (i+1)%4
            m.simple_face([hem[i],hem[j],eaves[j],eaves[i]],CLOTH)
        a,b,c,d = eaves
        for side in ([a,b,right,left],[b,c,right],[c,d,left,right],[d,a,left]):
            m.simple_face(side,CLOTH)

        # A low camera can pass between the counter and the canopy.
        # Cover the stacked rolls with room for the near plane, leaving
        # the gap between the two displays open (ZON-046).
        m.box(-1.40,1,.72,1.58,1.12,1.40,CLOTH)
        m.box(1.35,1,.70,1.64,1.17,1.44,CLOTH)

    export("village","dyers-stall",lambda m:market(m,wares=silk_counter),indigo_hull,
           BUILDING_ATLAS,VillageSurface(1))
    export("village","saffron-stall",lambda m:market(m,saffron_awning),market_hull,
           BUILDING_ATLAS,VillageSurface(1))
    export("village","covered-well",well,lambda m:m.loft([(-.12,0,0,1,1),(.98,0,0,1,1)],12,STONE),BUILDING_ATLAS,VillageSurface(2))
if __name__=="__main__": build()
