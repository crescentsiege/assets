"""Bellwater's residents. Cut working clothes and bind job tools to the working hand."""
from dataclasses import dataclass, replace
from math import pi, sin
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"chr/starter"))
from tailor import BODIES, PACKAGE, RIG, Workshop, assemble, bake, layout, pose, resolutions, write_motion, write_part
from assetlib import Glb, material
from assetlib import lod_thresholds
from build_body import hierarchy, skin
from sculpt import fixed
from pigments import colour, grain

@dataclass(frozen=True)
class Resident:
    name: str
    base: str
    budget: int
    cloth: tuple
    trim: tuple
    hair: tuple
    job: str
    apron: float

RESIDENTS={
    "merchant":Resident("Pella Reed","human_f",1300,(72,100,95),(203,146,71),(82,59,45),"fold_cloth",.70),
    "guard":Resident("Corren Vale","solar_human_m",2100,(96,66,49),(181,133,71),(70,49,40),"salute",.79),
    "smith":Resident("Lera Flint","solar_beast_f",1650,(78,54,44),(162,109,67),(83,54,38),"strike_anvil",.60),
    "healer":Resident("Anet Moss","lunar_elf_f",1250,(130,148,113),(219,205,152),(151,144,119),"bind_dressing",.72),
    "quest-giver":Resident("Surveyor Dain","lunar_elf_m",1500,(86,100,124),(184,151,107),(100,84,67),"point_ridge",.76),
    "banker":Resident("Oris Till","lunar_human_m",1300,(64,65,82),(175,140,69),(112,105,91),"seal_deposit",.56),
}

def working_clothes(w,key,person):
    w.slot="upper"
    def tool(name,points,joint,sides=12):
        w.tube(points,sides,name,fixed(joint),1.8)
    # Front bib follows the torso. Corners hang freely over the two front thighs.
    levels=np.array([person.apron,.88,1.01,1.10,1.25,1.36])
    widths=np.array([.159,.169,.147,.140,.099,.073])
    if key=="banker": widths[:2]=.105
    if key=="guard": widths*=1.12
    plane=[]
    for y,width in zip(levels,widths):
        row=[]
        for u in np.linspace(-1,1,11):
            depth=np.interp(y,[.55,.84,1.03,1.15,1.36],[.14,.155,.145,.139,.157])
            row.append((u*width,y+.012*u*u,depth-.037*u*u+.006*np.cos(4*pi*u)))
        plane.append(row)
    w.patch(np.array(plane),"apron",fixed(8),closed=False,detail=1.9)
    if key=="merchant":
        tool("bolt",[(.31,.92,.055,.052,.043),(.32,.92,.080,.057,.047),(.37,.92,.315,.054,.045)],14)
        tool("pouch",[(.167,.85,.02,.043,.033),(.167,.90,.03,.065,.05),(.162,.97,.02,.038,.032)],1)
    elif key=="guard":
        tool("shield",[(.34,.69,.09,.032,.015),(.34,.79,.09,.15,.030),(.34,1.08,.09,.155,.037),(.34,1.14,.09,.105,.024)],14)
        tool("gorget",[(0,1.30,.005,.197,.128),(0,1.40,0,.159,.101),(0,1.48,0,.086,.080)],9)
    elif key=="smith":
        tool("handle",[(-.33,.91,-.105,.021,.018),(-.33,.90,.22,.018,.019)],17)
        tool("iron",[(-.33,.85,.205,.061,.039),(-.33,.91,.204,.070,.050),(-.33,.982,.201,.054,.038)],17,8)
        tool("cuff",[(.332,.87,.008,.062,.056),(.314,1.02,.006,.073,.061)],13)
    elif key=="healer":
        tool("pouch",[(-.165,.84,.015,.068,.042),(-.165,.94,.015,.079,.052),(-.15,1.01,.015,.047,.031)],1)
        for side in (-1,1):
            tool("linen",[(side*.308,1.025,.003,.064,.067),(side*.27,1.23,.005,.082,.074)],13 if side>0 else 16)
        tool("bandage",[(.33,.91,.05,.035,.036),(.33,.91,.15,.035,.036)],14)
    elif key=="quest-giver":
        tool("scroll",[(-.195,1.02,-.113,.047,.050),(-.18,1.04,-.12,.045,.046),(.169,1.42,-.117,.046,.046),(.184,1.44,-.115,.05,.05)],9)
        tool("pouch",[(.157,.884,.018,.06,.04),(.156,.975,.018,.062,.037)],1)
    else:
        for i in range(3):
            x=.075+.028*i
            tool("key",[(x,.855+.02*i,.162,.011,.009),(x,.94,.154,.010,.007),(x,.973,.151,.020,.014)],1,8)
        tool("seal",[(-.335,.907,.10,.021,.024),(-.335,.91,.133,.037,.032)],17)

def paint(person,body,p,s,t,rest,xyz,n):
    mat=p.material
    x,y,z=np.moveaxis(rest,-1,0)
    clothes={"bodice","sleeve","skirt","skirtside","sash","apron","linen","mantle","sashfall"}
    finishes={"bolt":person.trim,"pouch":(99,66,44),"shield":(123,95,60),"gorget":(126,132,128),
              "handle":(117,73,44),"iron":(82,84,86),"cuff":(92,62,43),"linen":person.trim,
              "bandage":(208,198,161),"scroll":(192,172,124),"key":(175,132,65),"seal":(144,86,50)}
    if mat not in clothes|finishes.keys():
        return colour(body,p,s,t,rest,xyz,n)
    base=np.array(finishes.get(mat,person.cloth),dtype=float)
    edge=np.minimum(s,1-s)
    braid=(edge<.035)|(t<.055)|(t>.965)
    if mat in {"apron","bolt","shield","scroll","linen"}:
        dye=np.where(braid[...,None],np.array(person.trim),base)
    else:dye=base
    sheen=.88+.12*n[...,1]+.07*n[...,2]+.16*grain("boot",xyz,n)+.055*np.cos(18*pi*s)
    if mat=="apron":
        sheen+=.045*np.sin(3.4*x+39*y)*np.sin(37*x-2*y)
    return dye*sheen[...,None]

# Left and right arm rests (shoulder and elbow pitch), the open hand
# used to give directions, and the habitual turn of the head.
POSTURES = {
    "fold_cloth":   ((-.29, -.94, -.22, -.64), -1, .13),
    "salute":       ((-.13, -.35, -.06, -.18), -1, -.21),
    "strike_anvil": ((-.12, -.52, -.17, -.28),  1, .19),
    "bind_dressing":((-.43, -.83, -.39, -.92),  1, -.08),
    "point_ridge":  ((-.31,-1.07, -.12, -.36), -1, .23),
    "seal_deposit": ((-.27, -.84, -.37, -.80), -1, -.16),
    "read_gauge":   ((-.27, -.54, -.10, -.29),  1, .16),
}
PAUSES = ("scan", "settle")
REPLIES = ("listen", "explain", "welcome")


def conversation(person, action, t):
    """Keep both boots planted. All the loops meet at the same rest pose."""
    rest, side, glance = POSTURES[person.job]
    wave = sin(2*pi*t)
    beat = sin(pi*t)**2
    second = beat*sin(4*pi*t)
    hand = 12 if side == 1 else 15
    pitch, bend = rest[:2] if side == 1 else rest[2:]
    joint = {
        9: (.031*wave, glance*.26*beat),
        11: (-.026*wave, glance*beat),
        12: (rest[0]+.036*wave, -.15, .054),
        13: (rest[1]-.061*wave, 0, -.06),
        15: (rest[2]-.032*wave, .13, -.054),
        16: (rest[3]-.045*wave, 0, .06),
    }
    if action == "scan":
        # Turn towards the street, then bring the eyes back first.
        turn = side*beat*sin(2*pi*t+.45)
        joint[9] = (.022*wave, .39*turn, -.025*wave)
        joint[11] = (-.12*beat, .66*turn-.16*side*beat)
    elif action == "settle":
        joint[9] = (.11*beat, -.19*side*beat, .074*side*beat)
        joint[11] = (.28*beat, .31*side*beat)
        joint[hand+1] = (bend-.51*beat, .13*wave, side*(-.06-.18*beat))
    elif action == "listen":
        joint[9] = (.14*beat, .03*wave)
        joint[11] = (.21*second-.05*beat, -.12*side*beat, .17*side*beat)
    elif action in ("talk", "explain", "welcome"):
        if action == "explain":
            # A low outward sweep traces a route across the field.
            reach, curl, turn = 1.27, .22, .41+.46*wave
        elif action == "welcome":
            reach, curl, turn = .74, 1.34, .49
            joint[9] = (.16*beat, -.13*side*beat)
        else:
            reach, curl, turn = .52, 1.04+.32*second, .17
        joint[hand] = (pitch-(reach+pitch)*beat, side*((-.15 if side > 0 else -.13)+turn*beat),
                       side*(.054+.23*beat))
        joint[hand+1] = (bend-(curl+bend)*beat, 0, side*(-.06-.16*second))
        joint[hand+2] = (.12*second, -.32*side*beat, .33*side*beat)
        joint[11] = (.15*second, .19*side*beat)
    return joint, 0.


def job_motion(person,action,t,stance):
    joints,dy=pose(action,t,None)
    if action==person.job:
        lift=sin(pi*t)**2
        beat=sin(2*pi*t)*lift
        targets={"fold_cloth":(-.80,-1.04,-.88,-1.04),"salute":(-.12,-.24,-1.59,-1.46),
                 "strike_anvil":(-.31,-.75,-1.14-1.04*sin(2*pi*t),-.88+.62*sin(2*pi*t)),
                 "bind_dressing":(-.81,-.85,-.61,-1.22),"point_ridge":(-.17,-.32,-1.66,-.08),
                 "seal_deposit":(-.61,-1.07,-.73+.32*sin(2*pi*t),-1.04)}
        for j,pitch in zip((12,13,15,16),targets[action]):
            joints[j]=(pitch*lift,((-.30 if j==12 else .33 if j==15 else 0)*lift))
        joints[11]=(.15*lift,-.18*beat)
        joints[9]=(.11*lift,.13*beat)
    return joints,dy

def part_layout(patches):
    if patches[-1].material != "shield-grip":
        return layout(patches)
    # Keep the shield painting at full resolution. Fit the narrow grip
    # into the unused strip below it, with three pixels of bleed per side.
    rects = layout(patches[:-1])
    x, y, width, height = 190, 458, 116, 42
    for u, v, a, b, _ in rects.values():
        assert u+a+6 <= x or v+b+6 <= y or u >= x+width+6 or v >= y+height+6
    rects[len(patches)-1, 0] = (x, y, width, height, 1)
    return rects


def write_pick_part(dest, prefix, rig, slots, resolution):
    """CHR-050 uses the same posed head, clothes and limbs as the displayed resident."""
    glb = Glb()
    primitives = []
    for patches in slots.values():
        mesh = assemble(patches, part_layout(patches), resolution)
        primitives.append(mesh.primitive(glb, skinned=True))
    nodes = hierarchy(rig)
    nodes.append({"name": "lod0", "mesh": 0, "skin": 0})
    glb.doc.update(nodes=nodes, meshes=[{"primitives": primitives}],
                   scenes=[{"nodes": [0, len(rig)]}], scene=0)
    skin(glb, rig)
    # CHR-022 also requires a material on invisible pick geometry.
    material(glb, f"{prefix}/upper.ktx2")
    glb.write(dest / "pick.part.glb")


def outfit(p, key, finish):
    """Cut the resident's clothes on their fitted skeleton."""
    body=replace(BODIES[p.base],hair_colour=p.hair)
    if finish: body=finish.fit(key,body)
    w=Workshop(body)
    # Fingers and separate locks merge into the mitten and hair mass at distance.
    for group in w.slots.values():
        for patch in group:
            if patch.material in {"finger","strand","plait","toe","strap","accent"}:
                patch.limit=min(1,patch.limit)
    for group in w.slots.values():
        # Preserve a continuous silhouette in every exported slot at long range.
        max(group,key=lambda patch:patch.width*patch.height).limit=3
    if finish: finish.dress(w,key)
    else: working_clothes(w,key,p)
    rig=tuple((name,parent,tuple(body.bind(pos,arm=i>=12))) for i,(name,parent,pos) in enumerate(RIG))
    return body, w, rig


def build(key,finish=None,*,motion=job_motion):
    p=RESIDENTS[key]
    body,w,rig=outfit(p,key,finish)
    dest=PACKAGE/"npc"/key
    dest.mkdir(parents=True,exist_ok=True)
    from functools import partial
    # Allocate the grip separately to preserve both bends at every distance
    # without changing the tessellation of the guard or the shield.
    upper = w.slots["upper"]
    grip = upper[-1] if upper[-1].material == "shield-grip" else None
    clothes = dict(w.slots, upper=upper[:-1]) if grip else w.slots
    budgets = [int(p.budget*f) for f in (1, .60, .30, .13)]
    if finish and key == "merchant":
        # Allocate the roll separately. Preserve the face and apron cuts
        # by reserving the old roll's share of the budget at each distance.
        clothes = dict(w.slots, upper=[p for p in upper if p.material not in {"spindle", "bolt"}])
        budgets = [n-cost for n,cost in zip(budgets, (30, 18, 18, 0))]
    floors = [{} for _ in budgets]
    if finish and key == "quest-giver":
        # Keep the field roll round, with the same angular cuts as before.
        chart = upper[-1]
        for floor, sides in zip(floors, (6, 4, 3, 3)):
            floor[id(chart)] = 1, sides
        fingers = [p for p in w.slots["hands"] if p.material == "finger" and p.xyz[0,0,0] > 0]
        for finger, bends in zip(fingers, (2, 2, 2, 1, 2), strict=True):
            floors[0][id(finger)] = bends, 3
    levels = [resolutions(clothes, max(1,lod), n, patch_minimums=floors[lod])
              for lod,n in enumerate(budgets)]
    if grip:
        for level, cuts in zip(levels, ((7,12), (5,9), (3,7), (3,3))):
            level[id(grip)] = cuts
    if finish and key in {"smith", "merchant"}:
        side = 1 if key == "merchant" else -1
        # Keep the bent knuckles at both distances that show fingers.
        # A single span cuts straight across the wooden handle.
        for patch in w.slots["hands"] + upper:
            if patch.material == "palm" and side*patch.xyz[0,0,0] > 0:
                levels[0][id(patch)] = 4, 6
                levels[1][id(patch)] = 3, 6
            elif patch.material == "hammer-shaft":
                levels[0][id(patch)] = 2, 8
                levels[1][id(patch)] = 2, 6
            elif patch.material in {"spindle", "bolt"}:
                for level, sides in zip(levels, (10, 7, 5, 3)):
                    level[id(patch)] = 1, sides
        for digit in w.slots["hands"]:
            if digit.material == "finger" and side*digit.xyz[0,0,0] > 0:
                for level in levels[:2]:
                    level[id(digit)] = digit.nrow, 4
    if finish and key == "quest-giver":
        # Leave room for the keeper’s mantle and bell as well as
        # the scout’s map. Keep the thumb round at both near levels.
        palm, = [p for p in w.slots["hands"] if p.material == "palm" and p.xyz[0,0,0] > 0]
        for level in levels[:2]:
            level[id(palm)] = 2, 5
            for finger, sides in zip(fingers, (3, 4, 3, 3, 4), strict=True):
                level[id(finger)] = finger.nrow, sides
    if finish and key=="merchant":
        # The four-sided cap cut through the temples at a distance.
        # Keep six sides around the brow without simplifying the face.
        band, = (p for p in w.slots["hair"] if p.material=="kerchief" and p.xyz[...,1].min()>1.5)
        for level in levels:
            rows, sides = level[id(band)]
            level[id(band)] = rows, max(sides,6)
    prefix="npc/"+key
    for slot,patches in w.slots.items():
        rects=part_layout(patches)
        write_part(dest/f"{slot}.part.glb",f"{prefix}/{slot}.ktx2",rig,lambda lod:assemble(patches,rects,levels[lod]))
        bake(dest/f"{slot}.png",body,patches,rects,painter=partial(finish.paint if finish else paint,p))
    import tomllib
    skeleton=tomllib.loads((PACKAGE/"chr"/body.path/"base.cschr").read_text())["skeleton"]
    if finish:
        skel=Glb();skel.doc.update(nodes=hierarchy(rig),scenes=[{"nodes":[0]}],scene=0)
        skin(skel,rig);skel.write(dest/"resident.skel.glb")
        skeleton=prefix+"/resident.skel.glb"
    write_pick_part(dest, prefix, rig, w.slots, levels[2])
    (dest/"resident.cschr").write_text(f'skeleton = "{skeleton}"\ntimeline = "{prefix}/base.timeline.glb"\nclips = "{prefix}/base.csclips"\ncollision = "{prefix}/pick.part.glb"\n\n[lod]\nthresholds = {lod_thresholds(skeleton)}\n\n[parts]\n'+''.join(f'{s} = "{prefix}/{s}.part.glb"\n' for s in w.slots))
    actions=[("idle",60),("walk",30),("turn",30),("talk",40),(p.job,42),("hit",18),("die",44),
             ("run",24),("attack",32)]
    def sample(a,t,stance):
        if a in ("idle", "talk"):
            return conversation(p, stance or a, t)
        if a=="turn":
            joints,dy=pose("walk",t,None)
            joints[0]=(0,.74*(3*t*t-2*t**3))
            return joints,dy
        return motion(p,a,t,stance)
    clips = [(a, a, n, None) for a, n in actions]
    # Alternate takes reuse the base action for loop and event timing.
    clips.extend((name, "idle", n, name) for name, n in zip(PAUSES, (102, 83)))
    clips.extend((name, "talk", n, name) for name, n in zip(REPLIES, (49, 63, 54)))
    write_motion(dest, rig, clips, sample, starter=True)

if __name__=="__main__":build(sys.argv[1])
