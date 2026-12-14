"""Section profiles, facial planes and garment patterns for the Accord body."""
from math import cos, exp, pi, sin, sqrt
from assetlib import Mesh

# Each UV island has a painted surface. Mirrored limbs share an island.
ISLANDS = {
    "head": {"face": (0, 0, 1, .84), "neck": (0, .84, .67, 1), "ear": (.67, .84, 1, 1)},
    "hair": {"hair": (0, 0, .75, 1), "lock": (.75, 0, 1, 1)},
    "helmet": {"crown": (0, 0, .68, 1), "trim": (.68, 0, 1, .44), "fall": (.68, .44, 1, 1)},
    "upper": {"bodice": (0, 0, .78, .81), "sleeve": (.78, 0, 1, .77),
              "accent": (0, .81, .64, 1), "mantle": (.64, .81, 1, 1)},
    "lower": {"leg": (0, 0, .61, 1), "skirt": (.61, 0, 1, 1)},
    "hands": {"palm": (0, 0, .66, 1), "finger": (.66, 0, 1, .69), "cuff": (.66, .69, 1, 1)},
    "feet": {"boot": (0, 0, .60, 1), "toe": (.60, 0, 1, .70), "welt": (.60, .70, 1, 1)},
}


def clamp(value):
    return max(0, min(1, value))


def fixed(joint):
    return lambda y: ((joint, joint), 0)


def hinge(low, high, centre, half_span):
    return lambda y: ((low, high), clamp(.5 + (y - centre) / (2 * half_span)))


def front_uv(t):
    """Reserve most horizontal texels for the visible front of face and bodice."""
    if t < .25:
        return .4*t
    if t > .75:
        return .9 + .4*(t-.75)
    return .1 + 1.6*(t-.25)


def unit(vector):
    length = sqrt(sum(x*x for x in vector))
    return tuple(x/length for x in vector) if length else (0, 1, 0)


class Pattern:
    def __init__(self, slot, lod):
        self.mesh = Mesh()
        self.islands = ISLANDS[slot]
        self.lod = lod

    def loft(self, rows, sides, island, skin, deform=None, caps=(True, True)):
        """Sew elliptical cross-sections. Rows give height, centre, width and depth radii."""
        lod = self.lod
        count = max(3, round(sides * (1, .81, .60, .32)[lod]))
        target = max(2, round(len(rows)*(1, .78, .55, .34)[lod]))
        selected = [rows[round(i*(len(rows)-1)/(target-1))] for i in range(target)]
        bottom, top = rows[0][0], rows[-1][0]
        x0,y0,x1,y1 = self.islands[island]
        u_pad, v_pad = .002, .002
        positions = []
        coords = []
        for row in selected:
            y, cx, cz, rx, rz = row
            v = (top-y)/(top-bottom)
            ring = []
            for j in range(count+1):
                u = j/count
                a = (2*u-1)*pi
                x, z = cx + rx*sin(a), cz + rz*cos(a)
                pos = (x, y, z)
                ring.append(deform(a, v, pos) if deform else pos)
                t = front_uv(u) if island in {"face","bodice"} else u
                coords.append((x0+u_pad+t*(x1-x0-2*u_pad), y0+v_pad+v*(y1-y0-2*v_pad)))
            positions.append(ring)
        start = len(self.mesh.positions)
        for i, ring in enumerate(positions):
            for j, p in enumerate(ring):
                a, b = ring[(j-1)%count], ring[(j+1)%count]
                c, d = positions[max(0,i-1)][j], positions[min(target-1,i+1)][j]
                ax,ay,az = (v-u for u,v in zip(a,b))
                bx,by,bz = (v-u for u,v in zip(c,d))
                normal = unit((ay*bz-az*by, az*bx-ax*bz, ax*by-ay*bx))
                joints, weight = skin(p[1])
                self.mesh.vertex(p, normal, coords[i*(count+1)+j], joints, weight)
        for i in range(target-1):
            for j in range(count):
                a = start+i*(count+1)+j
                b = a+count+1
                self.mesh.indices.extend((a,a+1,b+1,a,b+1,b))
        for end, enabled in enumerate(caps):
            if not enabled:
                continue
            i = target-1 if end else 0
            centre = tuple(sum(row[k] for row in positions[i][:-1])/count for k in range(3))
            joints, weight = skin(centre[1])
            mid = self.mesh.vertex(centre,(0,1 if end else -1,0),((x0+x1)/2,y0+.003 if end else y1-.003),joints,weight)
            for j in range(count):
                a = start+i*(count+1)+j
                self.mesh.indices.extend((mid,a,a+1) if end else (mid,a+1,a))

    def panel(self, rows, columns, island, skin, surface):
        """A lined, curved cut-cloth panel, with both faces visible in the engine."""
        cells = max(2, round(columns*(1,.8,.55,.36)[self.lod]))
        rows = max(2, round(rows*(1,.8,.55,.36)[self.lod]))
        x0,y0,x1,y1 = self.islands[island]
        for reverse in (False,True):
            start = len(self.mesh.positions)
            for i in range(rows):
                v = i/(rows-1)
                for j in range(cells+1):
                    u = j/cells
                    x,y,z = surface(u,v)
                    joints, weight = skin(y)
                    self.mesh.vertex((x,y,z), (0,0,1 if reverse else -1),
                        (x0+.002+u*(x1-x0-.004),y0+.002+v*(y1-y0-.004)),joints,weight)
            for i in range(rows-1):
                for j in range(cells):
                    a = start+i*(cells+1)+j
                    b = a+cells+1
                    face = (a,b,b+1,a,b+1,a+1)
                    self.mesh.indices.extend(reversed(face) if reverse else face)


def at(profile, x=0, z=0):
    return [(y,x,z,rx,rz) for y,rx,rz in profile]


def face(p):
    def planes(a, v, point):
        x,y,z = point
        front = max(0,cos(a))
        def oval(cx,cy,wx,wy):
            return exp(-((x-cx)/wx)**2-((y-cy)/wy)**2)
        nose = .040*oval(0,1.622,.020,.021)+.021*oval(0,1.645,.014,.045)
        cheeks = .014*oval(.047 if x>0 else -.047,1.635,.023,.025)
        socket = -.013*oval(.035 if x>0 else -.035,1.664,.022,.014)
        lips = .009*oval(0,1.582,.035,.013)
        return x,y,z + front*(nose + cheeks + socket + lips)
    p.loft(at([(1.425,.064,.059),(1.478,.047,.050),(1.524,.043,.051),
               (1.556,.053,.059)]),8,"neck",hinge(10,11,1.52,.04),caps=(False,False))
    p.loft([
        (1.528,0,.027,.030,.041),(1.548,0,.013,.058,.065),
        (1.579,0,.005,.072,.077),(1.606,0,.003,.081,.077),
        (1.621,0,.003,.085,.079),(1.646,0,.002,.089,.084),
        (1.663,0,0,.088,.084),(1.678,0,-.003,.087,.091),
        (1.716,0,-.008,.091,.093),(1.755,0,-.011,.084,.084),
        (1.786,0,-.013,.046,.057)],20,"face",fixed(11),planes)
    for s in (-1,1):
        p.loft([(1.604,s*.082,-.010,.008,.010),(1.619,s*.089,-.009,.012,.016),
                (1.646,s*.090,-.013,.012,.018),(1.660,s*.085,-.014,.007,.012)],
               6,"ear",fixed(11),caps=(False,False))


def hair(p):
    def hairline(a,v,pos):
        x,y,z = pos
        front = max(0,cos(a))
        return x,y + v**2*(.094*front**.7 + .021*sin(2*a)*front),z
    p.loft([(1.620,0,-.007,.099,.104),(1.678,0,-.009,.103,.103),
            (1.722,0,-.011,.099,.099),(1.758,0,-.017,.090,.090),
            (1.786,0,-.020,.067,.074),(1.805,.004,-.019,.027,.034)],
           16,"hair",fixed(11),hairline,caps=(False,True))
    # Tied, tapered braid with offset plaits and long temple pieces.
    def plait(a,v,pos):
        x,y,z = pos
        r=.005*sin(3*a+v*7*pi)
        return x+r*sin(a),y,z+r*cos(a)
    p.loft([(1.343,.065,-.098,.013,.012),(1.38,.057,-.108,.022,.021),
            (1.401,.053,-.111,.014,.016),(1.454,.041,-.132,.030,.029),
            (1.520,.021,-.137,.041,.035),(1.578,0,-.122,.049,.047),
            (1.645,0,-.10,.049,.043),(1.69,0,-.091,.037,.036)],8,"lock",fixed(11),plait,caps=(True,False))
    for s in (-1,1):
        p.loft([(1.552,s*.076,.028,.006,.005),(1.596,s*.081,.028,.012,.012),
                (1.661,s*.084,.025,.018,.017),(1.716,s*.075,.026,.015,.019)],
               5,"lock",fixed(11),caps=(True,False))


def headgear(p,style):
    if style=="sentinel":
        def rim(a,v,pt):
            x,y,z=pt
            return x,y+v**2*(.070*max(0,cos(a))-.018*sin(a)**2),z
        p.loft(at([(1.612,.101,.095),(1.634,.105,.100),(1.708,.106,.108),
                   (1.753,.095,.098),(1.791,.065,.068),(1.813,.025,.029)],z=-.013),
               18,"crown",fixed(11),rim)
        # A swept silver central comb.
        p.loft([(1.759,0,-.026,.020,.10),(1.800,0,-.038,.024,.103),
                (1.840,0,-.063,.012,.096),(1.865,0,-.089,.004,.049)],8,"trim",fixed(11))
        for s in (-1,1):
            p.loft([(1.566,s*.076,.014,.009,.013),(1.600,s*.083,.017,.017,.032),
                    (1.664,s*.091,.014,.014,.043)],7,"fall",fixed(11))
    elif style=="pathfinder":
        # Cowl hem recedes from the eyes and drops around nape and ears.
        def opening(a,v,pt):
            x,y,z=pt
            front=max(0,cos(a))
            return x,y+.192*v**2*front**.70,z+.028*v*front
        p.loft([(1.511,0,-.021,.113,.108),(1.557,0,-.022,.115,.109),
                (1.636,0,-.026,.113,.115),(1.709,0,-.033,.114,.120),
                (1.765,0,-.048,.101,.120),(1.80,0,-.077,.062,.096),
                (1.831,0,-.114,.019,.041)],18,"crown",fixed(11),opening,caps=(False,True))
        p.loft(at([(1.438,.101,.090),(1.458,.130,.107),(1.492,.119,.113),
                   (1.526,.088,.081)],z=-.014),12,"fall",fixed(10))
    else:
        def diadem(a,v,pt):
            x,y,z=pt
            return x,y+.042*v*max(0,cos(a))-.02*v*max(0,cos(3*a)),z
        p.loft(at([(1.665,.097,.096),(1.699,.101,.100),(1.754,.097,.097),
                   (1.800,.082,.077),(1.848,.059,.056),(1.874,.038,.037)],z=-.012),
               16,"crown",fixed(11),diadem)
        for s in (-1,1):
            p.loft([(1.384,s*.102,-.039,.023,.016),(1.433,s*.112,-.051,.041,.024),
                    (1.546,s*.086,-.055,.036,.029),(1.672,s*.080,-.046,.032,.043),
                    (1.730,s*.070,-.048,.024,.037)],8,"fall",fixed(11))


def torso(p,style):
    upper = hinge(8,9,1.19,.13)
    waist = .128 if style!="sentinel" else .146
    chest = .178 if style!="sentinel" else .195
    def tailoring(a,v,pt):
        x,y,z=pt
        fullness = exp(-((abs(x)-.076)/.052)**2-((y-1.283)/.055)**2)
        z += .030*fullness*max(0,cos(a))
        z -= .009*exp(-(x/.023)**2-((y-1.265)/.068)**2)*max(0,cos(a))
        return x,y,z
    p.loft([(.953,0,-.007,.175,.119),(.975,0,-.005,.166,.113),
            (1.002,0,-.003,.146,.100),(1.044,0,0,waist,.092),
            (1.112,0,0,.135,.098),(1.192,0,.002,.160,.115),
            (1.268,0,.004,chest,.129),(1.328,0,0,.181,.119),
            (1.377,0,-.002,.205,.105),(1.418,0,0,.159,.085),
            (1.450,0,0,.067,.061)],16,"bodice",upper,tailoring,caps=(False,False))
    for s,shoulder,elbow,hand in [(1,12,13,14),(-1,15,16,17)]:
        def arm(y, hand=hand, elbow=elbow, shoulder=shoulder):
            if y < 1.065: return hinge(hand,elbow,.964,.049)(y)
            collar = 18 if shoulder == 12 else 21
            roll, fold = collar+1, collar+2
            if y < 1.135:
                return hinge(elbow, fold, 1.10, .035)(y)
            if y < 1.28:
                return hinge(fold, roll, 1.181, .046)(y)
            return hinge(roll, collar, 1.365, .067)(y)
        cuff = .070 if style=="vigil" else .036
        arm_rows=[(.912,s*.334,.003,cuff,.040),
                (1.035,s*.314,.003,.051,.047),(1.11,s*.295,-.004,.047,.049),
                (1.155,s*.288,-.006,.049,.055),(1.223,s*.264,0,.059,.060),
                (1.302,s*.247,0,.066,.073),(1.355,s*.212,-.001,.078,.082),
                (1.392,s*.195,-.002,.069,.071),(1.417,s*.154,0,.038,.055)]
        if style=="sentinel" or (style=="pathfinder" and s==1):
            arm_rows=arm_rows[:5]+arm_rows[-1:]
        p.loft(arm_rows,10,"sleeve",arm,caps=(True,False))
        if style=="sentinel" or (style=="pathfinder" and s==1):
            scale = 1 if style=="sentinel" else .86
            p.loft([(1.249,s*.275,0,.068*scale,.071),(1.267,s*.281,0,.085*scale,.087),
                    (1.370,s*.253,-.002,.112*scale,.106),
                    (1.398,s*.240,-.002,.119*scale,.111),(1.444,s*.225,-.008,.079,.080),
                    (1.467,s*.212,-.015,.035,.043)],9,"accent",fixed(shoulder),caps=(False,True))
    if style=="pathfinder":
        def cape(u,v):
            width=.234+.046*v
            return (u-.5)*2*width+.025*v,1.431-v*(.54+.20*u+.06*sin(pi*u)), -.055-.10*sin(pi*u)-.085*v+.025*sin(5*pi*u)*v
        p.panel(4,6,"mantle",upper,cape)
    elif style=="vigil":
        def collar(a,v,pt):
            x,y,z=pt
            return x,y+.074*(1-v)*(1-cos(a))/2,z
        p.loft(at([(1.385,.191,.107),(1.411,.18,.105),(1.450,.109,.082),
                   (1.481,.095,.080)]),12,"accent",fixed(9),collar)
    elif style=="base":
        # A belt purse breaks the symmetry of the riding tunic.
        p.loft([(.860,-.164,.064,.032,.019),(.879,-.169,.066,.048,.030),
                (.941,-.160,.059,.047,.027),(.963,-.147,.055,.031,.016)],
               7,"accent",fixed(1))



def legs(p,style):
    for s,t,k,a in [(1,2,3,4),(-1,5,6,7)]:
        def leg(y):
            if y<.42: return hinge(a,k,.23,.11)(y)
            return hinge(k,t,.55,.085)(y)
        p.loft([(.251,s*.110,-.012,.047,.048),(.298,s*.116,-.016,.054,.059),(.369,s*.114,-.022,.065,.073),
                (.447,s*.107,-.005,.051,.054),(.505,s*.105,.016,.057,.060),
                (.559,s*.103,.006,.060,.067),(.661,s*.103,-.005,.084,.089),
                (.852,s*.092,-.014,.099,.114)],10,"leg",leg,caps=(False,False))
    def hem(a,v,pt):
        x,y,z=pt
        ripple=sin(8*a+.7)*v*.010
        if style=="vigil":
            y += .17*v**2*max(0,cos(a))**7
        elif style=="sentinel":
            y += .067*v**2*max(0,cos(2*a))**4
        elif style=="pathfinder":
            y += v**2*(.042*sin(a)-.032*cos(2*a))
        else: y += .016*v**2*cos(4*a)
        return x+ripple*sin(a),y,z+ripple*cos(a)
    bottom = {"base":.78,"sentinel":.71,"pathfinder":.73,"vigil":.295}[style]
    width = {"base":.201,"sentinel":.229,"pathfinder":.218,"vigil":.246}[style]
    first = len(p.mesh.positions)
    p.loft([(bottom,0,-.010,width+.012,.158),(bottom+.036,0,-.013,width+.010,.157),
            ((bottom+.93)/2,0,-.012,max(width,.214),.160),(.873,0,-.012,.211,.151),
            (.922,0,-.008,.190,.136),(.978,0,-.006,.156,.105)],15,"skirt",fixed(1),hem,caps=(False,False))
    # Let the two sides follow their respective thighs below the belt in moving poses.
    for i in range(first,len(p.mesh.positions)):
        x,y,_=p.mesh.positions[i]
        thigh=2 if x>=0 else 5
        factor=clamp((.91-y)/.27)*(.38+.48*clamp(abs(x)/.15))
        p.mesh.joints[i]=(1,thigh,0,0)
        p.mesh.weights[i]=(1-factor,factor,0,0)



def hands(p,style):
    for s,joint in ((1,14),(-1,17)):
        def turn(a,v,pt):
            x,y,z=pt
            angle=.67*s*clamp((.94-y)/.081)
            dx=x-s*.340
            return s*.340+dx*cos(angle)+z*sin(angle),y,z*cos(angle)-dx*sin(angle)
        def hand(profile,sides,island):
            p.loft([(y,s*x,z,rx,rz) for y,x,z,rx,rz in profile],sides,island,
                   fixed(joint),turn,caps=(True,False))
        hand([(.843,.345,.011,.022,.037),(.858,.344,.010,.026,.040),
              (.891,.341,.004,.028,.035),(.913,.336,0,.024,.026),
              (.935,.332,0,.025,.024)],8,"palm")
        # Four knuckles follow an arc from index to little finger. Tips curl inward.
        for i,(z,length) in enumerate(((.038,.055),(.016,.063),(-.006,.057),(-.026,.043))):
            y=.855-.004*(i==1)
            hand([(y-length,.329,z+.010,.004,.006),(y-.022,.348,z+.003,.011,.009),(y,.347,z,.012,.011)],
                 5,"finger")
        hand([(.842,.317,.049,.008,.008),(.856,.312,.049,.010,.010),
              (.875,.319,.038,.013,.014),(.890,.330,.027,.015,.016)],6,"finger")



def boots(p,style):
    for s,joint in ((1,4),(-1,7)):
        def boot(profile,sides,island,caps=(True,True)):
            p.loft([(y,s*x,z,rx,rz) for y,x,z,rx,rz in profile],sides,island,
                   hinge(joint,joint-1,.245,.09),caps=caps)
        # Use the same footprint at the welt and the upper so the two pieces meet heel to toe.
        def footprint(a,v,pt):
            x,y,z = pt
            rounding=(abs(sin(a))+.02)**(-.23)
            x=s*.109+(x-s*.109)*rounding*(1+.09*cos(a)-.13*max(0,-cos(a)))
            return x,y,z
        def last(a,v,pt):
            x,y,z=footprint(a,v,pt)
            return x,y-.024*sin(pi*v)*cos(a),z
        def shoe(rows,island,deform,caps):
            p.loft([(y,s*.109,z,w,d) for y,z,w,d in rows],11,island,
                   fixed(joint),deform,caps=caps)
        shoe([(.012,.070,.057,.124),(.023,.072,.063,.132),(.041,.072,.063,.132)],
             "welt",footprint,(True,False))
        shoe([(.041,.072,.063,.132),(.065,.067,.061,.127),(.086,.054,.055,.111),
              (.113,.024,.046,.080),(.151,-.004,.041,.053)],
             "toe",last,(False,False))
        h={"base":.34,"pathfinder":.405,"sentinel":.459,"vigil":.31}[style]
        boot([(.109,.106,.001,.047,.061),(.148,.107,-.007,.043,.053),
              (.244,.111,-.017,.052,.056),
              (h-.044,.114,-.020,.066,.073),(h-.018,.114,-.019,.070,.074),
              (h,.114,-.017,.067,.072)],8,"boot",caps=(False,True))


def geometry(slot,lod,style):
    p=Pattern(slot,lod)
    if slot=="head": face(p)
    elif slot=="hair": hair(p)
    elif slot=="helmet": headgear(p,style)
    elif slot=="upper": torso(p,style)
    elif slot=="lower": legs(p,style)
    elif slot=="hands": hands(p,style)
    elif slot=="feet": boots(p,style)
    return p.mesh
