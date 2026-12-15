"""Bellwater's pruned orchard trees, wet-bank thickets and high, exposed firs."""
from math import sin, cos, pi
from forest import crown
from shapes import BARK, LEAF, NEEDLE, export

# Each tree is drawn in local metres. Trunk height, displacement at the fork,
# then the spread, rise and direction of each arm with its own crown profile.
# (X, Z, height of crown centre, radius, depth from top to underside).
BEECH = {
    "gate-pollard": (3.5, -.15, [(-1,0,4.6,1.22,2),(.2,-.9,5,1.18,2),(.8,.9,4.5,1.35,2.5)]),
    "storm-hook": (5,.38, [(-.3,0,5.8,1.3,2),(1.9,.1,6.6,1.5,2),(3,-.3,6.8,1,1.45),(.8,1,5,1.3,2)]),
    "orchard-dome": (3.1,0, [(0,0,5.7,2.2,3.4),(-1.6,.1,4.2,1.65,2.3),(1.4,.3,4.6,1.6,2.7),(0,-1.8,4.3,1.8,2)]),
    "lyre-beech": (4,0, [(-1.65,0,7.8,1.4,3.3),(1.65,0,7.6,1.25,3.6),(-1.3,.9,5.6,1.4,2),(1.4,-1.2,6,1,2.1)]),
    "nest-fork": (4.6,-.32, [(-1,.3,7,1.6,2.6),(1.6,.8,5.7,1.7,2.5),(-.1,-1,8.5,1.6,2.4)]),
    "gale-table": (5.2,.48, [(-1.5,0,6,1.9,2.1),(.1,-1.3,6.3,2,1.7),(2.2,.3,6.15,2.2,1.9),(.2,1.5,6,1.8,1.6)]),
    "hearth-crook": (3.8,-.55, [(-2,-.4,5,1.6,2.1),(-.8,.8,6.6,1.3,2.7),(.6,.2,7.4,1.6,3.3),(.9,-1,4.2,1.1,2)]),
    "needle-beech": (5.6,0, [(0,0,8.8,1.4,4.6),(.5,.6,6,1.5,2.8),(-1,-.1,6.4,1,2.6)]),
    "woodland-stair": (3.7,.1, [(-1.6,.4,4.6,1.3,1.9),(-.3,-1,5.8,1.6,2.4),(.7,.9,7,1.3,2.5),(1.6,-.1,8.5,1.3,2.9)]),
    "bell-elm": (4,-.18, [(0,0,7.6,2.2,3),(-1.6,-.2,5.8,1.5,4.4),(1.6,-.3,5.5,1.4,4.6),(.2,1.6,5.9,1.5,3.8)]),
    "split-hedge": (2.6,.2, [(-1.9,.4,4,1.2,2.1),(-1,-.8,3.6,1.4,2),(.8,-.3,5.2,1.5,2.6),(1.7,.4,3.8,1.35,1.8)]),
    "riverside-fan": (4.1,-.1, [(-2.5,0,5.8,1.4,2),(-1,.15,7.2,1.7,2.7),(.9,-.4,7.8,1.5,2.4),(2.1,.6,6.9,1.5,2.2)]),
    "candle-elm": (6.1,-.13, [(-.6,0,9,1.9,4),(1.1,-.2,7.4,1.35,3.3),(-1,.9,6.5,1,2.1),(.7,.4,4.7,1,1.9)]),
    "brook-bow": (3.3,.5, [(1.4,-.8,5.4,1.75,2.4),(2.7,.1,4.8,1.7,2.5),(2,1.4,4.3,1.3,2),(-.5,.2,4.3,1.45,2)]),
    "high-parasol": (6.5,.28, [(0,0,8.1,2.7,2.3),(-2,0,7.1,1.6,2),(.4,1.5,7.3,1.9,2),(2,-.3,7.4,1.7,1.6)]),
    "old-court": (4.7,-.22, [(0,0,8.4,2.4,3.6),(-1.6,.7,7.1,2,2.8),(1.8,-.1,6.4,1.8,3.8),(-.6,-1.6,6,2,3),(0,1.7,5.2,1.6,2.3),(-2,0,4.4,1.4,1.8)]),
}

# (tip height, sideways sweep, first skirt, radii from lowest to highest).
# A second leader forks out of the first trunk above the walkable space.
FIR = {
    "ridge-spire": [(10,.1,3,[1.45,1.5,1.3,1.05,.9,.62])],
    "cold-wind": [(7.6,-1.55,2.7,[1.55,1.4,1.1,.63])],
    "forked-silver": [(9,.87,2.3,[1.8,1.4,1.1,.74]),(7,-1.36,4,[1.1,.65])],
    "brush-skirt": [(5.6,.1,.75,[2.2,1.8,1.35,.95,.64])],
    "high-saddle": [(9,-1.2,4.8,[1.43,.9,.67]),(8.8,1.12,4.6,[1.34,.72])],
    "cloud-brush": [(8.2,.2,5,[1.64,1.75,.92])],
    "gorge-fir": [(8.1,-.42,1.9,[1.2,1.8,1.5,1.1,.6]),(5.1,1.3,2.6,[1,.66])],
    "rain-cape": [(7.9,0,.85,[2.32,2.02,1.74,1.45,1.04,.82,.51])],
    "pruned-fir": [(6.6,.2,3.5,[1.02,1.44,1.04])],
    "windbreak": [(6.2,-.2,1.4,[1.64,1.05,.63]),(5,1.12,2.3,[.96,.6]),(5.4,-1.2,2.8,[.97,.49])],
    "burnt-tip": [(7.8,-.44,2.1,[1.85,1.42,1.36,1.02,1.1])],
    "bell-fir": [(9,.9,1.3,[1.95,1.35,1.11,.99,.81,.54])],
    "slender-peak": [(8.6,0,1.5,[.82,1.05,.94,.89,.83,.76,.65,.48])],
    "west-sail": [(7,1.35,2,[1.5,1.22,.97,.83]),(5.8,.1,3.4,[.92,.53])],
}

# Distinct arrangements of shoots, from clipped mats to open hazel fans.
COPSE = {
    "low-hazel": [(-.65,0,.73,.75,.91),(.47,.1,.88,.87,1.12),(.1,-.54,.65,.64,.81)],
    "spear-holly": [(0,0,1.45,.62,1.85),(.54,.26,.79,.5,1),(-.31,-.42,1,.54,1)],
    "spindle": [(-.47,.04,1.23,.53,1.5),(.54,-.1,1.67,.49,1.82)],
    "hedge-arch": [(-1.1,0,.7,.54,.87),(-.48,0,1,.68,1),(.45,0,.97,.59,.88),(1,.3,.59,.56,.71)],
    "rainberry": [(-.8,0,.61,.68,.76),(.1,0,1.12,.91,1.35),(.83,0,.87,.58,.88),(.15,-.7,.58,.73,.63)],
    "moss-pad": [(0,0,.56,.98,.82),(.82,.34,.43,.69,.57),(-.4,-.82,.47,.6,.6)],
    "catkin": [(-.63,.71,1.17,.36,1.1),(-.37,0,1.7,.41,1.3),(.6,.13,1.37,.47,1.2),(.25,-.67,.78,.55,1)],
    "blown-hazel": [(-1.1,-.42,1.15,.79,.83),(-.48,.34,1.44,.89,1.13),(.43,0,.92,.64,.77)],
    "spring-shoot": [(0,.12,1.72,.7,1.4),(.61,-.1,.74,.57,.74)],
    "ground-ivy": [(-1,0,.46,.87,.57),(0,-.52,.55,.71,.65),(.86,0,.52,.92,.53),(-.05,.65,.4,.66,.54)],
    "elder-cup": [(-.82,0,1.35,.7,1.24),(.57,.44,1.26,.73,1.3),(.37,-.48,1.48,.53,1.5),(0,0,.62,.77,.74)],
    "river-thorn": [(-.86,0,1.54,.42,1.25),(-.28,0,1.28,.6,1.53),(.41,-.38,.93,.63,.99),(1,0,.55,.62,.71)],
}


def broadleaf(m, design, shrub=False):
    h, lean, arms = design
    if not shrub:
        m.loft([(-.4,0,0,.53,.48),(.35,0,0,.38,.32),(2,0,0,.31,.29),
                (h,lean,0,.21,.18),(h+.5,lean,0,.14,.12)], 9, BARK)
    for k, (x,z,y,w,d) in enumerate(arms):
        base = -.21 if shrub else min(h-.12, y-1.4)
        offset = lean * max(0, (base-2)/(h-2))
        radius = .075 if shrub else .18
        m.loft([(base,offset,0,radius,radius),
                (base+.45*(y-base),.51*x+.49*offset,.44*z,.74*radius,.71*radius),
                (y,x,z,.024,.02)], 6, BARK)
        crown(m,x,y,z,w,d,.86*w,LEAF,k+.6)
    yield
    for k in range(5):
        a = k*2*pi/5
        r = .28 if shrub else .57
        m.loft([(-.17,r*cos(a),r*sin(a),.46*r,.38*r),
                (.14,.62*r*cos(a),.62*r*sin(a),.37*r,.32*r),
                (.98*r,0,0,.22*r,.19*r)], 6, BARK)
    yield


def evergreen(m, design):
    skirts = []
    for i,(tip,sweep,start,widths) in enumerate(design):
        foot = 2 if i else -.38
        r = .16 if i else .32
        m.loft([(foot,0,0,r,r),(max(foot+.08,2),0,0,r*.69,r*.7),
                (tip,sweep,0,.04,.04)],8,BARK)
        step = (tip-start)/(len(widths)+.63)
        for k,w in enumerate(widths):
            y = start+step*k
            x = sweep*max(0,(y-2)/(tip-2))
            drift = (sweep-x)*step*1.63/(tip-y)
            m.loft([(y,x,0,.54*w,.5*w),(y+.16,x,0,w,.94*w),
                    (y+.71*step,x+drift*.44,0,.73*w,.66*w),
                    (y+1.63*step,x+drift,0,.04,.04)],10,NEEDLE)
            skirts.append((x,y,w))
    yield
    for i,(x,y,w) in enumerate(skirts):
        for a in (i*2.4,i*2.4+2.8):
            crown(m,x+.72*w*cos(a),y+.23,.68*w*sin(a),.5*w,.78,.45*w,NEEDLE,a)
    yield


def build():
    from canopy import ATLAS, SEED, SNAGS, Tree, dead, pigments, tree
    pigments()
    for family, paint, radius, height in (
        (BEECH, broadleaf, .38, 5), (FIR, evergreen, .28, 4),
        (COPSE, lambda m, arms: broadleaf(m,(0,0,arms),True), .24, .8),
        (SNAGS, dead, .32, 3),
    ):
        for index,(name,design) in enumerate(family.items()):
            lean = (.084,-.194,.128,-.061,.15)[index%5] if family in (BEECH,FIR) else 0
            def hull(m):
                top = height if family!=SNAGS else design[0]
                shift = lean*(top-.52) if family!=SNAGS else design[1]
                m.loft([(-.30,0,0,radius,radius),(top,shift,0,.66*radius,.66*radius)],8,BARK)
            def draw(m):
                if family==COPSE:
                    yield from paint(m,design)
                else:
                    yield from tree(m,paint,design,SEED+index,lean,rounded=True)
            export("woodlot",name,draw,hull,ATLAS,Tree())


if __name__ == "__main__":
    build()
