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
    upper = pieces['upper']
    chest, left, right = upper[:3]
    lead, free = (right, left) if kit.solar else (left, right)
    if kit.role == 'warrior':
        # The raised rim replaces the underlying shoulder plates in
        # the far mesh. Keep the wrist bands below it.
        for layer in upper:
            if layer.finish == 'plate':
                layer.limit = 2
        # A stepped rim like the bright outer lip of a brine pan.
        for arm in (left, right):
            upper.append(shell(arm, .47, .74, .061, 'pan-rim'))
            upper.append(shell(arm, .63, .96, .087, 'pan-rim'))
        upper.append(shell(chest, .29, .86, .041, 'salt-lapel'))
    elif kit.role == 'rogue':
        # The measuring arm rides low. Keep the other wrist clear.
        upper.append(shell(lead, .18, .55, .044, 'gauge-wrap'))
        upper.append(shell(free, .67, .93, .047, 'salt-lapel'))
    elif kit.role == 'mage':
        # A shawl on one side, dropping from shoulder to hip.
        def fall(a, t, xyz, rest):
            slope = .5 + .5*np.sin(a)*(1 if kit.solar else -1)
            drop = .213*slope*(1-t)
            xyz[..., 1] -= drop
            rest[..., 1] -= drop
            return xyz, rest
        upper.append(shell(chest, .46, .91, .053, 'spring', drape=fall))
        upper.append(shell(lead, .53, .93, .063, 'spring'))
    else:
        # Work the paired pearl bands into the cloth, front and back.
        # Free strips stand away from the body as the spine bends.
        upper[:] = [panel for panel in upper if panel.finish not in ('stole', 'lining')]
        upper.append(shell(chest, .72, .94, .054, 'salt-lapel'))
    return pieces


def brine_dye(kit, body, panel, s, t, rest, xyz, normal):
    x, y, _ = np.moveaxis(rest, -1, 0)
    glow = (.91 + .15*normal[..., 1] + .12*normal[..., 2])[..., None]
    ink = np.array((76, 39, 56) if kit.solar else (27, 43, 67))*glow
    pearl = np.array((254, 226, 187) if kit.solar else (222, 247, 233))*glow
    dye = np.array(kit.cloth)*glow
    border = np.array(kit.lining)*glow
    if panel.finish == 'pan-rim':
        cut = np.cos(2*np.pi*s*9)
        base = mix(dye, ink, .45-.4*cut)
        return mix(base, pearl, edge(t-.21-.055*cut, .082))
    if panel.finish == 'salt-lapel':
        row = (t*3.7 - .37*abs((s*8 % 1)-.5)) % 1
        nacre = np.maximum(edge(row-.28,.062), .74*edge(row-.43,.033))
        return mix(dye, border, nacre)
    if panel.finish == 'spring':
        # Three waterlines follow the oblique fold.
        base = mix(dye, ink, np.clip((.43-t)*40, 0, 1))
        rings = np.maximum(edge(t-.12, .037), edge(t-.27, .043))
        return mix(base, pearl, np.maximum(rings, edge(t-.88, .024)))
    if panel.finish == 'gauge-wrap':
        ticks = np.maximum(edge((s*8 % 1)-.5, .07), .7*edge(t-.24, .05))
        return mix(ink, pearl, ticks)
    base = outfits.textile(kit, body, panel, s, t, rest, xyz, normal)
    if panel.material in ('denim', 'linen'):
        return mix(base, ink, .68)
    if kit.role == 'rogue' and panel.material == 'bodice' and panel.finish != 'belt':
        stripe = y-1.16+.91*abs(x)
        return mix(ink, border, np.maximum(edge(stripe, .019), edge(stripe-.076, .014)))
    if kit.role == 'priest' and panel.material == 'bodice':
        u = abs(x)-.081
        v = (y*17) % 1 - .5
        bead = np.hypot(u, v/17)
        band = mix(border, pearl, np.clip((.023-bead)*240, 0, 1))
        band = mix(band, ink, edge(abs(u)-.033, .004))
        return mix(ink, band, np.clip((.045-abs(u))*260, 0, 1))
    if panel.material == 'skirtside' and kit.role == 'mage':
        base = mix(base, ink, np.clip((.28+.085*np.cos(10*np.pi*s)-t)*54, 0, 1))
    if panel.material == 'skirtside' and kit.role == 'priest':
        base = mix(dye, border, edge(abs(x)-.104, .021))
    if panel.finish in ('cloth', 'coat', 'stole', 'robe'):
        pip = np.maximum(edge(t-.18,.024), .62*edge(t-.15-.037*np.cos(2*np.pi*s*9),.016))
        return mix(base, border, pip)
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
