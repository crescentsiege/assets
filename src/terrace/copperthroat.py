"""A terrace kite that nests in the abandoned wire towers above Bellglass Cut."""
from math import pi, sin
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/npc'))
from fauna import Animal, Creature, paint, write_creature
from surfaces import Patch
from sculpt import fixed


class Copperthroat(Creature):
    def __init__(self):
        self.key = 'copperthroat-kite'
        self.animal = Animal(1580, 1.40, 2.60, (76, 75, 78), (214, 153, 88), 'fold_jab')
        self.rig, self.index, self.patches, self.legs = [], {}, [], []
        self.joint('root', None, (0, 0, 0))
        self.joint('trunk', 'root', (0, 1.03, 0))
        self.joint('neck', 'trunk', (0, 1.14, .24))
        self.joint('skull', 'neck', (0, 1.27, .40))
        self.lobe('trunk', 'back', (0, 1.04, -.03), (.202, .207, .42), 2.0, 18)
        self.lobe('neck', 'gorget', (0, 1.15, .24), (.17, .19, .19), 1.4)
        self.lobe('skull', 'crown', (0, 1.29, .39), (.153, .14, .16), 1.8)
        self.tube('skull', 'bill', [(0, 1.29, .49), (0, 1.285, .61), (0, 1.21, .64)],
                  [(.087, .061), (.051, .038), (.009, .009)], 1.35, 12)
        for side in (-1, 1):
            self.lobe('skull', 'eye', (side*.14, 1.32, .441), (.031, .038, .041), limit=2)
            self.joint(f'fan_{side}', 'trunk', (side*.13, 1.12, .06))
            self.joint(f'hand_{side}', f'fan_{side}', (side*.63, 1.19, .12))
            self.feather(f'fan_{side}', 'flight', side, [( .10, 1.13, .00, .22), (.34, 1.19, .02, .28),
                                                          ( .63, 1.20, .10, .17), (.74, 1.18, .14, .07)])
            for i in range(4):
                length = 1.34 - .077*i
                self.feather(f'hand_{side}', 'primary', side,
                             [(.59, 1.19, .13-.062*i, .085), (.87, 1.19, .10-.082*i, .079),
                              (length-.08, 1.15, -.04-.12*i, .051), (length, 1.12, -.08-.13*i, .008)])
            self.feather('trunk', 'tail-fan', side,
                         [(.035, 1.04, -.29, .044), (.063, 1.04, -.46, .075),
                          (.151, 1.09, -.62, .077), (.24, 1.15, -.82, .012)], tail=True)
            # The tucked talons remain visible below the hovering body.
            self.tube('trunk', 'leg', [(side*.09, .94, -.10), (side*.12, .79, -.14),
                                       (side*.12, .81, -.02)], [(.039,.035),(.022,.024),(.024,.025)], 1.1, 10, 2)
            for toe in (-1, 1):
                self.point('trunk', 'claw', (side*.12, .82, -.035), (side*.12+toe*.027, .765, .063), .016)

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
        self.patches.append(Patch(material, surface, surface, fixed(self.index[joint]), True, (True, True), 1.7, 3))

    def motion(self, action, t, stance):
        base = 'idle' if action == self.animal.special else action
        joints, rise = super().motion(base, t, stance)
        pulse = sin(pi*t)**2
        # Joint animation has pitch and yaw channels. The wrist sweeps the
        # primaries back while the shoulders pitch their leading edges down.
        speed = 2 if action == 'run' else 1
        beat = sin(2*pi*t*speed)
        for side in (-1, 1):
            sweep = .36*beat + (.48*pulse if action in ('attack', 'fold_jab') else 0)
            joints[self.index[f'fan_{side}']] = (.36*beat, side*sweep)
            joints[self.index[f'hand_{side}']] = (-.27*beat, side*(.12+.31*sin(2*pi*t*speed-.5)))
        if action == 'fold_jab':
            joints[self.index['neck']] = (.70*pulse, 0)
            rise -= .42*pulse
        if action == 'die':
            rise -= .62*t*t*(3-2*t)
        return joints, rise + .055*beat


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
    write_creature(Copperthroat(), plumage, far_minimums={'back':(3,5), 'crown':(2,4)})
    pinion_icon()
