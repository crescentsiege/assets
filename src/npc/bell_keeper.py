"""Lio shares Nara's rig and gait. Dress him for the bell tower."""
from dataclasses import replace
from functools import partial

import numpy as np

import garments
from workwear import grip_frame, SCOUT_GRIP
import residents
from pigments import mix
from sculpt import fixed

BASE = 'quest-giver'
PREFIX = 'npc/bell-keeper'
CUT = ('upper', 'hair', 'head')
GOLD = (243, 179, 72)


def dress(w):
    # Crop the silver locks below a soft cap that folds over the left ear.
    w.slot = 'hair'
    w.slots['hair'] = residents.Workshop(replace(w.b, hair_cut='crop')).slots['hair']
    for lock in w.slots['hair']:
        lock.limit = 1
    w.loft([(1.704, 0, 0, .111, .128), (1.750, 0, 0, .124, .137),
            (1.797, -.019, -.018, .143, .149), (1.842, -.038, -.022, .123, .107),
            (1.869, -.057, -.022, .056, .056)],
           20, 'cap', fixed(11), detail=3.8)

    # A fork of silver hair follows the jaw, anchored to the head joint.
    for side in (-1, 1):
        w.tube([(side*.009, 1.483, .109, .016, .014),
                (side*.021, 1.533, .094, .045, .036),
                (side*.042, 1.556, .072, .048, .043),
                (side*.081, 1.609, .032, .017, .026),
                (side*.089, 1.708, .017, .020, .035)],
               10, 'strand', fixed(11), 2.6, 2)

        w.tube([(side*.058, 1.548, .095, .011, .014),
                (side*.034, 1.581, .107, .012, .015),
                (side*.004, 1.591, .113, .011, .014)],
               8, 'whisker', fixed(11), 1.9, 1)

    # A short mantle over the shoulders, edged like the tower's brasswork.
    w.slot = 'upper'
    w.slots['upper'] = [p for p in w.slots['upper']
                        if p.material not in ('chart', 'map-tie', 'map-strap')]

    def scallop(a, v, point):
        x, y, z = point
        return x, y - (.052*np.cos(a)**2 + .012*np.cos(8*a))*v, z

    w.loft([(1.265, 0, 0, .237, .180), (1.338, 0, 0, .241, .159),
            (1.400, 0, 0, .194, .124), (1.445, 0, 0, .103, .080),
            (1.457, 0, 0, .076, .064)],
           32, 'mantle', fixed(9), deform=scallop, caps=(False, False), detail=3.4)

    # Set the grip in the fitted palm. The handle and the flared lip
    # are rigid and must not undergo the tunic's waist taper.
    grip, (along, inside, down), _ = grip_frame(w, 1, SCOUT_GRIP)
    basis = np.stack([inside, along, -down])

    def turn(rows, material, detail):
        w.loft([(y, 0, 0, r, r) for y, r in rows],
               16, material, fixed(14), detail=detail)
        part = w.slots['upper'][-1]
        w.slots['upper'][-1] = replace(part, xyz=part.rest @ basis + grip)

    turn([(-.112,.021), (.058,.021), (.085,.033), (.108,.019)], 'handle', 2)
    # Turn out from inside the throat, around the lip and back up
    # the waist. The clapper hangs below the mouth of the bell.
    turn([(-.132,.031), (-.203,.057), (-.254,.088), (-.254,.105),
          (-.234,.098), (-.197,.066), (-.116,.049), (-.090,.025)], 'bell', 4)
    turn([(-.292,.011), (-.269,.025), (-.245,.016), (-.122,.007)], 'brass', 1.8)


def paint(person, body, p, s, t, rest, xyz, n):
    mat = p.material
    if mat in ('strand', 'whisker'):
        value = .73 + .18*np.sin(39*s+2*t) + .17*n[...,1] + .09*n[...,2]
        return np.array(person.hair)*value[...,None]
    if mat == 'bell':
        light = .47 + .33*np.cos(11*s) + .19*np.sin(28*s)
        rgb = mix((115, 57, 19), (255, 209, 100), light)
        rgb = mix(rgb, (255, 240, 175), .86*garments.stroke(t-.56, .025))
        return mix(rgb, (56, 26, 17), np.clip((.31-t)*45, 0, 1))
    if mat == 'handle':
        return mix((71, 42, 29), GOLD, .9*(t>.83))
    rgb = garments.paint(person, body, p, s, t, rest, xyz, n)
    if mat in ('cap', 'mantle'):
        # A row of gold lozenges between two lines of running stitch.
        hem = .21 if mat == 'cap' else .16
        distance = abs(t-hem)
        diamond = abs((s*16) % 1 - .5) + 3.5*distance
        braid = np.maximum(garments.stroke(distance-.118, .024), diamond < .29)
        rgb = mix(rgb, GOLD, braid*.96)
        if mat == 'cap':
            pleat = .45 + .13*np.cos(32*s+1.2*t) + .1*n[..., 1]
            rgb = mix(rgb, (255, 171, 48), pleat*(t>hem+.12))
    return rgb


def build():
    person = replace(residents.RESIDENTS[BASE], name='Lio', hair=(212, 198, 166),
                     cloth=(164, 47, 27), trim=GOLD)
    body, w, rig = residents.outfit(person, BASE, garments)
    # Reuse the exact lower half, gloves and boots, including in the pick mesh.
    factors = (1, .6, .3, .13)
    common = residents.resolutions(w.slots, 2, int(person.budget*factors[2]))
    dress(w)
    levels = []
    # Reserve the middle finger bend in the shared glove budget so
    # the close mantle and cap keep the same cuts.
    fingers = [p for p in w.slots["hands"] if p.material == "finger" and p.xyz[0,0,0] > 0]
    for level, fraction in enumerate(factors):
        detail = {'bell': ((7, 8), (5, 6), (3, 5), (2, 3))[level]}
        if level == 0:
            detail.update(whisker=(2, 4), cap=(4, 10))
        levels.append(residents.resolutions(w.slots, max(1, level), int(1640*fraction),
                                           minimums=detail,
                                           patch_minimums={id(fingers[1]): (2, 3)} if level == 0 else None))
    dest = residents.PACKAGE/PREFIX
    dest.mkdir(parents=True, exist_ok=True)
    descriptor = (dest.parent/BASE/'resident.cschr').read_text()
    pick = levels[2].copy()
    for slot, patches in w.slots.items():
        if slot not in CUT:
            for p in patches:
                if id(p) in common:
                    pick[id(p)] = common[id(p)]
            continue
        rects = residents.layout(patches)
        residents.write_part(dest/f'{slot}.part.glb', f'{PREFIX}/{slot}.ktx2', rig,
                             lambda lod: residents.assemble(patches, rects, levels[lod]))
        residents.bake(dest/f'{slot}.png', body, patches, rects, painter=partial(paint, person))
    residents.write_pick_part(dest, PREFIX, rig, w.slots, pick)
    for slot in (*CUT, 'pick'):
        descriptor = descriptor.replace(f'npc/{BASE}/{slot}.part.glb', f'{PREFIX}/{slot}.part.glb')
    (dest/'resident.cschr').write_text(descriptor)


if __name__ == '__main__':
    build()
