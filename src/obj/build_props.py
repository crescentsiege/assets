"""Build five Lunar Accord roadside props."""
from math import atan2, cos, pi, sin
import struct
from PIL import Image
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from assetlib import Glb, Mesh, PACKAGE, material

OUT = PACKAGE / "obj"
STONE, WOOD, SILVER, CLOTH, EMBER, PLAQUE = range(6)


def band(section):
    return (section + .035) / 6, (section + .965) / 6


def box(mesh, low, high, section):
    def point(x, y, z):
        return tuple((low[i], high[i])[value] for i, value in enumerate((x, y, z)))

    faces = (
        ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
        ((0, 0, -1), ((1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0))),
        ((1, 0, 0), ((1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1))),
        ((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))),
        ((0, 1, 0), ((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0))),
        ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
    )
    left, right = band(section)
    for normal, corners in faces:
        a = len(mesh.positions)
        for corner, uv in zip(corners, ((left, 1), (right, 1), (right, 0), (left, 0))):
            mesh.vertex(point(*corner), normal, uv)
        mesh.indices.extend((a, a+1, a+2, a, a+2, a+3))


def torus(mesh, centre, radius, thickness, section, sides=12, tube=4):
    """Cast a ring lying in the XY plane, with a square or bevelled cross section."""
    start=len(mesh.positions)
    left,right=band(section)
    for i in range(sides+1):
        a=2*pi*i/sides
        for j in range(tube+1):
            b=2*pi*j/tube
            nx,ny,nz=cos(a)*cos(b),sin(a)*cos(b),sin(b)
            mesh.vertex((centre[0]+radius*cos(a)+thickness*nx,
                         centre[1]+radius*sin(a)+thickness*ny,centre[2]+thickness*nz),
                        (nx,ny,nz),(left+(right-left)*i/sides,j/tube))
    for i in range(sides):
        for j in range(tube):
            a=start+i*(tube+1)+j
            b=a+tube+1
            mesh.indices.extend((a,b,b+1,a,b+1,a+1))


def rock(mesh, x, y, z, w, h, d, seed, section=STONE):
    """Tilt and chip individual ledges while retaining a stackable bearing face."""
    start=len(mesh.positions)
    mesh.rings([(y,x,z,w*.65,d*.63),(y+h*.20,x,z,w*.94,d*.91),
                (y+h*.57,x+.03*w,z,w,d),(y+h*.83,x-.04*w,z,w*.92,d*.88),
                (y+h,x+.06*w,z-.03*d,w*.64,d*.58)],9,band(section))
    for i in range(start,len(mesh.positions)):
        px,py,pz=mesh.positions[i]
        angle=atan2(px-x,pz-z)
        irregular=1+.13*sin(3*angle+seed)+.077*cos(5*angle-seed)
        mesh.positions[i]=(x+(px-x)*irregular,py+.10*h*sin(2*angle+seed),z+(pz-z)*irregular)


def cairn(mesh):
    for i,(y,x,z,w,h,d) in enumerate(((0,0,0,.58,.25,.41),(.22,-.07,.02,.43,.25,.34),
            (.44,.039,-.036,.34,.24,.25),(.64,-.04,0,.24,.19,.19),(.81,-.01,.02,.15,.16,.13))):
        rock(mesh,x,y,z,w,h,d,i+.62)
    yield
    for i in range(7):
        a=i*2*pi/7
        rock(mesh,.48*cos(a),.002,.34*sin(a),.10,.085+.014*(i%3),.08,i+2)
        yield
    # Bound votive hoop and a loop of cloth knotted below the top stone.
    torus(mesh,(-.03,.719,.164),.084,.012,SILVER)
    box(mesh,(-.074,.526,.166),(-.038,.680,.180),CLOTH)
    yield


def lid(mesh,x0,x1,radius,section):
    start=len(mesh.positions)
    left,right=band(section)
    for x in (x0,x1):
        for i in range(9):
            a=pi*i/8
            mesh.vertex((x,.45+.205*(radius/.30)*sin(a),radius*cos(a)),(0,sin(a),cos(a)),
                        (left+(right-left)*(x==x1),i/8))
    for i in range(8):
        a=start+i
        mesh.indices.extend((a,a+9,a+10,a,a+10,a+1))
    for end,sign in ((0,-1),(1,1)):
        row=start+9*end
        centre=mesh.vertex(((x0,x1)[end],.45,0),(sign,0,0),((left+right)/2,.50))
        for i in range(8):
            tri=(centre,row+i,row+i+1)
            mesh.indices.extend(tri if not end else reversed(tri))


def chest(mesh):
    box(mesh,(-.505,.06,-.29),(.505,.46,.29),WOOD)
    lid(mesh,-.515,.515,.301,WOOD)
    yield
    for x in (-.40,.34):
        box(mesh,(x,.05,-.302),(x+.056,.45,.302),SILVER)
        lid(mesh,x,x+.056,.312,SILVER)
        yield
    for x in (-.45,.35):
        for z in (-.26,.17):
            box(mesh,(x,.004,z),(x+.10,.085,z+.09),SILVER)
    box(mesh,(-.51,.077,-.302),(.51,.114,.302),SILVER)
    box(mesh,(-.084,.358,.29),(.084,.504,.315),SILVER)
    torus(mesh,(0,.358,.326),.052,.013,SILVER)
    yield
    for x in (-.373,.366):
        for y in (.16,.38):
            mesh.rings([(y,x,.307,.015,.008),(y+.022,x,.311,.014,.010)],6,band(SILVER))
    yield


def marker(mesh):
    rock(mesh,0,0,0,.30,.19,.22,3)
    mesh.rings([(.14,0,0,.183,.153),(.23,0,0,.164,.144),(.63,-.015,.006,.129,.115),
                (.95,.015,.012,.159,.127),(1.13,.018,.014,.204,.133),
                (1.28,.019,.016,.174,.103),(1.40,.061,.002,.082,.074),
                (1.45,.071,-.005,.019,.038)],8,band(STONE))
    yield
    box(mesh,(-.13,.82,.120),(.16,1.15,.151),PLAQUE)
    for y,rx in ((.29,.173),(.76,.155)):
        mesh.rings([(y,0,0,rx,.132),(y+.025,0,0,rx+.013,.14),
                    (y+.05,0,0,rx,.134)],8,band(SILVER))
    yield
    torus(mesh,(.02,1.33,.025),.082,.015,SILVER)
    yield


def banner(mesh):
    rock(mesh,0,0,0,.23,.17,.19,4)
    mesh.rings([(.11,0,0,.061,.058),(.23,0,0,.049,.046),(1.78,0,0,.036,.036),
                (2.12,0,0,.043,.043)],9,band(WOOD))
    box(mesh,(-.56,1.977,-.015),(.56,2.042,.059),SILVER)
    for side in (1,-1):
        start=len(mesh.positions)
        lo,hi=band(CLOTH)
        for row in range(10):
            for col in range(13):
                u,v=col/12,row/9
                split=.23*abs(sin(2*pi*u))
                x=(u-.5)*.94+.12*v*v
                y=1.963-v*(1.25+split)
                z=.066+(.035+.095*v)*sin(3*pi*u+2*v)+side*.002
                mesh.vertex((x,y,z),(0,0,side),(lo+u*(hi-lo),v))
        for row in range(9):
            for col in range(12):
                a=start+row*13+col
                tri=(a,a+13,a+14,a,a+14,a+1)
                mesh.indices.extend(tri if side==1 else reversed(tri))
    yield
    for x in (-.39,-.19,0,.19,.39):
        torus(mesh,(x,1.978,.045),.038,.008,SILVER,8)
        yield
    torus(mesh,(0,2.184,0),.099,.021,SILVER)
    for x in (-.578,.578):
        mesh.rings([(1.972,x,0,.025,.025),(2.016,x,0,.045,.045),
                    (2.073,x,0,.012,.012)],7,band(SILVER))
    yield


def brazier(mesh):
    rock(mesh,0,0,0,.425,.13,.408,1)
    mesh.rings([(.09,0,0,.31,.31),(.16,0,0,.33,.33),(.21,0,0,.20,.20),
                (.49,0,0,.13,.13),(.65,0,0,.22,.22)],10,band(STONE))
    mesh.rings([(.56,0,0,.16,.16),(.67,0,0,.23,.23),(.81,0,0,.35,.35),
                (.905,0,0,.43,.43),(.952,0,0,.42,.42)],14,band(SILVER))
    # The lip surrounds a visibly recessed bed of individually heaped coals.
    mesh.rings([(.952,0,0,.381,.381),(.96,0,0,.380,.380)],14,band(EMBER))
    yield
    for i in range(7):
        a=i*2*pi/7
        rock(mesh,.226*cos(a),.959,.226*sin(a),.115,.079+.022*(i%3),.096,i,EMBER)
        yield
    rock(mesh,0,.96,0,.205,.142,.17,3,EMBER)
    for i in range(4):
        a=2*pi*i/4
        mesh.rings([(.15,.29*cos(a),.29*sin(a),.045,.045),
                    (.38,.21*cos(a),.21*sin(a),.035,.035),
                    (.63,.23*cos(a),.23*sin(a),.029,.029),
                    (.85,.37*cos(a),.37*sin(a),.042,.042)],6,band(SILVER))
    yield


def progressive(glb, levels):
    steps=[]
    distances=[]
    for vertices,indices in levels[1:]:
        previous_vertices,previous_indices=levels[len(steps)]
        steps.append((indices-previous_indices,vertices-previous_vertices,0,0,0,0))
    for i,(vertices,_) in enumerate(reversed(levels)):
        bits=struct.unpack("<I",struct.pack("<f",26+i*12))[0]
        distances.extend((bits,vertices))
    return {"min_vertices":levels[0][0],"min_indices":levels[0][1],
            "steps":glb.accessor(((word,) for row in steps for word in row),"SCALAR",5125),
            "lod":glb.accessor(((word,) for word in distances),"SCALAR",5125)}


def build(name, geometry, collision=None):
    group = "blocking" if collision else "decor"
    mesh = Mesh()
    levels = [(len(mesh.positions),len(mesh.indices)) for _ in geometry(mesh)]
    for i,(u,v) in enumerate(mesh.uv):
        section=min(5,int(u*6))
        mesh.uv[i]=((section%3+u*6-section)/3,(section//3+.012+.976*v)/2)
    glb = Glb()
    material(glb, f"obj/{group}/roadside.ktx2")
    glb.doc["extensionsUsed"].append("CS_shape")
    shape = {}
    nodes = [{"extensions": {"CS_shape": shape}, "children": [1]}, {"mesh": 0}]
    meshes = [{"primitives": [mesh.primitive(glb)]}]
    if len(mesh.indices)>900:
        meshes[0]["primitives"][0]["extensions"]={"CS_progressive_mesh":progressive(glb,levels)}
        glb.doc["extensionsUsed"].append("CS_progressive_mesh")
    if collision:
        shell = Mesh()
        box(shell, *collision, STONE)
        shape["collision"] = 2
        nodes.append({"mesh": 1})
        meshes.append({"primitives": [shell.primitive(glb, collision=True)]})
        glb.doc["extensionsUsed"].append("CS_collision")
    glb.doc.update(nodes=nodes, meshes=meshes, scenes=[{"nodes": [0]}], scene=0)
    glb.write(OUT / group / (name + ".glb"))


if __name__ == "__main__":
    build("crossroads-cairn", cairn, ((-.5, 0, -.41), (.5, .96, .41)))
    build("supply-chest", chest, ((-.53, 0, -.31), (.53, .65, .31)))
    build("moonway-marker", marker)
    build("accord-road-banner", banner)
    build("waystation-brazier", brazier, ((-.40, 0, -.40), (.40, 1.08, .40)))
    for group in ("blocking", "decor"):
        image=Image.open(Path(__file__).with_name("study.png")).convert("RGB")
        image.resize((1024,1024),Image.Resampling.LANCZOS).save(OUT/group/"roadside.png")
