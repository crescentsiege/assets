"""Cut the spring crews' split gauge coats and inlay their field arms with nacre."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src/terrace'))
import lineward
from lineward import BODIES, Kit, arms, edge, fit, icons, issue, mix, mounts, oilskins, outfits, patrol, shell, warden

KEYS = ('salt-hinge', 'rose-keel', 'tide-runner', 'ochre-track', 'pale-vent', 'ochre-well', 'pearl-vigil', 'rose-register')
ARMS = (('fin-sabre', 'pale-basin', 'spring-fork', 'brine-awl', 'comb-bow', 'well-crook', 'float-mallet'),
        ('shelf-cutter', 'rose-basin', 'channel-bill', 'vent-spur', 'gauge-reflex', 'bead-staff', 'vent-hammer'))
CLOTH = ((77,96,125), (141,79,93))
LINING = ((186,202,187), (219,183,141))
DESIGNS = {name:(role, starter, CLOTH[i%2], LINING[i%2])
           for i, (name, (role, starter, *_)) in enumerate(zip(KEYS, outfits.DESIGNS.values()))}


def coat(body, kit):
    pieces = outfits.cut(body, kit)
    chest, left, right = pieces['upper'][:3]
    # The open centre leaves the class's cuirass, robe or stole visible between the lapels.
    for begin, end in ((-1.55, -.29), (.29, 1.55)):
        pieces['upper'].append(shell(chest, .19, .94, .048, 'salt-lapel', start=begin, stop=end))
    pieces['upper'].append(shell(right if kit.solar else left, .18, .55, .059, 'gauge-wrap'))
    return pieces


def brine_dye(kit, body, panel, s, t, rest, xyz, normal):
    if panel.finish == 'salt-lapel':
        # Dark channels separate the three chevron rows. A narrow pearl pip sits at each turn.
        row = (t*3.7 - .37*np.abs((s*3 % 1) - .5)) % 1
        nacre = np.maximum(edge(row-.28, .056), .78*edge(row-.43, .029))
        dark = .80 + .12*np.cos(2*np.pi*row)
        dye = mix(np.zeros_like(xyz)+kit.cloth, np.array(kit.lining), nacre)
        return dye * (dark + .15*normal[...,1] + .12*normal[...,2])[...,None]
    if panel.finish == 'gauge-wrap':
        ticks = np.maximum(edge((s*8 % 1)-.5,.07), .7*edge(t-.24,.05))
        return mix(np.zeros_like(xyz)+[75,61,64], np.array(kit.lining), ticks)
    base = outfits.textile(kit, body, panel, s, t, rest, xyz, normal)
    if panel.finish in ('cloth','coat','stole','robe'):
        pip = np.maximum(edge(t-.18,.024), .62*edge(t-.15-.037*np.cos(2*np.pi*s*9),.016))
        return mix(base, np.array(kit.lining), pip)
    return base


def profile(mesh, family, solar):
    for i,(x,y,z) in enumerate(mesh.positions):
        if family == 'shield':
            x *= 1.31 - .26*min(1,abs(y)*3)
            z *= 1.42
        elif family == 'bow':
            z += .15*np.sin(6.4*y) + (.037 if solar else -.037)*y
        elif family in ('blade','dagger','greatblade') and y>.15:
            shoulder = np.exp(-((y-.55)/.105)**2)
            x = x*(.94+.72*shoulder) + (.083 if solar else -.077)*y*y
        elif family in ('staff','mace') and y>.39:
            x *= 1.54
            z = z*1.45+.065*np.sin(7*y)
        mesh.positions[i] = (x,y,z)


def inlay(path, solar, family):
    arms.atlas(path,solar,family)
    image = np.array(Image.open(path).convert('RGB'),float)
    y,x = np.mgrid[:256,:256]
    face = x>=192
    ridge = (y + .35*x + 5*np.cos((x-192)*np.pi/19)) % 32
    image[face & (ridge<7)] = LINING[int(solar)]
    image[face & (ridge>=7) & (ridge<11)] = CLOTH[int(solar)]
    Image.fromarray(image.astype('uint8')).save(path)


def build():
    for i,(name,(role,starter,cloth,lining)) in enumerate(DESIGNS.items()):
        solar = bool(i%2)
        kit = Kit(name.title(),role,solar,cloth,lining,(164,133,111) if solar else (128,152,153),(70,57,61))
        partners = (starter, list(outfits.DESIGNS)[i], patrol.KEYS[i], oilskins.KEYS[i], issue.KEYS[i],
                    warden.KEYS[i], lineward.KEYS[i], 'kilnwright' if solar else 'sounder')
        for body in BODIES.values():
            if (body.cloth>=2) == solar:
                fit(name, body, kit, coat, brine_dye, partners, {'upper':650,'lower':450})
    arms.build(ARMS,'spring-crew',profile,inlay)
    mounts.build(DESIGNS,ARMS,'spring-crew')
    icons.build(2100,2131)
    folder = ROOT / 'package/ui/icons/spring-crew'
    for family in ARMS:
        for name in (*family, family[3]+'-left'):
            icon = Image.open(folder/(name+'.png')).convert('RGBA')
            pen = ImageDraw.Draw(icon)
            pen.ellipse((21,21,30,31),fill='#c7b29a',outline='#51404b',width=1)
            pen.ellipse((24,23,27,27),fill='#405363')
            icon.save(folder/('inlaid-'+name+'.png'))


if __name__=='__main__':
    build()
