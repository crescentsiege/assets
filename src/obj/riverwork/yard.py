"""Small working-yard fittings, textured from the village and ferry atlases."""
from pathlib import Path
import sys
from math import cos, sin, pi

SRC = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SRC/"sedge"), str(SRC/"reach")]
from fittings import spar, Shipyard, OAK, BRONZE, ROPE, IRON, PAINT
from shapes import PACKAGE, ATLAS, Surface, export, WOOD, CLOTH, PLASTER, WINDOW, ROOF


def trestle(m, wood, height, width):
    for x in (-width/2, width/2):
        for z in (-.39, .39):
            spar(m, (x, -.09, z), (x, height, 0), .065, wood, 6)
    spar(m, (-width/2-.13, height, 0), (width/2+.13, height, 0), .073, wood)


def drying_horse(m):
    trestle(m, WOOD, 1.65, 2.9)
    for i, (x, bottom) in enumerate(((-1.29, .54), (-.54, .34), (.24, .66), (.95, .42))):
        width = .62 if i < 3 else .43
        for side in (1,-1):
            for j in range(5):
                def edge(k, height):
                    u = k / 5
                    ripple = sin(u*2.5*pi + i*.8)
                    return (x+u*width, height + (.035*ripple if height==bottom else 0),
                            side*(.082 + (.12+.05*ripple if height==bottom else 0)))
                pts = [edge(j,bottom),edge(j+1,bottom),edge(j+1,1.70),edge(j,1.70)]
                m.simple_face(pts[::side], CLOTH if i%3!=1 else PLASTER)
    yield
    for x in (-1.45,1.45):
        spar(m,(x,.30,-.29),(x,.30,.29),.046,WOOD,6)
        spar(m,(x*.68,1.61,0),(x,.94,.15),.039,WOOD,6)
    yield


def basket_group(m):
    for x,z,r,h in ((-.43,.04,.39,.66),(.27,.18,.32,.48),(.28,-.34,.23,.42)):
        m.loft([(0,x,z,r*.68,r*.72),(.13,x,z,r*.79,r*.85),(h-.07,x,z,r,r*.95),
                (h,x,z,r*1.04,r),(h-.05,x,z,r*.89,r*.88)],12,WOOD)
        m.box(x,h-.08,z,r*1.25,.10,r*.97,CLOTH)
    yield
    for x,z,r,h in ((-.43,.04,.39,.66),(.27,.18,.32,.48)):
        for k in range(8):
            t,u=k*pi/8,(k+1)*pi/8
            spar(m,(x+r*.88*cos(t),h+.36*sin(t),z),(x+r*.88*cos(u),h+.36*sin(u),z),.027,WOOD,5)
    yield


def line_horse(m):
    trestle(m, OAK, 1.82, 3.3)
    for row in range(2):
        def point(j):
            t=j/12
            return (-1.57+t*3.14,1.71-.63*row-(.31+.10*row)*sin(pi*t), .14+row*.09)
        for j in range(12):
            spar(m,point(j),point(j+1),.026,ROPE,5)
        for j in (2,5,8,11):
            x,y,z=point(j)
            m.loft([(y-.13,x,z,.035,.035),(y-.065,x,z,.094,.084),(y+.05,x,z,.095,.086),
                    (y+.11,x,z,.04,.038)],8,PAINT if row else BRONZE)
    yield
    for j in (2,6,10):
        x,y,z=point(j)
        spar(m,(x,y,z),(x+.04,y-.23,z+.02),.014,ROPE,5)
        m.loft([(y-.33,x+.04,z,.035,.025),(y-.27,x+.04,z,.061,.045),
                (y-.22,x+.04,z,.031,.025)],7,IRON)
    yield


def quay_lamp(m):
    m.loft([(-.15,0,0,.24,.24),(.34,0,0,.22,.22),(.39,0,0,.13,.13),(2.14,0,0,.10,.10)],8,WOOD)
    m.loft([(2.05,0,0,.14,.14),(2.19,0,0,.24,.24),(2.25,0,0,.21,.21)],6,ROOF)
    m.loft([(2.25,0,0,.175,.175),(2.64,0,0,.219,.219)],6,WINDOW)
    m.loft([(2.64,0,0,.30,.30),(2.70,0,0,.30,.30),(2.88,0,0,.065,.065)],6,ROOF)
    yield
    for j in range(6):
        angle=j*pi/3
        spar(m,(.175*cos(angle),2.25,.175*sin(angle)),(.22*cos(angle),2.64,.22*sin(angle)),.023,WOOD,5)
    m.loft([(1.38,0,0,.131,.131),(1.53,0,0,.129,.129)],8,PLASTER)
    yield


def build(zone):
    group = "green-yard" if zone == "bellwater" else "landing-yard"
    (PACKAGE/"obj/blocking"/group).mkdir(exist_ok=True,parents=True)
    fittings = [(drying_horse,"dye-horse",3.2,1.73,.82),
                (basket_group,"linen-hampers",1.66,.77,1.02)] if zone=="bellwater" else [
                    (line_horse,"sounding-lines",3.57,1.91,.83),(quay_lamp,"tide-lamp",.47,2.88,.47)]
    for painter,name,w,h,d in fittings:
        mesh,tex=Surface(),ATLAS
        if painter==line_horse:
            mesh,tex=Shipyard(),"obj/blocking/sedge/shipwright.ktx2"
        def hull(m):
            m.box(0,-.07,0,w,h,d,WOOD)
        export(group,name,painter,hull,tex,mesh,always_lods=True)


if __name__=="__main__":
    build(sys.argv[1])
