"""The rope ferry at work. Freight punts, drying frames and the high-water marks."""
from math import cos, pi, sin
from fittings import Shipyard, spar, hull, OAK, IRON, ROPE, BRONZE, PAINT
from shapes import export
from land import ground

YARD = "obj/blocking/sedge/shipwright.ktx2"


def canvas(m,rows,pattern):
    # Both sides of the cloth can be seen from the opposite landing.
    for j,(a,b) in enumerate(zip(rows,rows[1:])):
        for i in range(len(a)-1):
            face = [a[i],a[i+1],b[i+1],b[i]]
            m.simple_face(face,pattern(i,j))
            m.simple_face(face[::-1],pattern(i,j))


def barge(m,kind):
    frame = hull(m)
    next(frame)
    if kind=="ferry-sail":
        # A tan dipping lug with a painted foot. The broad face looks out
        # across the channel, the wind pushing into the middle of the panels.
        spar(m,(0,.46,.41),(0,6,.41),.097,OAK)
        spar(m,(0,3.71,-2.28),(0,5.94,1.81),.058,OAK)
        spar(m,(0,1.22,-2.38),(0,1.46,1.39),.061,IRON)
        def cloth(i,j):
            u,v = i/8,j/6
            return (.12+.62*sin(u*pi)*sin(v*pi)+.046*cos(u*38),
                    (1-v)*(1.3+.24*u)+v*(3.74+1.93*u),-2.21+3.57*u+.17*v)
        canvas(m,[[cloth(i,j) for i in range(9)] for j in range(7)],
               lambda i,j: PAINT if j==0 or i==0 else BRONZE if i==7 else ROPE)
        yield
        for z in (-2.8,2.8):
            spar(m,(0,.85,z),(0,5.82,.41),.024,ROPE,5)
        for i in range(1,8):
            spar(m,cloth(i,0),cloth(i,6),.016,OAK,4)
        for i in range(2):
            m.box(0,.59,1.86+i*.56,1.09,.57,.46,PAINT)
    elif kind=="fast-passage":
        # A covered passenger boat. Curved hoops carry two awnings.
        def hood(t,z):
            return (cos(t),1.47+.81*sin(t),z)
        for z in (-1.94,0,1.94):
            for x in (-1,1):
                spar(m,(x,.54,z),(x,1.63,z),.072,OAK)
            for i in range(6):
                spar(m,hood(i*pi/6,z),hood((i+1)*pi/6,z),.049,BRONZE,5)
        canvas(m,[[hood(i*pi/6,-1.94+.485*j) for i in range(7)] for j in range(9)],
               lambda i,j: ROPE if j in (1,6) else PAINT)
        yield
        for x in (-1,1):
            spar(m,(x,1.42,-2.1),(x,1.42,2.1),.061,OAK)
            for j in range(8):
                m.box(x,1.29+.037*(j%2),-1.71+.49*j,.039,.21,.46,BRONZE)
    else:
        for i in range(4):
            for x in (-.51,.51):
                y=.61
                z=-1.71+1.11*i
                m.box(x,y,z,.89,.76,.97,ROPE if i%2 else OAK)
                for dx in (-.31,.31):
                    m.box(x+dx,y,z,.078,.81,1.01,PAINT)
        yield
        spar(m,(0,.78,-2.7),(0,3.77,-2.8),.069,OAK)
        for j in range(2):
            m.box(0,3.31-.49*j,-2.34,.045,.38,.86,BRONZE if j else PAINT)
    yield from frame


def rack(m,kind):
    length = 1.96 if kind=="line-rack" else 1.58
    height = 2.95 if kind=="line-rack" else 2.47
    for x in (-length,length):
        spar(m,(x,-1.15,0),(x,height+.37,0),.107,OAK)
        spar(m,(x,-.36,.46),(x,1.84,0),.083,OAK)
        m.box(x,height+.24,0,.32,.23,.32,PAINT)
    spar(m,(-length-.16,height,0),(length+.16,height,0),.088,OAK)
    yield
    if kind=="line-rack":
        # A fish net sags in two bays between the tie points.
        def net(i,j):
            u,v=i/16,j/8
            return (length*(2*u-1)*(.93-.14*v),
                    height-.12-.32*abs(sin(2*u*pi))-(1.76-.11*cos(4*u*pi))*v,
                    .14+.12*sin(6*u+1.6*v))
        for j in range(9):
            for i in range(16):
                a,b=net(i,j),net(i+1,j)
                x,y,z=a
                if j in (0,8) and i%2:
                    m.loft([(y-.13,x,z,.07,.07),(y,x,z,.12,.11),
                            (y+.13,x,z,.06,.06)],6,BRONZE if j==0 else IRON)
                if j in (0,4,8):
                    spar(m,a,b,.028,ROPE,4)
        yield
        for i in range(17):
            for j in (0,4):
                spar(m,net(i,j),net(i,j+4),.023,PAINT,4)
    else:
        for j in range(6):
            u = -length+.4+.46*j
            span=.76+.7*sin(j*1.9)**2
            canvas(m,[[(u+i*.20,height-span*k/3,.11+.107*cos(k+j*.91+i*.6))
                       for i in range(3)] for k in range(4)],
                   lambda i,k: BRONZE if k==2 else (PAINT,ROPE,PAINT)[j%3])
            spar(m,(u,height+.1,0),(u,height-.19,.19),.028,IRON,4)
    yield


def marker(m,kind):
    double = kind=="reach-gauge"
    for x in ((-.43,.43) if double else (0,)):
        m.loft([(-1.29,x,0,.25,.24),(.4,x,0,.18,.16),
                (3.81,x,0,.086,.086)],8,OAK)
        for y in (1.12,1.32,3.04):
            m.loft([(y,x,0,.196,.18),(y+.14,x,0,.196,.18)],8,ROPE)
    m.box(0,3.35,0,1.93,.17,.15,OAK)
    yield
    if double:
        m.box(0,.46,0,.51,3.24,.18,PAINT)
        for i in range(10):
            m.box(-.072 if i%2 else 0,.69+.238*i,0,.26 if i%2 else .52,.09,.24,ROPE)
    else:
        for side in (-1,1):
            u=side*.75
            spar(m,(u,3.31,0),(u,2.94,0),.027,IRON)
            m.loft([(2.26,u,0,.13,.13),(2.36,u,0,.26,.26),
                    (2.81,u,0,.26,.26),(2.95,u,0,.14,.14)],8,BRONZE)
            m.loft([(2.82,u,0,.33,.33),(3.04,u,0,.09,.09)],8,PAINT)
    yield


def build():
    def box(w,h,d):
        return lambda m:m.box(0,-.78,0,w,h+.78,d,OAK)
    for name in ("ferry-sail","fast-passage","bale-boat"):
        export("strand",name,lambda m:barge(m,name),box(2.18,1,6.22),YARD,Shipyard())
    for name in ("line-rack","dyed-sails"):
        export("strand",name,lambda m:rack(m,name),box(4 if name=="line-rack" else 3.31,2.5,.49),YARD,Shipyard())
    for name in ("reach-gauge","pair-lamps"):
        export("strand",name,lambda m:marker(m,name),box(1.17 if name=="reach-gauge" else .41,3.66,.45),YARD,Shipyard())


def moorings():
    # The water surface is at 2.55 m. Seat the flat keels slightly below it.
    for name,x,z,yaw,size in (
        ("ferry-sail",18.84,29.1,75,1.09),("bale-boat",30.8,34.2,72,1.11),
        ("fast-passage",36,26.6,101,1.25),("ferry-sail",46.8,29.7,125,.98),
        ("fast-passage",56.6,34,63,.93),("bale-boat",75.4,27.4,77,1.16),
        ("ferry-sail",98.3,27,68,1.21),("fast-passage",86.2,27.3,108,1.08),
    ):
        yield "obj/blocking/strand/"+name+".glb",x,z,2.55-.21*size,yaw,size
    for name,x,z,yaw,size in (
        ("pair-lamps",27.2,44.9,-16,.94),("line-rack",16.15,42.21,21,.87),
        ("reach-gauge",42.7,39.8,5,.89),("line-rack",51.4,41.7,12,1.18),
        ("pair-lamps",61.4,40.2,72,1.03),("line-rack",86.3,35.2,11,1.13),
        ("dyed-sails",96.1,38.8,-19,.97),("pair-lamps",94.4,41.3,4,1.06),
        ("line-rack",89.6,56.68,7,.85),("dyed-sails",98.15,57.93,-31,1.04),
        ("reach-gauge",106.5,32.6,26,.94),("pair-lamps",112.6,30.4,53,.97),
        ("dyed-sails",47.2,62.35,-34,.91),
    ):
        yield "obj/blocking/strand/"+name+".glb",x,z,ground(x,z),yaw,size
