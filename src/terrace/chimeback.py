"""A low burrowing grazer with hinged sounding plates and a tapered shovel muzzle."""
from math import pi, sin
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src/npc'))
from fauna import Animal, Creature, paint, write_creature


class Chimeback(Creature):
    def __init__(self):
        self.key = 'chimeback'
        self.animal = Animal(1710, 1.08, 2.34, (112, 84, 58), (198, 161, 106), 'shell_brace')
        self.rig, self.patches, self.legs, self.index = [], [], [], {}
        self.joint('root', None, (0, 0, 0))
        self.joint('trunk', 'root', (0, .54, 0))
        self.joint('neck', 'trunk', (0, .55, .42))
        self.joint('skull', 'neck', (0, .52, .66))
        self.lobe('trunk', 'hide', (0, .54, -.02), (.35, .34, .65), 2.1, 20)
        self.tube('neck', 'hide', [(0, .54, .36), (0, .56, .56), (0, .51, .70)],
                  [(.25, .23), (.22, .22), (.16, .15)], 1.5)
        self.tube('skull', 'face', [(0, .56, .60), (0, .59, .75), (0, .49, .91), (0, .38, 1.07)],
                  [(.20, .18), (.22, .19), (.14, .11), (.063, .042)], 2.1, 18)
        for sign in (-1, 1):
            self.lobe('skull', 'socket', (sign*.191, .623, .804), (.049, .067, .075), limit=2)
            self.lobe('skull', 'eye', (sign*.222, .633, .815), (.041, .049, .055), limit=2)
            self.lobe('skull', 'nostril', (sign*.059, .407, 1.037), (.023, .018, .030), limit=1)
            self.tube('skull', 'ear', [(sign*.12, .67, .68), (sign*.21, .88, .58), (sign*.24, .955, .55)],
                      [(.058, .074), (.057, .046), (.014, .015)], 1, 10, 2)
            for leg, anchor in [('fore', .37), ('hind', -.40)]:
                self.limb(f'{leg}_{sign}', [(sign*.23, .48, anchor), (sign*.35, .25, anchor-.07),
                                             (sign*.34, .059, anchor+.055)], .105)
        # Broad overlapping scutes wrap around the flanks. Their free rims tip
        # out when the animal braces, showing the pale mineral underside.
        for i, (z, width, crown) in enumerate([(.42, .30, .91), (.18, .37, 1.02),
                                               (-.08, .39, 1.06), (-.34, .36, .97), (-.53, .27, .83)]):
            name = f'plate_{i}'
            self.joint(name, 'trunk', (0, crown-.15, z))
            self.tube(name, 'scute', [(0, crown-.12, z+.11), (0, crown-.16, z+.04),
                                      (0, crown-.23, z-.15), (0, crown-.26, z-.19)],
                      [(width*.72, .12), (width, .17), (width*1.08, .21), (width*.98, .18)], 2.4, 20, limit=2 if i in (1, 3) else 3)
        self.joint('tail', 'trunk', (0, .47, -.50))
        self.joint('tail_tip', 'tail', (0, .31, -.93))
        self.tube('tail', 'scute', [(0, .46, -.44), (0, .37, -.72), (0, .31, -.95)],
                  [(.22, .16), (.16, .13), (.10, .085)], 1.5)
        self.tube('tail_tip', 'scute', [(0, .31, -.91), (.045, .27, -1.10), (.11, .30, -1.27)],
                  [(.11, .10), (.08, .065), (.016, .017)], 1.2)

    def motion(self, action, t, stance):
        joints, rise = super().motion(action, t, stance)
        if action == 'shell_brace':
            crouch = sin(pi*t)**2
            for i in range(5):
                joints[self.index[f'plate_{i}']] = ((-.36+.12*sin(8*pi*t-i*.6))*crouch, 0)
        return joints, rise


def pelt(animal, patch, s, t, rest, xyz, normal):
    if patch.material == 'eye':
        x, y, z = np.moveaxis(xyz, -1, 0)
        colour = np.full(xyz.shape, (222, 169, 68), dtype=float)
        colour[((z-.819)/.023)**2 + ((y-.633)/.042)**2 < 1] = (24, 29, 29)
        colour[((z-.837)/.014)**2 + ((y-.652)/.012)**2 < 1] = (255, 239, 186)
        return colour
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
    write_creature(Chimeback(), pelt, far_minimums={'face': (2, 4)})
    scute_icon()
