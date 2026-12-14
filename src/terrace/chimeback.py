"""A low burrowing grazer with hinged sounding plates and a tapered shovel muzzle."""
from math import pi, sin
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src/npc'))
from fauna import Animal, paint
from articulation import export
from stride import Runner


class Chimeback(Runner):
    fall_depth = .28

    def __init__(self):
        self.key = 'chimeback'
        self.animal = Animal(1784, 1.08, 2.34, (112, 84, 58), (198, 161, 106), 'shell_brace')
        self.rig, self.patches, self.index = [], [], {}
        self.h = .54
        self.joint('root', None, (0, 0, 0))
        self.joint('trunk', 'root', (0, .54, 0))
        self.joint('neck', 'trunk', (0, .55, .42))
        self.joint('skull', 'neck', (0, .52, .66))
        self.lobe('trunk', 'hide', (0, .54, -.02), (.35, .34, .65), 2.1, 20)
        self.tube('neck', 'hide', [(0, .54, .36), (0, .56, .56), (0, .51, .70)],
                  [(.25, .23), (.22, .22), (.16, .15)], 1.5)
        self.tube('skull', 'face', [(0, .56, .60), (0, .59, .75), (0, .49, .91), (0, .38, 1.07)],
                  [(.20, .18), (.22, .19), (.14, .11), (.063, .042)], 2.1, 18)
        self.joint('jaw', 'skull', (0, .485, .74))
        self.tube('jaw', 'jaw', [(0, .46, .722), (0, .406, .91), (0, .337, 1.059)],
                  [(.144, .077), (.102, .036), (.061, .015)], 1.36, 12, 2)
        for sign in (-1, 1):
            self.lobe('skull', 'socket', (sign*.154, .608, .783), (.084, .085, .096), 1.41, 14, 2)
            self.lobe('skull', 'eye', (sign*.201, .622, .801), (.052, .052, .061), 1.76, 14, 2)
            self.lobe('skull', 'nostril', (sign*.059, .407, 1.037), (.023, .018, .030), limit=1)
            ear = f'ear_{sign}'
            self.joint(ear, 'skull', (sign*.12, .67, .68))
            self.tube(ear, 'ear', [(sign*.12, .67, .68), (sign*.21, .88, .58), (sign*.24, .955, .55)],
                      [(.058, .074), (.057, .046), (.014, .015)], 1, 10, 2)
        self.groups = {"upper": self.patches[:2], "head": self.patches[2:],
                       "lower": [], "hands": [], "feet": []}
        # Broad overlapping scutes wrap around the flanks. Their free rims tip
        # out when the animal braces, showing the pale mineral underside.
        for i, (z, width, crown) in enumerate([(.42, .30, .91), (.18, .37, 1.02),
                                               (-.08, .39, 1.06), (-.34, .36, .97), (-.53, .27, .83)]):
            name = f'plate_{i}'
            self.joint(name, 'trunk', (0, crown-.15, z))
            self.tube(name, 'scute', [(0, crown-.12, z+.11), (0, crown-.16, z+.04),
                                      (0, crown-.23, z-.15), (0, crown-.26, z-.19)],
                      [(width*.72, .12), (width, .17), (width*1.08, .21), (width*.98, .18)], 2.4, 20, limit=2 if i in (1, 3) else 3)
            self.groups["upper"].append(self.patches[-1])
        points = [(0, .46, -.44), (0, .398, -.602), (0, .37, -.72), (0, .33, -.823),
                  (0, .31, -.93), (.045, .27, -1.10), (.11, .30, -1.27)]
        for i in range(3):
            self.joint(f'brush_{i}', 'trunk' if not i else f'brush_{i-1}', points[i*2])
        self.tube('brush_0', 'scute', points, [(.22, .16), (.19, .141), (.16, .13), (.141, .11),
                                             (.11, .10), (.08, .065), (.016, .017)], 1.58)
        tail = self.patches[-1]
        tail.rest = tail.xyz.copy()
        tail.rest[..., 1] = np.arange(7)[:, None]
        def weights(row):
            j = self.index['brush_0'] + int(row > 3)
            return (j, j+1), (0, 0, .5, 1, .5, 1, 1)[round(row)]
        tail.skin = weights
        self.groups["lower"].append(tail)
        self.legs_and_paws(.381, .372, self.h, .102, .059)

    def motion(self, action, t, name):
        wave = sin(2*pi*t)
        pulse = sin(pi*t)**2
        crouch = pulse if name == 'shell_brace' else 0
        rest = name in ('shell_brace', 'sniff', 'rattle')
        joints, rise = super().motion(action, t, "idle" if rest else name)
        if name == 'sniff':
            joints[self.index['neck']] = (.32*pulse, .29*wave)
        if name == 'shell_brace':
            rise -= .089*crouch
            joints[self.index['neck']] = (.22*crouch, 0)
            for leg, (_, _, hip, knee, ankle, _) in self.chains.items():
                a, b = self.solve(hip, knee, ankle, -rise, 0)
                joints[self.index[leg]] = (a, 0)
                joints[self.index[leg+'_knee']] = (b, 0)
                joints[self.index[leg+'_ankle']] = (-a-b, 0)
        for i in range(5):
            ring = sin(8*pi*t-i*.61)
            rattle = .39*pulse*ring if name == 'rattle' else 0
            flare = (-.41+.12*ring)*crouch
            joints[self.index[f'plate_{i}']] = (.05*sin(2*pi*t-.49*i)+flare+rattle, 0)
        for i in range(3):
            joints[self.index[f'brush_{i}']] = (.09*pulse, .36*sin(2*pi*t-.59*i))
        return joints, rise


def pelt(animal, patch, s, t, rest, xyz, normal):
    if patch.material == 'socket':
        return np.array([62, 41, 33])*(.82+.38*normal[..., 1]+.16*normal[..., 2])[..., None]
    if patch.material == 'eye':
        x, y, z = np.moveaxis(xyz, -1, 0)
        colour = np.full(xyz.shape, (222, 169, 68), dtype=float)
        colour[((z-.824)/.031)**2 + ((y-.623)/.043)**2 < 1] = (24, 29, 29)
        colour[((z-.836)/.014)**2 + ((y-.638)/.015)**2 < 1] = (255, 239, 186)
        return colour
    if patch.material in ('paw', 'jaw'):
        return np.array([70, 51, 37])*(.83+.23*normal[..., 1]+.13*normal[..., 2])[..., None]
    if patch.material != 'scute':
        return paint(animal, patch, s, t, rest, xyz, normal)
    x, y, z = np.moveaxis(xyz, -1, 0)
    striae = .5 + .5*np.cos(68*x + 4*np.sin(8*z))
    shade = .75 + .24*normal[..., 1] + .07*normal[..., 2] + .075*striae
    low, high = patch.xyz[..., 2].min(), patch.xyz[..., 2].max()
    length = (z - low) / max(.001, high - low)
    edge = np.clip((.25-length)*6, 0, 1) * (.82+.12*striae)
    base = np.array([66, 112, 111]) + 15*np.sin(z*10+y*4)[..., None]
    return shade[..., None]*(base + (np.array([216, 179, 106])-base)*edge[..., None])


def scute_icon():
    image = Image.new('RGBA', (128, 128))
    ink = ImageDraw.Draw(image)
    ink.rounded_rectangle((4, 4, 123, 123), radius=15, fill='#28393c', outline='#ac996e', width=5)
    ink.polygon([(16, 66), (45, 44), (71, 25), (94, 39), (113, 69),
                 (95, 88), (64, 103), (33, 93)], fill='#3e7271', outline='#132f32', width=4)
    for i in range(6):
        ink.line([(68, 32), (37+11*i, 58), (23+15*i, 78)],
                 fill=('#79a099' if i%2 else '#95b3a3'), width=3)
    ink.line([(19, 71), (35, 88), (63, 98), (92, 84), (109, 69)],
             fill='#e5bc76', width=8)
    image.resize((32, 32), Image.Resampling.LANCZOS).save(ROOT/'package/ui/terrace/chime-scute.png')


if __name__ == '__main__':
    animal = Chimeback()
    # Carry all five plate rims through the brace. Close the ears
    # at their tips without reducing the space between the eye sockets.
    for patch in animal.patches:
        if patch.material in ("ear", "jaw", "socket", "eye", "scute"):
            patch.limit = 3
        if patch.material in ("ear", "jaw"):
            patch.compact_root = patch.compact_tip = True
            patch.taper_from = 3
    export(animal, animal.groups, pelt, [("idle2", 63), ("stun", 39), ("alert", 37),
                                        ("call", 51), ("sniff", 57), ("rattle", 43)],
           {0: {"face": (3, 8), "scute": (6, 7), "eye": (4, 8), "socket": (4, 7), "paw": (3, 5),
                "foreleg": (5, 6), "haunch": (5, 6)},
            1: {"eye": (3, 5), "socket": (3, 5), "face": (3, 6), "foreleg": (4, 4), "haunch": (4, 4)},
            2: {"face": (3, 7), "foreleg": (4, 4), "haunch": (4, 4), "hide": (4, 7),
                "scute": (3, 5), "jaw": (2, 4), "socket": (3, 4), "eye": (3, 4),
                "paw": (2, 4), "ear": (2, 3)},
            3: {"scute": (2, 4), "hide": (3, 6), "face": (3, 5), "foreleg": (2, 3),
                "haunch": (2, 3), "eye": (2, 4), "socket": (2, 4), "ear": (2, 3),
                "jaw": (2, 4)}}, compact=True, compact_from=2)
    scute_icon()
