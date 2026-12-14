"""Build one modular starter body and the shared rig's original stance library."""
from functools import partial
from math import pi, sin
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent.parent / "human_f"))
from build_body import ACTIONS, STANCES, RIG, SLOTS, Glb, PACKAGE, hierarchy, skin, pose, write_part, write_motion
from assetlib import Mesh, material
from assetlib import lod_thresholds
from proportions import BODIES
from pigments import bake
from anatomy import Workshop
from surfaces import assemble, layout, resolutions

HUMANOID = "lunar_human_m"
BEAST = "solar_beast_f"
ELF = "lunar_elf_f"
CONTEXT = {"idle","stance_idle","walk","walk_back","run","guard","attack","attack_moving","skill"}


# Frames per cycle and ground speed at the stock movement multiplier.
GAIT = {"walk": (28, 1.5), "walk_back": (28, -1.5), "run": (16, 4.5),
        "attack_moving": (32, 1.5)}

def clips():
    for action,length in ACTIONS.items():
        yield action, action, GAIT.get(action, (length, 0))[0], None
    for stance in STANCES:
        extra = {"shoot"} if stance=="bow" else {"cast_start","cast_release"} if stance in {"mace","staff"} else set()
        for action,length in ACTIONS.items():
            if stance=="one_handed" or action in CONTEXT | extra:
                yield f"{action}_{stance}", action, GAIT.get(action, (length, 0))[0], stance


def greeting(joints, action, t):
    # Match the relaxed stance at either end. Lead with the shoulder,
    # then bend the forearm and let the open hand follow a little later.
    def lift(delay):
        u = max(0., min(1., (t-delay)/(1-2*delay)))
        ramp = min(1., u/.30, (1-u)/.30)
        return ramp*ramp*(3-2*ramp)

    if action == "emote":
        up, curl, hand = lift(0), lift(.05), lift(.095)
        sweep = sin(2*pi*(1.92*t-.68))*hand
        joints.update({
            9: (-.045*up, -.13*up, -.057*up),
            11: (.11*up*sin(2*pi*(t-.17)), .13*up),
            12: (.21-1.64*up, -.11+.53*up, .05+.31*up),
            13: (-.85-.66*curl, .14*curl, -.34+.16*curl+.40*sweep),
            14: (.36-.26*hand, -.19-.23*hand, .11+.22*sweep),
            15: (.075+.11*up, .065, -.008-.05*up),
            16: (-.36-.19*up, 0, .07),
            17: (.17, .12, -.035),
        })
    else:
        # A small open-handed explanation with a second, softer beat.
        beat = sin(pi*t)**2
        accent = beat*sin(4*pi*t)
        joints.update({
            9: (.064*beat, .18*beat, .024*accent),
            11: (.14*accent, -.18*beat),
            12: (.21-.26*beat, -.11, .05+.055*accent),
            13: (-.85-.42*beat, 0, -.34),
            14: (.36+.12*accent, -.19, .11),
            15: (.075-.61*beat, .065-.29*beat, -.008-.17*beat),
            16: (-.36-.91*beat+.22*accent, .27*beat, .07),
            17: (.17+.19*beat, .12+.39*beat, -.035-.51*beat),
        })


def motion(action, t, stance, stride_scale=1.0):
    travel = None
    if action in GAIT:
        frames, speed = GAIT[action]
        travel = frames / 30 * speed / stride_scale
    joints,height = pose(action, t, stance, travel)
    if action in ("emote", "talk") and not stance:
        greeting(joints, action, t)
    if action=="idle" and not stance:
        # Rest one forearm nearer the belt. Let the wrists and elbows
        # follow the shoulder lift a few frames later in the breath.
        lift = sin(2*pi*t)
        follow = sin(2*pi*(t-.08))
        settle = sin(2*pi*(t-.16))
        joints.update({
            12: (.21+.046*lift, -.11, .05+.018*lift),
            13: (-.85-.075*follow, 0, -.34),
            14: (.36+.046*settle, -.19, .11),
            15: (.075-.028*lift, .065, -.008-.016*lift),
            16: (-.36+.057*follow, 0, .07),
            17: (.17-.035*settle, .12, -.035),
        })
    if not stance or stance=="one_handed":
        return joints,height
    ls,le,rs,re = STANCES[stance]
    wave,arc = sin(2*pi*t),sin(pi*t)
    if action in {"walk","walk_back","run","attack_moving"}:
        joints[12]=(ls+.10*wave,-.13)
        joints[13]=(le-.06*wave,0)
    attack = action in {"attack","attack_moving","skill"}
    if attack or (stance=="bow" and action=="shoot"):
        wind = sin(pi*min(t/.40,1)/2)*(1-min(1,max(0,(t-.4)/.19)))
        drive = sin(pi*min(1,max(0,(t-.39)/.61)))
        # Each tuple is a shoulder pitch/yaw and elbow pitch for each arm.
        if stance=="bow":
            left=(ls-.12*wind,.45-.22*wind,le+.10*wind)
            right=(rs-.19*wind+.28*drive,-.45*wind+.52*drive,re-.51*wind+.70*drive)
        elif stance=="two_handed":
            left=(ls-1.08*wind+.19*drive,-.38-.50*wind+.64*drive,le-.39*wind+.59*drive)
            right=(rs-1.13*wind+.12*drive,.41-.51*wind+.76*drive,re-.49*wind+.69*drive)
        elif stance=="dagger":
            left=(ls-1.08*wind,-.18+.54*wind,le+.75*wind)
            right=(rs-1.32*drive,.26-.71*drive,re+.91*drive)
        elif stance=="staff":
            left=(ls+.38*wind-.38*drive,-.27+.27*drive,le-.49*wind+.42*drive)
            right=(rs+.10*wind-1.14*drive,.40-.45*drive,re-.96*wind+.51*drive)
        elif stance=="mace":
            left=(ls-.27*wind,-.20+.16*drive,le-.32*wind)
            right=(rs-1.65*wind-.35*drive,.29+.33*wind-.56*drive,re-.52*wind+.81*drive)
        else:
            left=(ls-.35*drive,-.30-.37*drive,le+.54*drive)
            right=(rs-.65*wind-.73*drive,.22+.38*wind-.52*drive,re-.25*wind+.62*drive)
        for shoulder,elbow,(pitch,yaw,bend) in ((12,13,left),(15,16,right)):
            joints[shoulder]=(pitch,yaw)
            joints[elbow]=(bend,0)
        joints[9]=(.11*drive,-.38*wind+.42*drive)
    elif action=="guard" and stance=="shield":
        joints[12]=(ls-.52*arc,-.22-.57*arc)
        joints[13]=(le-.35*arc,0)
    elif action.startswith("cast_"):
        joints[9]=(.10*arc,.24*arc)
        joints[17]=(-.20*arc,.30*arc)
    return joints,height


def descriptor(key, owner, skeleton):
    lines=[f'skeleton = "{skeleton}"',f'timeline = "chr/{owner}/base.timeline.glb"',
           f'clips = "chr/{owner}/base.csclips"',"","[layers]","lower = { first = 1, last = 7 }",
           "upper = { first = 8, last = 23 }","","[lod]",f'thresholds = {lod_thresholds(skeleton)}',"","[parts]"]
    lines += [f'{slot} = "chr/{key}/{slot}.part.glb"' for slot in SLOTS]
    return "\n".join(lines)+"\n"


def bind_rig(body):
    return tuple((name,parent,tuple(body.bind(position,arm=i>=12)))
                 for i,(name,parent,position) in enumerate(RIG))


def player_pick(body, rig, slots, resolution, base):
    # Keep character picking on the shared skeleton when the visible outfit changes.
    # Use a fixed simplification for ray queries so visual detail changes leave picking stable.
    hull = Mesh()
    for patches in slots.values():
        part = assemble(patches, layout(patches), resolution)
        first = len(hull.positions)
        hull.indices.extend(first + index for index in part.indices)
        for field in ("positions", "normals", "uv", "joints", "weights"):
            getattr(hull, field).extend(getattr(part, field))
    glb = Glb()
    nodes = hierarchy(rig)
    nodes.append({"name": "lod0", "mesh": 0, "skin": 0})
    glb.doc.update(nodes=nodes, meshes=[{"primitives": [hull.primitive(glb, skinned=True)]}],
                   scenes=[{"nodes": [0, len(rig)]}], scene=0)
    skin(glb, rig)
    material(glb, f"chr/{body.path}/upper.ktx2")
    folder = PACKAGE / "chr" / body.path
    glb.write(folder / "pick.part.glb")
    (folder / "player.cschr").write_text(f'collision = "chr/{body.path}/pick.part.glb"\n' + base)


def body_levels(slots):
    # A single strip from the neck to the waist cuts off both shoulders.
    # Keep rings at the widest sections and at the elbow and knee bends.
    far={"face":(4,6),"horn":(2,3),"nosepad":(2,4),
         "bodice":(4,6),"mantle":(2,6),"sleeve":(3,4),"skirt":(2,6),
         "denim":(3,4),"linen":(3,4),"sash":(1,5)}
    # Keep existing middle-distance detail in the hair, boots and hands
    # when adding rows to the larger surfaces.
    middle=resolutions(slots,2)
    bends={**far,"bodice":(5,8),"sleeve":(4,5),
           "denim":(4,5),"linen":(4,5),"skirt":(3,8)}
    for panels in slots.values():
        for p in panels:
            if id(p) in middle and p.material in bends:
                r,c=middle[id(p)]
                rows,cols=bends[p.material]
                middle[id(p)]=[max(r,min(rows,p.nrow)),max(c,min(cols,p.ncol))]
    # A long open lock needs the ridge between the hairline and the tip.
    locks={id(p):(2,2) for p in slots["hair"] if not p.closed}
    # Let the wide vamp carry the foot at the last distance. Separate
    # toe tips and the little finger can disappear at this scale.
    distant=slots.copy()
    distant["feet"]=[p for p in slots["feet"] if p.material!="toehide"]
    digits=[p for p in slots["hands"] if p.material=="finger"]
    dropped={id(p) for p in digits[4::5]}
    distant["hands"]=[p for p in slots["hands"] if id(p) not in dropped]
    far.update({"toe":(2,3),"foot":(2,4),"boot":(2,3),"shin":(2,3)})
    return [resolutions(slots,0),resolutions(slots,1),middle,
            resolutions(distant,3,480,minimums=far,patch_minimums=locks)]


def build(key):
    body=BODIES[key]
    owner=BEAST if body.beast else ELF if body.elf else HUMANOID
    rig=bind_rig(body)
    folder=PACKAGE/"chr"/body.path
    folder.mkdir(parents=True,exist_ok=True)
    if body.key=="solar_human_m":
        skeleton=f"chr/{HUMANOID}/starter.skel.glb"
    elif not (body.male or body.elf or body.beast):
        skeleton="chr/human_f/human.skel.glb"
    else:
        filename="beast.skel.glb" if key==BEAST else "starter.skel.glb"
        skeleton=f"chr/{body.path}/{filename}"
        glb=Glb()
        glb.doc.update(nodes=hierarchy(rig),scenes=[{"nodes":[0]}],scene=0)
        skin(glb,rig)
        glb.write(PACKAGE/skeleton)
    if key==owner:
        write_motion(folder, rig, clips(), partial(motion, stride_scale=body.stride), body.stride, starter=True)
    slots=Workshop(body).slots
    levels=body_levels(slots)
    for slot,patches in slots.items():
        rects=layout(patches)
        write_part(folder/f"{slot}.part.glb",f"chr/{body.path}/{slot}.ktx2",rig,
                   lambda lod:assemble(patches,rects,levels[lod]))
        bake(folder/f"{slot}.png",body,patches,rects)
    base = descriptor(body.path,owner,skeleton)
    (folder/"base.cschr").write_text(base)
    player_pick(body, rig, slots, resolutions(slots,3), base)


if __name__=="__main__":
    build(sys.argv[1])
