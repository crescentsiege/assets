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
    upper = parts['upper']
    chest, left, right = upper[:3]
    cable, free = (right, left) if kit.solar else (left, right)
    if kit.role == 'warrior':
        # Both arms carry coils. A short square storm bib spans the shoulders.
        for arm in (cable, free):
            upper.append(shell(arm, .56, .94, .072, 'rope-cuff'))
        upper.append(shell(chest, .39, .88, .043, 'storm-cape'))
    elif kit.role == 'rogue':
        upper.append(shell(cable, .67, .95, .060, 'rope-cuff'))
        upper.append(shell(free, .18, .31, .020, 'rope-cuff'))
    elif kit.role == 'mage':
        # Each side of the cape drops to a single long point.
        def dip(a, t, xyz, rest):
            drop = .123*(1-t)*np.cos(a)**4
            xyz[..., 1] -= drop
            rest[..., 1] -= drop
            return xyz, rest
        upper.append(shell(chest, .45, .95, .049, 'storm-cape', drape=dip))
    else:
        # Stitch the two pale ribbons into the bodice so their side
        # edges sit against the shirt through the whole walking cycle.
        upper[:] = [panel for panel in upper if panel.finish != 'stole']
        # The hood folds into a wide, low collar above the two ribbons.
        upper.append(shell(chest, .64, .95, .053, 'storm-cape'))
        for arm in (left, right):
            upper.append(shell(arm, .68, .90, .05, 'storm-cape'))
    return parts


def weave(kit, body, patch, s, t, rest, xyz, normal):
    base = outfits.textile(kit, body, patch, s, t, rest, xyz, normal)
    x, y, _ = np.moveaxis(rest, -1, 0)
    light = (.89 + .18*normal[..., 1] + .11*normal[..., 2])[..., None]
    deep = np.array((82, 37, 35) if kit.solar else (28, 48, 62))*light
    ivory = np.array((255, 222, 141) if kit.solar else (209, 236, 205))*light
    amber = np.array(kit.lining)*light
    field = np.array(kit.cloth)*light
    if patch.finish == 'rope-cuff':
        twist = .5 + .5*np.cos(2*np.pi*(13*s + 3*t))
        rib = .5 + .5*np.cos(2*np.pi*(4*t - .14*np.sin(2*np.pi*13*s)))
        rope = amber*(.55 + .25*twist + .27*rib)[..., None]
        return mix(rope, deep, edge(abs(t-.5)-.39, .045))
    if patch.finish == 'storm-cape':
        # The crew reads the same signal on the front and the back.
        if kit.role == 'warrior':
            bars = np.clip((.046-np.abs(abs(x)-.076))*125, 0, 1)
            base = mix(deep, field, .85*bars)
            base = mix(base, amber, edge(abs(x)-.08, .016))
        elif kit.role == 'mage':
            turn = t - .21 - .39*np.clip(abs(x)/.15, 0, 1)
            base = mix(field, deep, np.clip((turn-.08)*52, 0, 1))
            base = mix(base, ivory, edge(turn, .056))
        else:
            # Struck bells on a pale rolled collar.
            u = (s*(12 if patch.material == 'bodice' else 6)) % 1 - .5
            bell = np.clip((.31-.26*t-abs(u))*40, 0, 1)
            bell *= np.clip((.23-abs(t-.5))*40, 0, 1)
            base = mix(ivory, field, bell)
        return mix(base, amber, edge(t-.10, .04))
    if patch.material in ('denim', 'linen'):
        return mix(base, deep, .64)
    if patch.material == 'bodice':
        if kit.role == 'rogue' and patch.finish != 'belt':
            knot = y-1.24-.86*x*(1 if kit.solar else -1)
            base = mix(deep, amber, np.clip((.065-abs(knot))*120, 0, 1))
            return mix(base, ivory, edge(knot, .013))
        if kit.role == 'priest':
            return mix(field, ivory, edge(abs(x)-.074, .028))
    if patch.finish in ('cloth', 'coat', 'robe', 'stole'):
        if patch.material == 'skirtside':
            if kit.role == 'mage':
                base = mix(base, deep, np.clip((.36-t)*64, 0, 1))
            if kit.role == 'priest':
                base = mix(field, ivory, np.clip((.068-abs(x))*94, 0, 1))
        double_welt = edge(t-.19, .019) + .7*edge(t-.24, .012)
        return mix(base, amber, .9*double_welt)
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
