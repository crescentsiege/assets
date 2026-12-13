"""Open timber portals and the wick keepers' tools on the road through the fen."""
from math import pi, cos, sin
from fittings import OAK, ROPE, IRON, BRONZE, SLATE, PAINT, spar


def arch(m,style,lantern):
    # All four frames are clear above a 3.65 m passage at the centre.
    height = (4.36,4.72,4.18,4.65)[style]
    for side in (-1,1):
        x = side*1.53
        m.box(x,-1.28,0,.22,height+1.34,.22,OAK)
        m.box(x,-.37,0,.34,.85,.31,IRON)
        for y in (.42,1.02,height-.13):
            m.box(x,y,0,.31,.13,.34,BRONZE)
        for z in (-1.12,1.12):
            spar(m,(x,.12,z),(x,1.77,0),.095,OAK,6)
        spar(m,(x,height-1.24,0),(side*.46,height,.02),.108,OAK,6)
        if style!=1:
            lantern(m,x,1.85,0,.31)
        if style==0:
            spar(m,(x*1.38,height+.09,0),(0,height+1.11,0),.15,SLATE)
            m.box(x*1.21,height-.31,0,.25,.59,.26,PAINT)
        if style==1:
            m.box(x,2.52,0,1.46,.15,.18,OAK)
            for d in (-.43,.53):
                lantern(m,x+d*side,1.72,0,.24 if d>0 else .20)
                m.box(x+d*side,2.02,0,.035,.52,.036,IRON)
        if style==2:
            m.box(x,height+.09,0,.26,.57,.26,BRONZE)
            m.box(x,height+.62,0,.53,.14,.54,SLATE)
        if style==3:
            m.loft([(height,x,0,.41,.41),(height+.14,x,0,.37,.37),
                    (height+.98,x,0,.06,.06)],6,BRONZE)
    if style==2:
        for j in range(6):
            a,b = pi*j/6,pi*(j+1)/6
            def arch_point(t):
                return (1.56*cos(t),height+.77*sin(t),0)
            spar(m,arch_point(a),arch_point(b),.144,OAK,6)
        lantern(m,0,height-.31,0,.48)
    else:
        m.box(0,height,0,4.19,.19,.31,OAK)
        m.box(0,height+.17,0,3.91,.099,.42,SLATE)
        if style in (0,1):
            lantern(m,0,height+.16,0,.44)
        else:
            for j in (-1,0,1):
                m.box(.74*j,height-.38,0,.36,.45,.087,PAINT)
    yield
    for side in (-1,1):
        x = side*1.53
        # Reed lashings flare at each joint. Lanterns have projecting
        # rain caps and a bronze stud above the hook.
        for y in (.61,.73,.85):
            m.loft([(y,x,0,.204,.21),(y+.079,x,0,.204,.21)],7,ROPE)
        if style!=1:
            m.loft([(2.36,x,0,.46,.41),(2.56,x,0,.12,.11)],8,BRONZE)
        m.box(x,height-.49,0,.34,.21,.35,IRON)
    yield


def gallery(m,lantern):
    # A leaning keeper's walk below the round light. The rail and struts
    # follow the lean of the existing tower.
    for j in range(12):
        a,b = j*pi/6,(j+1)*pi/6
        def point(t,r,y):
            return (.09*y+r*cos(t),y,r*sin(t))
        m.simple_face([point(a,2,3.67),point(b,2,3.67),point(b,2.88,3.67),point(a,2.88,3.67)],OAK)
        spar(m,point(a,1.9,2.27),point(a,2.78,3.65),.11,OAK,5)
        spar(m,point(a,2.84,3.62),point(a,2.84,4.54),.067,OAK,5)
        spar(m,point(a,2.84,4.46),point(b,2.84,4.46),.074,BRONZE,6)
        spar(m,point(a,2.89,3.65),point(b,2.89,3.65),.105,SLATE,6)
        if j%3==0:
            lantern(m,*point(a,2.84,4.53),.214)
    yield


def station(m,name,lantern):
    if name=="leaning-lamphouse":
        yield from gallery(m,lantern)
    elif name in ("wick-frame","medicine-rack","shade-cradle"):
        w = {"wick-frame":1.04,"medicine-rack":1.17,"shade-cradle":.82}[name]
        h = 2.52 if name=="wick-frame" else 2.13
        for side in (-1,1):
            m.box(w*side,-.28,0,.14,h+.34,.15,OAK)
            spar(m,(w*side,h-.73,0),(w*side*.54,h-.07,0),.082,OAK,5)
            m.box(0,h-.25,side*.51,w*2+.34,.12,.13,OAK)
            lantern(m,w*side,1.38,0,.21)
            for j in range(7):
                x = (j-3)*(2*w+.55)/7
                a = x-.18
                b = x+.18
                face=[(a,h+.24,0),(b,h+.24,0),(b,h-.28,side*.65),(a,h-.28,side*.65)]
                for f in (face,face[::-1]):
                    m.simple_face(f,PAINT if j%3==0 else SLATE)
                m.box(x,h-.46,side*.65,.28,.19,.06,ROPE)
        yield
        if name=="wick-frame":
            for x in (-.68,-.23,.23,.68):
                for y in (.84,1.56):
                    m.loft([(y,x,0,.16,.16),(y+.082,x,0,.16,.16)],7,OAK)
                m.loft([(.92,x,0,.11,.11),(1.55,x,0,.11,.11)],8,ROPE)
        else:
            for x in (-w*.79,w*.79):
                for i in range(3):
                    z = .25*(i-1)
                    m.loft([(.12,x,z,.093,.093),(.62,x,z,.092,.092),
                            (.68,x,z,.046,.046)],6,BRONZE)
        yield
