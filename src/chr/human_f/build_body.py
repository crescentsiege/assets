"""Build the Lunar Accord human woman's body, painted clothing, and first clips."""
from math import acos, atan2, cos, hypot, pi, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from assetlib import Glb, Mesh, PACKAGE, material
from assetlib import lod_thresholds
from sculpt import geometry
from diffuse import bake

BODY = "chr/human_f"
OUT = PACKAGE / BODY
# Depth-first joint order: rooted lower mask followed by the upper mask.
RIG = (
    ("root", None, (0, 0, 0)), ("hips", 0, (0, .93, 0)),
    ("thigh_l", 1, (.105, .93, 0)), ("knee_l", 2, (.106, .51, .018)),
    ("ankle_l", 3, (.107, .13, 0)), ("thigh_r", 1, (-.105, .93, 0)),
    ("knee_r", 5, (-.106, .51, .018)), ("ankle_r", 6, (-.107, .13, 0)),
    ("spine", 0, (0, 1.02, 0)), ("chest", 8, (0, 1.25, 0)),
    ("neck", 9, (0, 1.47, 0)), ("head", 10, (0, 1.56, 0)),
    ("shoulder_l", 9, (.215, 1.38, 0)), ("elbow_l", 12, (.292, 1.13, 0)),
    ("hand_l", 13, (.334, .92, 0)), ("shoulder_r", 9, (-.215, 1.38, 0)),
    ("elbow_r", 15, (-.292, 1.13, 0)), ("hand_r", 16, (-.334, .92, 0)),
    # A second set of chest children drives the soft sleeve. The hand
    # chains keep their exact attachment points and range of motion.
    ("clavicle_l", 9, (.207, 1.38, 0)), ("upper_arm_roll_l", 9, (.215, 1.38, 0)),
    ("elbow_fold_l", 19, (.292, 1.13, 0)),
    ("clavicle_r", 9, (-.207, 1.38, 0)), ("upper_arm_roll_r", 9, (-.215, 1.38, 0)),
    ("elbow_fold_r", 22, (-.292, 1.13, 0)),
)
SLOTS = ("upper", "lower", "head", "hair", "hands", "feet")


def hierarchy(rig=RIG):
    nodes = []
    for name, parent, position in rig:
        origin = rig[parent][2] if parent is not None else (0, 0, 0)
        node = {"name": name, "translation": [x - y for x, y in zip(position, origin)]}
        if parent is not None:
            nodes[parent].setdefault("children", []).append(len(nodes))
        nodes.append(node)
    return nodes


def skin(glb, rig=RIG):
    matrices = [(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -x, -y, -z, 1)
                for _, _, (x, y, z) in rig]
    glb.doc["skins"] = [{"joints": list(range(len(rig))), "skeleton": 0,
                         "inverseBindMatrices": glb.accessor(matrices, "MAT4")}]


def part(slot, style):
    sub = "" if style == "base" else f"{style}/"
    stem = f"{sub}{slot}"
    write_part(OUT / f"{stem}.part.glb", f"{BODY}/{stem}.ktx2", RIG,
               lambda lod: geometry(slot, lod, style))
    bake(OUT / f"{stem}.png", slot, style)


def write_part(path, texture, rig, sculpt_lod, *, two_sided=False):
    glb = Glb()
    nodes = hierarchy(rig)
    meshes = []
    for lod in range(4):
        mesh = sculpt_lod(lod)
        meshes.append({"primitives": [mesh.primitive(glb, skinned=True)]})
        nodes.append({"name": f"lod{lod}", "mesh": lod, "skin": 0})
    glb.doc.update(nodes=nodes, meshes=meshes,
                   scenes=[{"nodes": [0, *range(len(rig), len(nodes))]}], scene=0)
    skin(glb,rig)
    material(glb, texture)
    if two_sided:
        glb.doc["materials"][0]["extensions"]["CS_material"]["two_sided"] = True
    glb.write(path)


def descriptor(style="base", plug=None):
    slots = {slot: f"{BODY}/{slot}.part.glb" for slot in SLOTS}
    if style != "base":
        for slot in ("upper", "lower", "hands", "feet"):
            slots[slot] = f"{BODY}/{style}/{slot}.part.glb"
        del slots["hair"]
        slots["helmet"] = f"{BODY}/{style}/helmet.part.glb"
    lines = [
        f'skeleton = "{BODY}/human.skel.glb"', f'timeline = "{BODY}/base.timeline.glb"',
        f'clips = "{BODY}/base.csclips"', "", "[layers]",
        "lower = { first = 1, last = 7 }", "upper = { first = 8, last = 23 }",
        "", "[lod]", f'thresholds = {lod_thresholds(BODY + "/human.skel.glb")}', "", "[parts]",
        *(f'{slot} = "{path}"' for slot, path in slots.items()),
    ]
    if plug:
        lines.extend(("", "[plugs]", f'right = "{plug}"'))
    return "\n".join(lines) + "\n"


ACTIONS = {
    "idle": 60, "walk": 32, "run": 24, "walk_back": 36, "hit": 20, "guard": 30,
    "die": 48, "sit_down": 32, "sitting": 30, "stand_up": 32, "attack": 32,
    "attack_moving": 32, "cast_start": 30, "cast_release": 24, "shoot": 30,
    "stance_idle": 48, "emote": 45, "talk": 36, "skill": 38,
}
STANCES = {
    # Stances set the arm angles. The chest follows the underlying action.
    "one_handed": (-.34, -.63, -.58, -.91),
    "two_handed": (-.91, -.84, -.88, -.83),
    "dagger": (-.39, -1.04, -.36, -1.31),
    "bow": (-1.48, -.15, -.88, -1.46),
    "staff": (-1.02, -.57, -.41, -.69),
    "mace": (-.46, -.69, -.74, -1.25),
    "shield": (-.85, -1.40, -.59, -.95),
}
GAITS = {"walk", "run", "walk_back", "attack_moving"}


def gait(joints, action, phase, travel=None):
    running = action == "run"
    support = .42 if running else .57
    stride = .25 if running else (-.17 if action == "walk_back" else .20)
    bob = (-.106 if running else -.069) + (.023 if running else .012)*cos(4*pi*phase)
    if travel is not None:
        support = .375 if running else .5
        stride = travel * support / 2
        bob = (-.18 if running else -.135) + .012*(1+cos(4*pi*phase))
    for hip, offset in ((2, .25), (5, .75)):
        cycle = (phase-offset) % 1
        if cycle <= support:
            z = stride*cos(pi*cycle/support) if travel is None else stride - travel*cycle
            lift = 0
        else:
            step = (cycle-support)/(1-support)
            z = -stride*cos(pi*step)
            if travel is not None:
                # Match the ground velocity at toe-off and heel strike.
                ease = step*step*(3-2*step)
                tangent = step*(1-step)**12 - (1-step)*step**12
                z = stride*(2*ease-1) - travel*(1-support)*tangent
            lift = (.167 if running else .096)*sin(pi*step)**2
        # Solve the sagittal two-link chain for a level boot during support.
        down = .8 + bob - lift
        upper, lower = hypot(.42,.018), hypot(.38,.018)
        bend = acos(max(-1, min(1, (z*z+down*down-upper*upper-lower*lower)/(2*upper*lower))))
        pitch = atan2(-z,down)-atan2(lower*sin(bend), upper+lower*cos(bend))
        thigh = pitch-atan2(-.018,.42)
        knee = bend-atan2(.018,.38)+atan2(-.018,.42)
        joints.update({hip:(thigh,0), hip+1:(knee,0), hip+2:(-thigh-knee,0)})
    return bob


def pose(action, phase, stance, travel=None):
    wave, arc = sin(phase*2*pi), sin(phase*pi)
    ease = phase*phase*(3-2*phase)
    joints = {9:(.022*wave, .025*wave), 11:(-.018*wave, .035*wave)}
    height = 0
    if stance:
        ls, le, rs, re = STANCES[stance]
        joints.update({12:(ls+.022*wave,-.12), 13:(le,0),
                       15:(rs-.025*wave,.16), 16:(re,0)})
    if action in GAITS:
        height = gait(joints, action, phase, travel)
        power = .67 if action=="run" else .39
        joints.update({8:(.14 if action=="run" else .037,.062*wave),
                       12:(power*wave-.16,0), 13:(-.54 if action=="run" else -.27,0)})
        if not stance:
            joints.update({15:(-power*wave-.16,0),16:(-.54 if action=="run" else -.27,0)})
    if action.startswith("attack") or action=="skill":
        wind = sin(min(1,phase/.44)*pi/2) * (1-min(1,max(0,(phase-.44)/.21)))
        strike = sin(pi*min(1,max(0,(phase-.38)/.62)))**.8
        if stance:
            joints.update({9:(-.10*wind+.13*strike,-.62*wind+.57*strike),
                           15:(-.58-1.38*wind-.54*strike,.66*wind-.85*strike),
                           16:(-.91-.42*wind+.78*strike,0),17:(.22*wind-.31*strike,0)})
        else:
            joints.update({9:(.13*strike,-.38*wind+.47*strike),
                           15:(-.39*wind-1.49*strike,-.24*strike),
                           16:(-1.52*wind-.12*strike,0)})
        if action=="skill":
            joints[12]=(-1.32*arc,.36*arc)
    elif action in {"cast_release","cast_start","shoot","emote","guard"}:
        poses = {"cast_start":(-1.44,-.88,-1.28,-1.13), "cast_release":(-1.72,-.23,-1.68,-.19),
                 "shoot":(-1.57,-.14,-.89,-1.61), "emote":(-2.28,-.58,-.21,-.31),
                 "guard":(-.84,-1.26,-1.04,-1.18)}
        for joint,goal in zip((12,13,15,16),poses[action]):
            old = joints.get(joint,(0,0))[0]
            joints[joint]=(old+(goal-old)*arc,.16*arc*(1 if joint==12 else -1))
        if action=="emote":
            joints[14]=(.30*sin(phase*6*pi)*arc,0)
    elif action=="hit":
        joints.update({8:(-.47*arc,.23*arc),11:(-.29*arc,-.15*arc)})
    elif action=="die":
        joints.update({0:(-1.51*ease,0),12:(-.65*arc,.22*ease),15:(-.72*arc,-.20*ease)})
        height = .14*ease
    elif action in {"sit_down","sitting","stand_up"}:
        amount = {"sit_down":ease,"sitting":1,"stand_up":1-ease}[action]
        # Rest low over the heels. Bring the knees forward early so the
        # torso can balance over the feet through the middle of the descent.
        thigh = -1.98*amount
        shin = .54*sin(.5*pi*amount)
        lean = .36*amount + .43*sin(pi*amount)
        joints.update({2:(thigh,0),5:(thigh,0),3:(shin-thigh,0),6:(shin-thigh,0),
                       4:(-shin,0),7:(-shin,0),8:(lean,0),10:(-.67*lean,0)})
        if not stance:
            reach = -.97*amount - 1.09*sin(pi*amount)
            joints.update({12:(reach,.09*amount),13:(-.61*amount,0),
                           15:(reach,-.09*amount),16:(-.61*amount,0)})
    elif action=="talk":
        joints.update({11:(.12*wave,.10*arc),12:(-.44*arc,.17*arc),13:(-.89*arc,0)})
    elif action=="stance_idle" and not stance:
        joints.update({12:(-.23+.032*wave,0),13:(-.72,0),15:(-.27-.032*wave,0),16:(-.81,0)})
    return joints, height


def animation():
    names = [(action, action, length, None) for action, length in ACTIONS.items()]
    names.extend((f"stance_idle_{s}", "stance_idle", 48, s) for s in STANCES)
    names.extend((f"{action}_one_handed", action, length, "one_handed")
                 for action, length in ACTIONS.items() if action != "stance_idle")
    write_motion(OUT, RIG, names, pose)


def planted_offset(rig, joints):
    """Counter the displacement of a symmetrically bent leg at the root."""
    up = forward = pitch = 0
    for joint in (2, 3):
        pitch += joints[joint][0]
        _, y, z = rig[joint][2]
        _, child_y, child_z = rig[joint+1][2]
        dy, dz = child_y-y, child_z-z
        up += dy*(1-cos(pitch)) + dz*sin(pitch)
        forward += dz*(1-cos(pitch)) - dy*sin(pitch)
    return 0, up, forward


def sleeve_pose(joints):
    """Raise the collarbone, roll the sleeve and round the elbow crease."""
    for sign, shoulder, collar in ((1, 12, 18), (-1, 15, 21)):
        pitch, yaw, roll = (*joints.get(shoulder, (0, 0)), 0)[:3]
        bend, turn, tilt = (*joints.get(shoulder+1, (0, 0)), 0)[:3]
        # The inner shoulder stays near the neck as the arm goes up.
        lift = .050*(1-cos(pitch)) + .82*sign*roll
        joints[collar] = (.89*pitch, .81*yaw, sign*lift)
        # Twist towards the crook of the elbow, keeping the fold between
        # the two bones instead of collapsing the sleeve on the hinge.
        twist = sign*.042*sin(bend)
        joints[collar+1] = (pitch, yaw+twist, roll)
        joints[collar+2] = (.50*bend, .50*turn-twist, .50*tilt)


def write_motion(out, rig, names, sample_pose, height_scale=1, starter=False):
    glb = Glb()
    nodes = hierarchy(rig)
    channels = []
    samplers = []
    clips = []
    poses = []
    offsets = []
    for name, action, length, stance in names:
        start = len(poses)
        for frame in range(length + 1):
            joints, height = sample_pose(action, frame / length, stance)
            if len(rig) == len(RIG) and rig[18][0] == "clavicle_l":
                sleeve_pose(joints)
            poses.append(joints)
            if action in {"sit_down", "sitting", "stand_up"}:
                offsets.append(planted_offset(rig, joints))
            else:
                offsets.append((0, height * height_scale, 0))
        events = []
        if action in {"walk", "run", "walk_back", "attack_moving"}:
            events = [("sound0", length//4), ("sound1", length*3//4)]
        if stance and (not starter or stance != "bow") and action in {"attack", "attack_moving", "skill"}:
            events += [("trail_start", round(length*.38)), ("hit0", round(length*.59)), ("trail_end", round(length*.78))]
        elif action in {"attack", "attack_moving", "skill", "shoot"}:
            events.append(("hit0", round(length*.59)))
        if action == "attack2":
            events.append(("hit0", round(length*.58)))
        # AUD-031 chooses the sound from the actor state. Keep the gait contacts
        # above and put an attack marker just before its existing strike marker.
        if action in {"attack", "attack2"}:
            events.append(("sound0", round(length*.41)))
        elif action in {"idle", "stance_idle"}:
            events.append(("sound0", round(length*.53)))
        elif action == "die":
            events.append(("sound0", round(length*.18)))
        events.sort(key=lambda event: event[1])
        loops = GAITS | {"idle", "sitting", "stance_idle", "talk"}
        loop = "pause_blend" if starter and action not in loops and name not in loops else "wrap"
        clips.append(f'[[clip]]\nname = "{name}"\nstart = {start}\nend = {start+length}\nrate = 30\nblend_time = 0.12\nloop = "{loop}"\n'
                     + "events = [" + ", ".join(
                         f'{{ kind = "{kind}", frame = {start + frame} }}' for kind, frame in events
                     ) + "]\n")
    times = glb.accessor(((i / 30,) for i in range(len(poses))), "SCALAR", bounds=True)
    for joint in sorted({joint for sample in poses for joint in sample}):
        rotations = []
        for sample in poses:
            pitch, yaw, *roll = sample.get(joint, (0, 0))
            x,y = sin(pitch/2)*cos(yaw/2), cos(pitch/2)*sin(yaw/2)
            z,w = -sin(pitch/2)*sin(yaw/2), cos(pitch/2)*cos(yaw/2)
            if roll:
                # Rotate the pitched and turned joint about its parent's
                # forward axis. Wing beats lift the leading edge this way.
                angle, = roll
                a,b = cos(angle/2),sin(angle/2)
                x,y,z,w = a*x-b*y, a*y+b*x, a*z+b*w, a*w-b*z
            rotations.append((x,y,z,w))
        samplers.append({"input": times, "output": glb.accessor(rotations, "VEC4")})
        channels.append({"sampler": len(samplers)-1, "target": {"node": joint, "path": "rotation"}})
    samplers.append({"input": times, "output": glb.accessor(offsets, "VEC3")})
    channels.append({"sampler": len(samplers)-1, "target": {"node": 0, "path": "translation"}})
    glb.doc.update(nodes=nodes, scenes=[{"nodes": [0]}], scene=0, extensionsUsed=["CS_timeline"],
                   animations=[{"channels": channels, "samplers": samplers,
                                "extensions": {"CS_timeline": {"frame_rate": 30}}}])
    glb.write(out / "base.timeline.glb")
    (out / "base.csclips").write_text("\n".join(clips))


def build(style):
    if style == "base":
        glb = Glb()
        glb.doc.update(nodes=hierarchy(), scenes=[{"nodes": [0]}], scene=0)
        skin(glb)
        glb.write(OUT / "human.skel.glb")
        animation()
        for slot in SLOTS:
            part(slot, style)
        path = OUT / "base.cschr"
    else:
        for slot in ("upper", "lower", "helmet", "hands", "feet"):
            part(slot, style)
        path = OUT / style / "armour.cschr"
    path.write_text(descriptor(style))


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "base")
