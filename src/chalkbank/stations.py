"""Make the working parts of the White Cut readable from either approach."""
from math import pi, sin, cos
from fittings import spar, OAK, ROPE, IRON, BRONZE, PAINT, SLATE


def hoop(m,height,radius,width,mat):
    for i in range(14):
        a,b = 2*pi*i/14,2*pi*(i+1)/14
        spar(m,(radius*sin(a),height,radius*cos(a)),
             (radius*sin(b),height,radius*cos(b)),width,mat,5)


def burner(m):
    # Two iron belts bind the firing chamber. Corbels carry the upper lip.
    for y in (2.68,4.77):
        hoop(m,y,3.4-(y+.45)*1.4/5.95,.10,IRON)
    for side in (-1,1):
        for x in (-1.12,1.12):
            m.box(x,-.53,side*2.98,.95,.82,1.31,SLATE)
            for j in range(3):
                m.box(x,.28+j*.59,side*(2.99-.06*j),.85-.09*j,.56,1.21,SLATE)
        m.box(0,2.04,side*2.98,3.27,.28,1.18,OAK)
        m.box(0,2.33,side*2.94,3.58,.18,1.36,SLATE)
        for i in range(7):
            m.box((i-3)*.23,.08,side*3.38,.086,1.98,.09,IRON)
        for y in (.41,1.73):
            m.box(0,y,side*3.46,1.88,.095,.09,IRON)
    yield
    for i in range(14):
        a = i*2*pi/14
        x,z = sin(a),cos(a)
        m.box(1.95*x,5.53,1.95*z,.63,.72 if i%2 else .52,.65,SLATE)
        spar(m,(2.29*x,4.29,2.29*z),(2.45*x,5.53,2.45*z),.14,SLATE,5)
    hoop(m,5.72,2.31,.14,SLATE)
    # A short service ladder follows the inward taper of the kiln.
    for z in (-.42,.42):
        spar(m,(-3.87,-.32,z),(-2.39,6.5,z),.084,OAK)
    for i in range(14):
        x,y = -3.78+i*.096,.1+.44*i
        spar(m,(x,y,-.46),(x,y,.46),.055,OAK,5)
    yield


def pennon(m,x,y,z,length,side):
    # Turn each panel into the wind and leave a split tail.
    for k in range(7):
        def point(j,below):
            return (x+side*(.14*j+.13*sin(j*.67)), y-j*length/7,
                    z+.09*sin(1.46*j)+below*(.34+.06*cos(j)))
        panel = [point(k,-1),point(k,1),point(k+1,1),point(k+1,-1)]
        for orientation in (panel,panel[::-1]):
            m.simple_face(orientation,BRONZE if k in (1,5) else PAINT)
    for j in (-1,1):
        face = [point(7,0),point(7,j),(x+side*1.14,y-length-.38,z+j*.38)]
        m.simple_face(face,PAINT)
        m.simple_face(face[::-1],PAINT)


def marker(m,beacon):
    if beacon:
        # Trestle and an open ironwork crown above the flagged crossbar.
        for x in (-.69,.69):
            for z in (-.69,.69):
                spar(m,(x,-.25,z),(.42*x,3.23,.42*z),.12,OAK)
                m.box(x,-.36,z,.46,.81,.46,SLATE)
        for h,r in ((1.41,.78),(3.22,.57),(4.68,.54)):
            m.loft([(h,0,0,r,r),(h+.16,0,0,r,r)],8,IRON)
        m.box(0,5.04,0,3.91,.21,.24,OAK)
        for side in (-1,1):
            spar(m,(side*1.83,5.13,-.49),(side*1.83,5.13,.49),.067,BRONZE)
            pennon(m,1.83*side,5.12,0,1.61,side)
        yield
        m.loft([(4.99,0,0,.56,.56),(5.26,0,0,.81,.81)],10,IRON)
        for i in range(10):
            a = i*pi/5
            spar(m,(.73*cos(a),5.19,.73*sin(a)),(1.06*cos(a),6.23,1.06*sin(a)),.083,IRON,6)
            spar(m,(0,5.18,0),(.53*cos(a),6.26+.31*sin(i*3),.53*sin(a)),.123,OAK)
        hoop(m,6.06,1.03,.088,IRON)
    else:
        # Plumb bob hangs away from the marked stone. Use a line and
        # brass divisions on the reverse for crews coming down the slope.
        for j in range(8):
            m.box(0,.49+.21*j,-.345,.28 if j%3 else .48,.059,.094,BRONZE)
        m.box(0,2.46,0,1.72,.14,.25,OAK)
        for side in (-1,1):
            spar(m,(side*.77,2.53,0),(side*.77,1.05,0),.029,ROPE,5)
            m.loft([(.8,side*.77,0,.015,.015),(.99,side*.77,0,.136,.136),
                    (1.14,side*.77,0,.08,.08)],7,BRONZE)
        yield
        m.loft([(2.55,0,0,.25,.25),(2.84,0,0,.18,.18)],8,IRON)
        spar(m,(0,2.78,-.58),(0,2.78,.64),.116,BRONZE)
        spar(m,(0,2.78,.56),(0,2.78,.72),.159,IRON)
    yield


def balance(m):
    # Taut dyed cloth above the samples, and a shallow pan at each end
    # of the balance. The pans hang free of the table's three weights.
    for x in (-1.19,1.19):
        for z in (-.52,.52):
            m.box(x,.8,z,.12,2.18,.12,OAK)
        m.box(x,2.94,0,.15,.12,1.97,OAK)
        m.box(x,2.91,0,.11,.58,.12,OAK)
    for j in range(9):
        x = -1.62+j*.36
        for side in (-1,1):
            face=[(x,3.49,0),(x+.36,3.49,0),(x+.36,2.97,side*1.07),(x,2.97,side*1.07)]
            for f in (face,face[::-1]):
                m.simple_face(f,PAINT if j%3 else BRONZE)
            m.box(x+.18,2.71+.08*(j%2),side*1.07,.36,.26-.08*(j%2),.05,PAINT)
    yield
    m.box(0,1.05,.51,.105,1.44,.1,IRON)
    m.box(0,2.41,.51,1.81,.078,.078,BRONZE)
    for x in (-.81,.81):
        for j in range(3):
            a = 2*pi*j/3
            spar(m,(x,2.43,.51),(x+.24*cos(a),1.72,.51+.24*sin(a)),.017,ROPE,5)
        m.loft([(1.59,x,.51,.14,.14),(1.73,x,.51,.31,.31)],10,BRONZE)
    yield


def wagon(m):
    for x in (-1.06,1.06):
        for i in range(5):
            m.box(x,.65,i*.69-1.38,.129,1.01-.07*(i%2),.15,OAK)
        for j in range(2):
            m.box(x,.88+.39*j,0,.09,.19,3.03,OAK)
        spar(m,(x,.09,1.5),(.68*x,.76,2.43),.13,OAK)
        spar(m,(x,1.41,-1.38),(.74*x,1.97,.26),.079,IRON)
        spar(m,(x,1.41,1.38),(.74*x,1.97,.26),.079,IRON)
    yield
    spar(m,(-.85,1.97,.26),(.85,1.97,.26),.10,PAINT)
    for z in (-1.31,1.31):
        for i in range(3):
            m.box(i*.56-.56,.47,z,.25,.96,.09,PAINT)
        m.box(0,1.32,z,2.11,.15,.13,OAK)
    for j in range(4):
        a = -.63+j*.43
        m.loft([(.53,a,.76,.29,.39),(1.15,a,.73,.35,.31),
                (1.51+.12*cos(j*4),a,.79,.14,.16)],6,SLATE)
    yield


def gear(m,name):
    if name=='lime-kiln':
        yield from burner(m)
    elif name in ('datum-stone','bench-beacon'):
        yield from marker(m,name=='bench-beacon')
    elif name=='weigh-table':
        yield from balance(m)
    elif name=='spoil-sledge':
        yield from wagon(m)
