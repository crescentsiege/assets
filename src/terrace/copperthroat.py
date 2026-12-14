"""A terrace kite that nests in the abandoned wire towers above Bellglass Cut."""
from math import pi, sin, cos
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/npc'))
from fauna import Animal, Creature, paint
from articulation import export
from surfaces import Patch
from sculpt import fixed, hinge


class Vane(Patch):
    def cuts(self, count, axis):
        if self.material == "primary" and axis == 1 and count == 3:
            # The longest chord of a flattened section runs between
            # the leading and trailing edges. Keep both as the wing rolls.
            return np.array([0, self.ncol//4, self.ncol//2, self.ncol])
        return super().cuts(count, axis)


class Copperthroat(Creature):
    def __init__(self):
        self.key = 'copperthroat-kite'
        self.animal = Animal(1748, 1.40, 2.60, (76, 75, 78), (214, 153, 88), 'fold_jab')
        self.rig, self.index, self.patches = [], {}, []
        self.joint('root', None, (0, 0, 0))
        self.joint('trunk', 'root', (0, 1.03, 0))
        self.joint('neck', 'trunk', (0, 1.14, .24))
        self.joint('skull', 'neck', (0, 1.27, .40))
        self.lobe('trunk', 'back', (0, 1.04, -.03), (.202, .207, .42), 2.0, 18)
        self.lobe('neck', 'gorget', (0, 1.15, .24), (.17, .19, .19), 1.4)
        self.lobe('skull', 'crown', (0, 1.29, .39), (.153, .14, .16), 1.8)
        self.tube('skull', 'bill', [(0, 1.29, .49), (0, 1.285, .61), (0, 1.21, .64)],
                  [(.087, .061), (.051, .038), (.009, .009)], 1.35, 12)
        self.joint('jaw', 'skull', (0, 1.248, .488))
        self.tube('jaw', 'bill', [(0, 1.235, .499), (0, 1.228, .56), (0, 1.23, .623)],
                  [(.065, .035), (.04, .022), (.012, .008)], 1.31, 12, 2)
        for side in (-1, 1):
            self.lobe('skull', 'eye', (side*.14, 1.32, .441), (.031, .038, .041), limit=2)
        self.groups = {"upper": self.patches[:2], "head": self.patches[2:],
                       "lower": [], "hands": [], "feet": []}
        for side in (-1, 1):
            start = len(self.patches)
            self.joint(f'fan_{side}', 'trunk', (side*.13, 1.12, .06))
            self.joint(f'hand_{side}', f'fan_{side}', (side*.63, 1.19, .12))
            self.feather(f'fan_{side}', 'flight', side, [( .10, 1.13, .00, .22), (.34, 1.19, .02, .28),
                                                          ( .63, 1.20, .10, .17), (.74, 1.18, .14, .07)])
            for i in range(4):
                length = 1.34 - .077*i
                vane = f'primary_{side}_{i}'
                self.joint(vane, f'hand_{side}', (side*.59, 1.19, .13-.062*i))
                self.feather(vane, 'primary', side,
                             [(.59, 1.19, .13-.062*i, .085), (.87, 1.19, .10-.082*i, .079),
                              (length-.08, 1.15, -.04-.12*i, .051), (length, 1.12, -.08-.13*i, .008)])
            self.groups["hands"].extend(self.patches[start:])
            tail = f'tail_{side}'
            self.joint(tail, "trunk", (side*.035, 1.04, -.29))
            self.feather(tail, 'tail-fan', side,
                         [(.035, 1.04, -.29, .044), (.063, 1.04, -.46, .075),
                          (.151, 1.09, -.62, .077), (.24, 1.15, -.82, .012)], tail=True)
            self.groups["lower"].append(self.patches[-1])
            leg = f'leg_{side}'
            self.joint(leg, "trunk", (side*.09, .94, -.10))
            self.joint(leg+"_ankle", leg, (side*.12, .79, -.14))
            self.tube(leg, 'leg', [(side*.09, .94, -.10), (side*.12, .79, -.14),
                                   (side*.12, .81, -.02)], [(.039,.035),(.022,.024),(.024,.025)], 1.1, 10)
            foot = self.patches[-1]
            foot.rest = foot.xyz.copy()
            foot.rest[..., 1] = np.arange(3)[:, None]
            foot.skin = hinge(self.index[leg], self.index[leg+"_ankle"], 1, .94)
            for toe in (-1, 1):
                root = (side*.12, .817, -.035)
                name = f'{leg}_toe_{toe}'
                self.joint(name, leg+"_ankle", root)
                self.tube(name, "claw", [root, (side*.12+toe*.028, .799, .04),
                                         (side*.12+toe*.039, .75, .053), (side*.12+toe*.033, .74, .024)],
                          [(.021,.019),(.015,.014),(.011,.012),(.004,.004)], 1.16, 10, 2)
                # The toes are the first points to reach the ground.
                self.patches[-1].limit = 3
            self.groups["feet"].extend(self.patches[-3:])

    def feather(self, joint, material, side, rows, tail=False):
        # Elliptical sections keep both sides lit as the wing banks. A tail vane
        # has its breadth across the bird; a flight feather has it fore and aft.
        points = [(side*x, y, z) for x, y, z, _ in rows]
        rings = []
        angles = np.linspace(0, 2*pi, 11)
        for (x, y, z), (_, _, _, width) in zip(points, rows):
            breadth = width*np.cos(angles)
            thickness = .016*np.sin(angles)
            across = breadth if tail else np.zeros_like(breadth)
            along = np.zeros_like(breadth) if tail else breadth
            rings.append(np.stack((x+across, y+thickness, z+along), axis=-1))
        surface = np.array(rings)
        forward = surface[-1].mean(0) - surface[0].mean(0)
        face = np.cross(surface[0,1]-surface[0,0], forward)
        if face @ (surface[0,0] - surface[0,:-1].mean(0)) < 0:
            surface = surface[:,::-1]
        self.patches.append(Vane(material, surface, surface, fixed(self.index[joint]), True, (True, True), 1.7, 3))

    def motion(self, action, t, name):
        pulse = sin(pi*t)**2
        phase = 2*pi*t
        wave = sin(phase)
        fall = t*t*(3-2*t) if name == 'die' else 0
        settle = pulse if name == 'land' else 0
        fold = min(1, 1.48*fall + settle)
        turn = pulse if name == 'attack' else -pulse if name == 'attack2' else 0
        dive = pulse if name == 'fold_jab' else 0
        wobble = pulse*sin(3*phase) if name == 'stun' else 0
        lift = pulse if name == 'alert' else 0
        glide = pulse if name == 'glide' else 0
        cry = pulse if name == 'call' else 0
        recoil = pulse if name == 'hit' else 0
        look = wave*pulse if name == 'idle2' else 0
        beat = phase * (2 if name in ("walk", "run") else 3)
        bank = .31*turn + .41*wobble - .23*look
        tilt = .47*dive + .24*abs(turn) - .34*recoil + .18*fall
        tilt += .21 if name == "run" else .11 if name == "walk" else 0
        pose = {
            "trunk": (tilt, .38*turn, bank),
            "neck": (.32*dive-.24*cry-.16*lift+.047*wave, .67*look),
            "skull": (.184*dive+.046*wave-.24*cry, .37*look+.21*turn),
            "jaw": (.24*turn**2+.41*cry*(.76-.24*cos(3*phase))+.09*pulse, 0),
        }
        amplitude = .58*(1-fold)*(1-.92*glide)*(1-.65*dive)*(1-.56*abs(turn)-.35*abs(wobble))
        for side in (-1, 1):
            blade = amplitude*sin(beat)
            tuck = .92*fold+.39*dive
            pose[f"fan_{side}"] = (.13*cos(beat)*(1-fold), side*(tuck+.054*wave),
                                   side*(blade+.19*fold))
            pose[f"hand_{side}"] = (-.14*wave, side*(.17+.61*tuck),
                                    side*(.41*amplitude*sin(beat-.94)-.19*fold))
            for i in range(4):
                delay = .87+i*.16
                pitch = .17*amplitude*cos(beat-delay)
                sweep = side*(i-1.5)*(.11+.06*lift-.088*fold)
                pose[f"primary_{side}_{i}"] = (pitch, sweep, side*.25*amplitude*sin(beat-delay))
            pose[f"tail_{side}"] = (-.17*dive+.09*wave, side*(.22*fold-.21*lift)+bank*.52)
            leg = f"leg_{side}"
            pose[leg] = (.34+side*.15*turn-.62*fold+.051*wave, side*.09*wave)
            pose[leg+"_ankle"] = (-.12+.63*fold-.29*turn, 0)
            for toe in (-1, 1):
                pose[f"{leg}_toe_{toe}"] = (.28-.51*fold+.092*wave, toe*(.36*fold+.09*wave))
        height = (.054*wave-.048*cos(beat))*(1-fold)-.37*dive-.21*abs(turn)+.15*lift
        height -= .704*settle+.699*fall
        return {self.index[k]: v for k,v in pose.items()}, height


def plumage(animal, patch, s, t, rest, xyz, normal):
    if patch.material not in ('back','gorget','crown','bill','flight','primary','tail-fan'):
        return paint(animal, patch, s, t, rest, xyz, normal)
    x, y, z = np.moveaxis(xyz, -1, 0)
    colour = np.zeros_like(xyz) + [71, 74, 79]
    if patch.material == 'bill':
        colour[:] = [199, 159, 92]
    elif patch.material in ('crown','gorget','back'):
        collar = np.clip((z-.02)*6, 0, 1) * np.clip((1.34-y)*12, 0, 1)
        colour += collar[...,None]*[115,39,-16]
        colour += np.clip((1.12-y)*4, 0, 1)[...,None]*[41,40,35]
    else:
        span = abs(x) if patch.material != 'tail-fan' else -z+.25
        band = np.clip(1 - abs(span-.89)/.085, 0, 1)
        colour += band[...,None]*[137,107,65]
        colour -= np.clip((span-1.08)*3, 0, 1)[...,None]*[35,32,31]
    barbs = .035*np.cos(90*z + 37*abs(x))
    shade = .91 + .18*normal[...,1] + .08*normal[...,2] + barbs
    return colour * shade[...,None]


def pinion_icon():
    image = Image.new('RGBA', (128,128))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((4,4,123,123), radius=15, fill='#28393c', outline='#ad986d', width=5)
    draw.polygon([(24,101),(33,73),(47,52),(72,44),(109,20),(102,50),
                  (87,74),(82,71),(77,83),(50,91)], fill='#667079', outline='#191e23', width=3)
    draw.polygon([(64,55),(86,37),(100,35),(89,55),(71,72),(53,78)], fill='#e2bb7c')
    draw.line([(17,111),(53,78),(79,55),(104,28)], fill='#e0d8c1', width=4)
    for x,y in [(47,83),(57,73),(80,52),(89,43)]:
        draw.line([(x-2,y+1),(x+13,y-1)], fill='#424b51', width=2)
    image.resize((32,32), Image.Resampling.LANCZOS).save(ROOT/'package/ui/terrace/banded-pinion.png')


if __name__ == '__main__':
    bird = Copperthroat()
    export(bird, bird.groups, plumage, [("idle2", 64), ("stun", 39), ("alert", 40),
                                       ("call", 48), ("glide", 52), ("land", 58)],
           {0: {"eye": (4, 7), "crown": (5, 9), "flight": (3, 8), "primary": (3, 5),
                "tail-fan": (3, 6), "leg": (2, 4), "claw": (3, 4)},
            1: {"eye": (2, 4), "primary": (3, 4), "flight": (3, 5), "leg": (2, 3)},
            # All four primaries open as the bird banks. Retain their
            # separate joints and simplify the small round end caps of
            # the neck, skull and body to stay within the far budget.
            2: {"gorget": (3, 5), "back": (4, 7), "crown": (3, 6), "eye": (2, 4),
                "primary": (3, 4), "flight": (3, 6), "tail-fan": (3, 3), "bill": (2, 4),
                "leg": (2, 3), "claw": (3, 3)},
            3: {"gorget": (3, 4), "flight": (2, 4), "primary": (2, 3), "back": (3, 5),
                "crown": (2, 4), "leg": (2, 3), "claw": (2, 3)}},
           compact=True, compact_from=2)
    pinion_icon()
