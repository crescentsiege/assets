"""Emit the T-ART-05 walk as x, z and checkpoint for a two-player session."""
from collections import defaultdict
from itertools import chain, pairwise
import math
from pathlib import Path
import sys
import tomllib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/twinlight"))
from land import INNER, OUTER, P, RIDGE, SPOKES

# Pass the kiosk, covered well, bell tower and orchard trunks on foot.
LANES = {
    202: [(263, 248), (272, 241)],
    204: [(244, 273)],
    206: [(260, 279), (274, 279)],
    207: [(226, 253), (225, 246)],
    217: [(263, 248), (272, 244), (286, 244), (291, 237)],
}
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
    # Follow First light straight through the gap from the crossing.
    # The nearest point on the circuit is on the ridge behind the camp.
    crown, = camps.pop(307)
    follow([crown], 307)
    follow([OUTER[0]], 'crown_return')
    ramp = min(range(len(OUTER)), key=lambda i: math.dist(OUTER[i], RIDGE[-1]))
    follow(OUTER[:ramp+1], 'east_ramp')
    follow(RIDGE[::-1], 'west_ramp')
    follow(RIDGE, 'crown')
    follow(OUTER[ramp:], 'outer')
    follow(SPOKES[0], 'return')
    follow([SQUARE], 'Bellrest')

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
