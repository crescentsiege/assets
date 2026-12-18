"""Emit the T-ART-05 walk as x, z and checkpoint for a two-player session."""
from collections import defaultdict
from itertools import chain, pairwise
import math
from pathlib import Path
import sys
import tomllib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/twinlight"))
from land import INNER, OUTER, P, RIDGE, SCOUT_LANE, SPOKES

# Pass the kiosk, covered well, bell tower and orchard trunks on foot.
LANES = {
    202: [(263, 248), (272, 241)],
    204: [(244, 273)],
    206: [(260, 279), (274, 279)],
    207: [(226, 253), (225, 246)],
    217: SCOUT_LANE[1:-1],
}
LAMP = [(287,217),(279,215),(271,215),(265,212),(256,208)]
SQUARE = (256, 256)


def checkpoints(server):
    route = []

    def follow(path, label):
        route.extend((point, None) for point in path[:-1])
        route.append((path[-1], label))

    follow([tuple(server['bind'][0]['position'][::2]), SQUARE], 'village')
    camps = defaultdict(list)
    sen, = (s for s in server['spawn'] if s['template'] == 207)
    sx, _, sz = sen['position']
    market = [(224,240),(224,243),(225,247),(225,250),(224,252)]
    for spawn in server['spawn']:
        actor = spawn['template']
        if 'confine' in spawn:
            x, z, u, v = spawn['confine']
            camps[actor].append(((x+u)//2, (z+v)//2))
        else:
            x, _, z = spawn['position']
            via = LANES.get(actor, [])
            follow(via + [(x-1, z)], actor)
            # Try both ways to the green cottage after Wings in the grass.
            if actor in (202, 205):
                follow([(sx-1, sz)], 'sen_from_tavi' if actor == 202 else 'sen_from_lio')
                follow([(x-1, z)], 'back_to_tavi' if actor == 202 else 'back_to_lio')
            if actor == 202:
                # Follow the red pennants to the square, take blue west
                # to the moths, then reverse both legs before reporting.
                moths = [(272,241),(263,248),(256,249),(253,256),
                         (229,256),(210,256),(208,251),(208,248),
                         (208,245),(208,243),(198,238)]
                follow(moths[:-1], 'moth_pennant')
                follow(moths[-1:], 'moths_from_tavi')
                follow(moths[-2:1:-1], 'blue_to_tower')
                follow(moths[1::-1] + [(x-1,z)], 'red_to_tavi')
                # After the report, turn north at the indigo stall.
                west = moths[:5] + [(223,255), market[-1]]
                follow(west, 'market_from_tavi')
                follow(market[-2::-1] + [(sx-1,sz)], 'sen_by_market')
                follow(market + west[-2::-1] + [(x-1,z)], 'market_to_tavi')
            if actor == 201:
                # Walk east from Pella past the tower to Orin’s anvil.
                forge = [(223,255),(229,256),SQUARE,(282,256),(294,258)]
                follow(forge, 'forge_from_market')
                follow(forge[-2::-1] + [(x-1,z)], 'back_to_market')
            if actor == 207:
                # Retrace the west market route with a tuft for Sen.
                follow(market, 'pella_from_sen')
                silk = [(223,255),(206,256),(208,261),(208,265),
                        (207,269),(205,270),(201,280)]
                follow(silk[:-1], 'skipper_lamp')
                follow(silk[-1:], 'silk_green')
                follow(silk[-2::-1] + market[::-1] + [(x-1,z)], 'tuft_to_sen')
            if actor == 203:
                # Round the northeast corner of the forge. Approach
                # the secondary moth clearing from its west edge.
                east = [(303,258),(303,265),(303,273)]
                follow(east, 'east_of_forge')
                follow([(313,273)], 'forge_moths')
                follow(east[::-1] + [(x-1,z)], 'moths_to_forge')
                # A good fit sends the traveller from Orin to Nara.
                # The flag narrows the east side of the approach.
                path = [(296,256), (297,251), (298,248), (298,244),
                        (297,238), (296,229)]
                follow(path[:4], 'east_cottage')
                follow(path[4:] + [(293,223)], 'scout_from_forge')
                follow(path[::-1] + [(x-1,z)], 'back_to_forge')
            if actor == 217:
                # Cross the inner loop from Nara's awning to the camp
                # shown for Shell lesson, then retrace the same approach.
                meadow = [(x,z+1), (299,223), (304,222), (311,222), (319,225), (326,225)]
                follow(meadow, 'scout_crossing')
                woods = [(334,227), (339,228), (346,226), (350,226), (355,228)]
                follow(woods, 'bellcap_flowers')
                follow([(370,229)], 'bellcaps_from_scout')
                follow(woods[::-1] + meadow[::-1] + [(x-1,z)], 'back_to_scout')
                # Orchard patrol turns south at that same crossing.
                approach = meadow + [(332,256)]
                pears = [(330,272), (330,278), (328,286), (328,292),
                         (330,298), (329,305), (328,312), (335,323)]
                follow(approach, 'east_junction')
                follow(pears, 'pear_gap')
                follow([(339,335)], 'orchard_from_scout')
                follow(pears[::-1] + approach[::-1] + [(x-1,z)], 'orchard_return')
                # Join the north road beside the lamp, turn right
                # to the inner loop, then follow the same path home.
                follow(LAMP, 'north_lamp')
                follow([INNER[0]], 'north_from_scout')
                follow(LAMP[::-1] + [(x-1,z)], 'lamp_return')
            follow(via[::-1] + [SQUARE], 'square')

    follow([INNER[0]], 'inner_gate')
    follow(INNER, 'inner')
    follow(SPOKES[0][::-1], 'outer_gate')
    # The closest ram camp to the full circuit is on the east side.
    # Also follow Nara's directions to the marked camp in the northwest.
    locations = tomllib.loads((P/'tables/quest_locations.toml').read_text())['row']
    marker, = [r for r in locations if r['template']==306]
    point, = marker['points']
    target = (point['x'], point['z'])
    assert target in camps[306]
    # Keep the separate nearest-camp check from choosing this same pin.
    camps[306].remove(target)
    west = OUTER[::-1]
    fork = min(range(len(west)), key=lambda i: math.dist(west[i], RIDGE[0]))
    follow(west[1:fork+1], 'ring_fork')
    follow([(191,129),(194,117),(183,113),target], 'ring_pin')
    follow([(183,113),(194,117),(191,129),*west[fork:0:-1],OUTER[0]], 'ring_return')
    # Turn south after the ram hunt, then east at the lamp for Nara.
    follow(SPOKES[0] + [LAMP[-1]], 'pin_lamp')
    follow(LAMP[-2::-1] + [(292,222)], 'pin_to_scout')
    follow(LAMP + SPOKES[0][::-1], 'back_to_ridge')
    # Follow First light straight through the gap from the crossing.
    # The nearest point on the circuit is on the ridge behind the camp.
    crown, = camps.pop(307)
    follow([crown], 307)
    follow([OUTER[0]], 'crown_return')
    # Return with the clapper all the way to Lio before checking the ramps.
    follow(SPOKES[0] + [(256,246),(259,246)], 'clapper_to_lio')
    follow([(256,246)] + SPOKES[0][::-1], 'back_to_crossing')
    ramp = min(range(len(OUTER)), key=lambda i: math.dist(OUTER[i], RIDGE[-1]))
    follow(OUTER[:ramp+1], 'east_ramp')
    follow(RIDGE[::-1], 'west_ramp')
    follow(RIDGE, 'crown')
    follow(OUTER[ramp:], 'outer')
    follow(SPOKES[0], 'return')
    follow([SQUARE], 'Bellrest')

    # Also visit a second boar clearing on the loop as before.
    camps[304].remove((339,335))
    # Visit one clearing per creature kind, then rejoin the circuit.
    stops = defaultdict(list)
    for actor, points in sorted(camps.items()):
        _, index, point = min((math.dist(p, pos), i, p)
                              for p in points for i, (pos, _) in enumerate(route))
        stops[index].append((point, actor))
    for index, (point, label) in enumerate(route):
        yield point, label
        for stop in stops[index]:
            yield stop
            yield point, None


def steps(server):
    route = checkpoints(server)
    first = next(route)
    yield first
    for (start, _), (end, label) in pairwise(chain([first], route)):
        if start == end and not label:
            continue
        x, z = start
        u, v = end
        count = max(1, math.ceil(math.dist(start, end)/1.35))
        for i in range(1, count):
            yield (x+(u-x)*i/count, z+(v-z)*i/count), None
        yield end, label


def check(server, walk):
    visited = set()
    for (x, z), label in steps(server):
        assert 0 <= z < walk.shape[0] and 0 <= x < walk.shape[1]
        assert walk[int(z), int(x)], (x, z, label)
        if isinstance(label, int):
            visited.add(label)
    assert visited == {s['template'] for s in server['spawn']}


if __name__ == "__main__":
    data = tomllib.loads((P/'zones/twinlight.cszsrv').read_text())
    for (x, z), label in steps(data):
        print(f'{x:.5f} {z:.5f} {label or "-"}')
