"""Cut the Bellglass signal crews' storm mantles and lacquer their survey arms."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import warden
from warden import BODIES, Kit, arms, edge, fit, icons, issue, mix, mounts, oilskins, outfits, patrol, shell

ROOT = Path(__file__).resolve().parents[2]
KEYS = ('bell-watch', 'sunward-brace', 'reed-signal', 'rust-swift',
        'mist-listener', 'cairn-reader', 'peat-cantor', 'golden-chime')
ARMS = (('bellhook', 'ring-board', 'ridge-falchion', 'rain-knife', 'line-bow', 'moss-rod', 'signal-maul'),
        ('cairn-sabre', 'sun-dial', 'tower-bill', 'mantle-spike', 'cairn-reflex', 'amber-switch', 'bell-hammer'))
CLOTH = ((58, 102, 100), (154, 74, 48))
LINING = ((205, 179, 111), (231, 185, 108))
DESIGNS = {key: (role, starter, CLOTH[i % 2], LINING[i % 2])
           for i, (key, (role, starter, *_)) in enumerate(zip(KEYS, outfits.DESIGNS.values()))}


def mantle(body, kit):
    parts = outfits.cut(body, kit)
    chest, left, right = parts['upper'][:3]
    # One arm carries the coiled signal rope. The opposite sleeve stays free.
    shoulder = right if kit.solar else left
    parts['upper'].append(shell(shoulder, .55, .97, .073, 'rope-cuff'))
    parts['upper'].append(shell(chest, .49, .88, .047, 'storm-cape',
                                start=-1.85, stop=1.85))
    return parts


def weave(kit, body, patch, s, t, rest, xyz, normal):
    base = outfits.textile(kit, body, patch, s, t, rest, xyz, normal)
    if patch.finish == 'rope-cuff':
        twist = .5 + .5 * np.cos(2*np.pi*(13*s + 3*t))
        rib = .5 + .5 * np.cos(2*np.pi*(4*t - .14*np.sin(2*np.pi*13*s)))
        return np.array(kit.lining) * (.55 + .25*twist + .27*rib)[..., None]
    if patch.finish == 'storm-cape':
        bars = abs((s*6 % 1) - .5)
        chevron = edge(t - .16 - .52*bars, .037)
        border = edge(t - .09, .025) + .55*edge(t - .91, .013)
        dye = mix(np.zeros_like(xyz) + kit.cloth, np.array(kit.lining),
                  np.clip(.85*chevron + .85*border, 0, 1))
        return dye * (.87 + .18*normal[..., 1] + .11*normal[..., 2])[..., None]
    if patch.finish in ('cloth', 'coat', 'robe', 'stole'):
        double_welt = edge(t-.19, .019) + .7*edge(t-.24, .012)
        return mix(base, np.array(kit.lining), .9*double_welt)
    return base


def shape(mesh, family, solar):
    for index, (x, y, z) in enumerate(mesh.positions):
        if family == 'shield':
            x *= 1.22 - .17*np.cos(y*6)
            z *= 1.18
        elif family == 'bow':
            z += .11*np.sin(y*5.4)
        elif family in ('blade', 'greatblade', 'dagger') and y > .16:
            x = x*(1.12 + .27*np.exp(-((y-.46)/.09)**2)) + .063*y*y
        elif family in ('staff', 'mace') and y > .39:
            z *= 1.55
            x *= 1.32
        mesh.positions[index] = (x, y, z)


def lacquer(path, solar, family):
    arms.atlas(path, solar, family)
    rgb = np.array(Image.open(path).convert('RGB'), float)
    y, x = np.mgrid[:256, :256]
    face = x >= 192
    band = (y - abs((x % 28) - 14)) % 38
    rgb[face & (band < 6)] = LINING[int(solar)]
    rgb[face & (band >= 6) & (band < 12)] = CLOTH[int(solar)]
    Image.fromarray(rgb.astype('uint8')).save(path)


def build():
    for i, (key, (role, starter, cloth, lining)) in enumerate(DESIGNS.items()):
        solar = bool(i % 2)
        kit = Kit(key.title(), role, solar, cloth, lining,
                  (166, 115, 69) if solar else (128, 151, 144), (74, 57, 45))
        partners = (starter, list(outfits.DESIGNS)[i], patrol.KEYS[i], oilskins.KEYS[i],
                    issue.KEYS[i], warden.KEYS[i], 'kilnwright' if solar else 'sounder')
        for body in BODIES.values():
            if (body.cloth >= 2) == solar:
                fit(key, body, kit, mantle, weave, partners, {'upper': 650, 'lower': 450})
    arms.build(ARMS, 'signal-crew', shape, lacquer)
    mounts.build(DESIGNS, ARMS, 'signal-crew')
    icons.build(1700, 1731)
    directory = ROOT/'package/ui/icons/signal-crew'
    for names in ARMS:
        for slug in (*names, names[3]+'-left'):
            image = Image.open(directory/(slug+'.png')).convert('RGBA')
            pen = ImageDraw.Draw(image)
            pen.polygon([(22,24),(26,20),(30,24),(26,30)], fill='#e2bb78', outline='#594931')
            pen.line([(23,24),(26,27),(29,24)], fill='#3c625a', width=2)
            image.save(directory/('bound-'+slug+'.png'))


if __name__ == '__main__':
    build()
