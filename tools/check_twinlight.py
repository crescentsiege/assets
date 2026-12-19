"""T-ART-05 source checks. Exercise the actual walk bytes and service joins for both nations."""
from pathlib import Path
import struct
import sys
import tomllib

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "package"
sys.path.insert(0,str(ROOT/"src/twinlight"))
from land import NAMES, ROADS, materials, roads
from check_sedge import reachable
from twinlight_walk import check as check_walk


def read(file):
    return tomllib.loads((P/file).read_text())


def rows(name):
    return read(f"tables/{name}.toml")["row"]


def by_id(name):
    return {r['id']:r for r in rows(name)}


def soundscape(scene):
    """One local loop per point, plus the weather selected by the profile."""
    from check_budgets import sampler_loop
    import wave

    sounds = by_id('sound')
    audio = read('profile/audio.toml')
    weather = {sounds[audio[key]]['asset'] for key in ('rain_sound', 'wind_sound')}
    assert len(weather)==2 and all(asset.startswith('sound/ambience/weather/') for asset in weather)
    regions = scene['sound_areas']
    tracks = []
    for group in scene['sound_sets']:
        track, = (s['sound'] for s in group['loops'] if s.get('sound'))
        tracks.append(track)
    declared = {r['asset'] for r in sounds.values() if r['asset'].startswith('sound/ambience/')}
    assert declared == weather | set(tracks)
    sources = {P/Path(asset).with_suffix('.wav') for asset in declared}
    assert sources == set((P/'sound/ambience').rglob('*.wav'))
    for source in sources:
        with wave.open(str(source)) as audio_file:
            assert (audio_file.getnchannels(), audio_file.getframerate())==(2,48000)
            assert sampler_loop(source)==(0,audio_file.getnframes())

    def loop(x,z):
        index, = (r['set'] for r in regions if r['min'][0]<=x<r['max'][0]
                  and r['min'][1]<=z<r['max'][1])
        assert 0<=index<len(tracks)
        return Path(tracks[index]).stem

    for r in regions:
        assert all(0<=a<b<=512 for a,b in zip(r['min'],r['max']))
    cuts = [{0,512} | {r[end][i] for r in regions for end in ('min','max')} for i in range(2)]
    covered = {loop(x,z) for x in cuts[0] if x<512 for z in cuts[1] if z<512}
    assert covered=={'market-green','lake-margin','beech-canopy','hollow-stone'}
    assert loop(256,244)=='market-green' and loop(97,231)=='lake-margin'
    assert loop(256,167)=='beech-canopy' and loop(256,103)=='hollow-stone'


def take_all_caption():
    take, = (c for c in read('ui/layouts/loot.cslayout')['root']['children'] if c['id']=='btn_take_all')
    caption, = (c['text']['literal'] for c in take['children'] if c['kind']=='text')
    return caption


def atlas(spawns, walk):
    residents = {s['template']: s['position'] for s in spawns if 'confine' not in s}
    camps = set()
    # Distance to the nearest point of each one-metre walk cell.
    near = np.maximum(0, np.abs(np.arange(-12,12)+.5)-.5)
    approach = np.hypot(near[:,None], near) < 12
    for spawn in spawns:
        if 'confine' in spawn:
            left, top, right, bottom = spawn['confine']
            x,z = (left+right)//2, (top+bottom)//2
            camps.add((spawn['template'], x, z))
            if spawn['template'] in (301,302):
                # Keep the opening hunts clear for an approach from
                # any side, including ten metres west of the moths.
                assert walk[z-12:z+12,x-12:x+12][approach].all(), (spawn['template'],x,z)
    page, = (r for r in rows('world_map_pages') if r['kind']=='zone')
    assert page['npc_marks'] and page['zones']==[1] and page['world']==[0,0,512,512]
    style = read('profile/ui/helper.toml')['hlp']['world_map']['npc_mark']
    assert style['image']!=style['hover_image']
    for key in ('image','hover_image'):
        with Image.open((P/style[key]).with_suffix('.png')) as art:
            assert art.mode=='RGBA' and art.size==(16,16) and art.getbbox()
    locations = rows('quest_locations')
    # Find and the contract map must send both nations to the same site.
    # A creature may have several camps, only one of which is marked.
    finds = by_id('world_map_finds')
    assert len(locations) == len(finds) and set(finds) == {s['template'] for s in spawns}
    for location in locations:
        actor = location['template']
        assert actor == location['id']
        target = finds[actor]
        point, = location['points']
        assert location['show_point'] and location['zone'] == 1 and point['nation'] == 0
        assert target['page'] == page['id'] and target['name'] == location['name']
        assert target['kind'] == location['kind']
        assert (point['x'], point['z']) == (target['x'], target['z']), actor
        if actor not in residents:
            assert (actor, point['x'], point['z']) in camps, actor
    faces = by_id('portraits')
    assert set(faces) == {r['template'] for r in locations} == {r['portrait'] for r in locations}
    artwork = {f.relative_to(P) for f in (P/'ui/twinlight/portraits').glob('*.png')}
    assert artwork == {Path(r['first']).with_suffix('.png') for r in faces.values()}
    for name in ('npc_dialogue', 'npc_dialogue_menu', 'quest_popup', 'quest_viewer', 'quest_map'):
        image, = (c for c in read(f'ui/layouts/{name}.cslayout')['root']['children']
                  if c['id'] == 'img_npc')
        assert image['hidden'] and 'texture' not in image and image['uv'] == [0,0,128,128]
    combat = by_id('npc_combat')
    for actor in (201,203,217):
        assert combat[actor]['quest_portrait'] == actor and actor in faces
    for step in rows('quest_steps'):
        assert step['portrait'] == step['npc'] == step['location'] and step['npc'] in faces
    for r in locations:
        assert r['template'] == r['portrait']
        with Image.open((P/faces[r['portrait']]['first']).with_suffix('.png')) as face:
            assert face.mode == 'RGBA' and face.size == (128,128)
            assert face.getpixel((0,0))[3] == 0 and face.getpixel((64,64))[3] == 255
    labels = read('strings/en/vale.toml')
    # NQP-047 compares each minimum level with the traveller's current
    # level, even when prerequisites unlock the contract much later.
    below = read('profile/ui/quests_party.toml')['nqp']['markers']['below']
    for quest in rows('quests'):
        assert quest['notice'] and quest['level_min'] >= 10-below
        assert all(g['template'] in residents for g in quest['giver'])
    from world import RESIDENTS
    chain = by_id('quests')
    for step in rows('quest_steps'):
        number = step['quest']
        ready = labels[step['text_ready']]
        assert RESIDENTS[step['npc']][0] in ready and len(ready) <= 140
        if number < len(chain):
            following = chain[number+1]
            giver, = following['giver']
            assert RESIDENTS[giver['template']][0] in ready
            assert labels[following['title']] in ready
            assert labels[following['title']] in labels[step['text_done']]
        else:
            assert 'finish the Vale story' in ready
    for key in ('offer','summary','ready'):
        line = labels['vale.q1.' + key]
        assert 'Turn ' in line and 'red pennants' in line and 'Tavi' in line
    summary = labels['vale.q1.summary']
    assert summary.index('mouse') < summary.index('left edge') < summary.index('red pennants')
    assert labels['vale.q1.offer'].startswith(summary)
    assert 'rope' in labels['vale.q1.offer'] and 'clapper' in labels['vale.q1.offer']
    # Both trips are ready on acceptance. Give the current turn
    # its own line before identifying the next contract or giver.
    first, next_task = labels['vale.q1.ready'].split('<br>')
    assert first.index('northeast') < first.index('red pennants') < first.index('Tavi')
    assert labels['vale.q2.title'] in next_task
    assert 'clapper' in labels[chain[1]['description']]
    market_trip, forge_trip, next_task = labels['vale.q4.ready'].split('<br>')
    assert market_trip.index('south') < market_trip.index('Pella')
    assert forge_trip.index('east') < forge_trip.index('tower') < forge_trip.index('Orin')
    assert labels['vale.q5.title'] in next_task
    assert 'optional' in labels[chain[4]['description']]
    # The first hunt introduces the two map buttons, one for the
    # objective and one for the person who takes the report.
    journal = labels[chain[2]['description']]
    assert journal.index('Details') < journal.index('moths') < journal.index('Location') < journal.index('Tavi')
    assert journal.index('moths') < journal.index('north of the last flag') < journal.index('Location')
    for key in ('offer','summary','active'):
        line = labels['vale.q2.' + key].lower()
        assert line.index('red') < line.index('tower') < line.index('blue pennants west')
        assert 'two waxwing moths' in line
        if key in ('summary','active'):
            assert 'north of the last flag' in line and 'tavi' in line
        else:
            assert 'turn right' in line
    lesson = labels["vale.select"]
    assert lesson.index("Press Z") < lesson.index("Waxwing moth") < lesson.index("Press R")
    # The hand-in names the landmarks. The private chat reminder
    # keeps the two turns after the reward covers the conversation.
    for key in ('ready','done'):
        line = labels['vale.q2.' + key]
        assert 'indigo stall' in line and 'green cottage' in line
    for key in ('ready','done','next'):
        line = labels['vale.q2.' + key].lower()
        assert line.index('west') < line.index('pella') < line.index('north') < line.index('sen')
    forge = labels['vale.q4.next']
    assert forge.index('East') < forge.index('bell') < forge.index('Orin') < forge.index('forge')
    scout = labels['vale.q5.next']
    assert scout.index('North') < scout.index('flag') < scout.index('Nara')
    # The same map opens beside Lio and from the moth meadow. Return
    # east to the tower before following the first set of pennants.
    route = labels[by_id('quest_locations')[202]['caption']]
    assert route.index('click the road') < route.index('red pennants')
    assert route.index('red pennants') < route.index('northeast') < route.index('Tavi')
    moths = labels[by_id('quest_locations')[302]['caption']]
    assert moths.index('blue pennants west') < moths.index('Pella') < moths.index('last flag')
    assert moths.index('last flag') < moths.index('moth stones') < moths.index('north')
    # Both hunts have four camps. Directions back to town start
    # at the pin in Details. The other groups can be east of town.
    assert route.index('moth pin') < route.index('blue pennants east') < route.rindex('tower')
    assert route.index('Tavi') < route.index('moth pin')
    # Only the first instruction fits below the count. The westward
    # trip to Sen starts on the next line, after the report to Tavi.
    report, market, cottage = labels['vale.q2.ready'].split('<br>')
    assert 'indigo stall' in market and 'north' not in market
    assert market.startswith(labels['vale.q3.title']) and 'West' in market
    assert cottage.startswith('Follow reed stones north') and 'green cottage' in cottage
    next_trip = market + ' ' + cottage
    assert 'Tavi' in report and 'red pennants' in report and 'west' not in report
    assert next_trip.lower().index('west') < next_trip.index('tower') < next_trip.index('Sen')
    assert next_trip.index('tower') < next_trip.index('Pella') < next_trip.index('north') < next_trip.index('Sen')
    assert labels['vale.q3.title'] in next_trip and labels['vale.q2.done'] == next_trip
    outbound, objective = labels['vale.q2.active'].split('<br>')
    assert 'blue pennants west' in outbound and 'waxwing moths' in objective
    assert labels['vale.q2.summary'] == outbound + ' ' + objective
    # Reed silk counts creatures and inventory separately. Market day
    # remains available even if Sen takes the only tuft.
    silk, market = (next(s for s in rows('quest_steps') if s['quest'] == n) for n in (3, 4))
    kill, = silk['kills']
    need, = silk['needs']
    assert kill['templates'] == [301] and kill['count'] == 2
    assert need['item'] == 410 and need['count'] == 1 and need['consume']
    # A single journal line leaves the other two for kills and silk.
    journal = labels[chain[3]['description']]
    assert 'Sen' in journal and 'one tuft' in journal and 'green cottage' in journal
    collect = take_all_caption()
    for key in ('offer', 'active', 'summary'):
        line = labels['vale.q3.' + key]
        # Keep the entire route on the journal line below the live count.
        route = line.split('<br>')[0].lower()
        assert route.index('south') < route.index('pella') < route.index('west')
        assert route.index('west') < route.index('gold star') < route.index('turn south')
        assert line.index('two reed skippers') < line.index('Right-click') < line.index('bundle')
        assert line.index('bundle') < line.index(collect)
        if key == 'offer':
            assert 'lantern' in route and 'gold star on blue' in route
            assert 'ground bundle. Choose ' + collect + ' for one tuft' in line
        else:
            assert collect + '. 1 tuft for Sen' in line
    assert labels['vale.q3.active'].replace('<br>', ' ') == labels['vale.q3.summary']
    # Keep the guide useful between contracts, when no hunt is tracked.
    help_text = read('strings/en/guide.toml')
    start, hunt, handoff, find = help_text['guide.page1.body'].split('|')
    assert start.index('Lio') < start.index('Turn around') < start.index('red pennants') < start.index('Tavi')
    assert hunt.index('red') < hunt.index('tower') < hunt.index('blue west') < hunt.index('last blue pennant')
    assert hunt.index('two moths') < hunt.index('return to Tavi')
    assert handoff.index('west') < handoff.index('north at Pella') < handoff.index('indigo stall') < handoff.index('Sen')
    assert 'green cottage' in handoff and labels['vale.q3.title'] in handoff
    assert 'Press M' in find and 'Find' in find
    # Match the four service choices and the signs along each route.
    for actor, guide_number, landmark in ((201,2,'indigo stall'), (206,2,'gold key'),
                                  (204,3,'roll of linen'), (203,3,'anvil')):
        body = help_text[f'guide.page{guide_number}.body']
        name = labels[f'vale.actor{actor}'].split('] ')[1]
        service = labels[f'vale.choice{actor}_1']
        assert body.index(landmark) < body.index('Right-click '+name) < body.index(service)
        if actor in (201,203):
            assert 'Other business' in body
    # At Nara’s fork the orchard path turns before the shell sign.
    _, fork, ridge = help_text['guide.page4.body'].split('|')
    assert ridge.index('Glasswater') < ridge.index('west') < ridge.index('Crown Elm') < ridge.index('east')
    assert ridge.index('north road') < ridge.index('outer loop') < ridge.index('west at the horns')
    assert ridge.index('horns') < ridge.index('rams') < ridge.index('straight') < ridge.index('twin peaks') < ridge.index('Split Crown')
    assert fork.index('east') < fork.index('Nara’s blue awning') < fork.index('inner loop')
    assert fork.index('Bellcap crawlers') < fork.index('cross') < fork.index('gold shell')
    assert fork.index('orchard') < fork.index('south') < fork.index('white blossom')
    field_help = help_text['guide.page5.body']
    # The attack lesson should still be available after the timed tip fades.
    keys = {b['action']: b['keys'] for b in read('profile/controls/bindings.toml')['bind']}
    assert 'KeyZ' in keys['target_nearest_enemy'] and 'KeyR' in keys['auto_attack']
    assert 'KeyJ' in keys['window:helper']
    maps = field_help.split('|')[0]
    assert maps.index('Press J') < maps.index('Contracts') < maps.index('double-click')
    assert maps.index('Details') < maps.index('camp') < maps.index('Location') < maps.index('hand in')
    for key in ('summary','active'):
        assert 'Z targets. R attacks.' in labels['vale.q2.' + key]
    assert field_help.index('Z targets the nearest enemy') < field_help.index('R to attack')
    caption = take_all_caption()
    assert caption and 'right-click the ground bundle and choose '+caption in field_help
    assert not market.get('needs') and 'optional' in labels['vale.q4.summary']

    # Market day is ready as soon as the traveller accepts it at Sen.
    # Keep the turn in the ready text as well as in the offer.
    sx, sz = residents[207][::2]
    # Tavi points west past the tower. Keep both the direct approach
    # and the diagonal across the market from Lio walkable.
    for actor in (202,205):
        u,v = np.linspace(residents[actor][::2], (sx,sz), 1001).astype(int).T
        assert walk[v,u].all(), ('market lane to Sen', actor)
    px, pz = residents[201][::2]
    assert abs(px-sx) < 4 and sz < pz
    assert walk[sz:pz+1, min(sx,px):max(sx,px)+1].all()
    turns = [labels['vale.q4.' + k] for k in ('offer', 'active', 'summary', 'ready')]
    for line in [*turns, labels['vale.directions201']]:
        assert line.index('south') < line.index('Pella') < line.index('indigo stall')
    for line in (forge_trip, labels['vale.q4.done']):
        assert line.index('east') < line.index('tower') < line.index('anvil')
    assert 'green cottage' in labels['vale.q3.ready']

    objects = read('zones/twinlight.zone.toml')['objects']
    # Pella's indigo canopy identifies the turn north to Sen.
    # The stall on the way to Orin should not repeat that landmark.
    indigo, = (o for o in objects if o['shape'].endswith('/dyers-stall.glb'))
    saffron, = (o for o in objects if o['shape'].endswith('/saffron-stall.glb'))
    assert np.linalg.norm(np.subtract(indigo['position'][::2], (px,pz))) <= 5
    assert px < 256 < saffron['position'][0] < residents[203][0]

    # Looking west at the saffron stall puts the camera east of the
    # counter. Check the trees directly as a thin trunk can be between
    # walk cell centres. Keep the pear in the cottage garden.
    ax, _, az = saffron['position']
    for tree in (o for o in objects if '/lakewood/' in o['shape']):
        tx,tz = tree['position'][::2]
        assert not (ax+5 <= tx <= ax+13 and az-1 <= tz <= az+3), tree
    assert not walk[246,289] and walk[249:254,283:292].all()
    smith, scout = (residents[i][::2] for i in (203, 217))
    cottage, = (o for o in objects if o['shape'].endswith('/ridge-cottage.glb')
                and scout[1] < o['position'][2] < smith[1] and abs(o['position'][0]-smith[0]) < 5)
    # Turning to Orin or the ridge cottage puts the camera behind
    # the stall. Its striped roof projects beyond the collision posts.
    _, sine, _, cosine = saffron['rotation']
    angle = 2*np.arctan2(sine, cosine)
    c, s = np.cos(angle), np.sin(angle)
    # Keep the original view across the pear and also aim at the new cottage centre.
    for point, target, pitch in [((284,251), smith, 12), ((284,247), (293,244), 13),
                                 ((284,247), cottage['position'][::2], 13)]:
        direction = np.subtract(target, point)
        reach = 7.3*np.cos(np.radians(pitch))
        dx,dz = point - direction*reach/np.linalg.norm(direction) - [ax,az]
        assert abs(c*dx-s*dz) > 2.68+.5 or abs(s*dx+c*dz) > 1.84+.5, point

    # The view from the side lane should still include the red
    # pennant. Keep the roof clear of the line to the cloth.
    direction = np.array([3, -5])
    camera = [275,255] - direction*6.8*np.cos(np.radians(13))/np.linalg.norm(direction)
    pennant, = (o for o in objects if o['shape'].endswith('/pennant.glb')
                and o['position'][::2] == [272,246])
    dx,dz = (np.linspace(camera,pennant['position'][::2],100) - [ax,az]).T
    assert ((abs(c*dx-s*dz) > 2.68+.5) | (abs(s*dx+c*dz) > 1.84+.5)).all()

    # Approach the inn from the west. When looking up at the key
    # from Enna's left, the orbit passes just west of the tea stall.
    ex, ez = residents[206][::2]
    assert walk[ez-1:ez+1,260:ex+4].all(), 'inn lane'
    assert walk[ez-10:ez-5,ex-1:ex+4].all(), 'camera between stall and inn'
    assert walk[ez-19:ez-13,ex-1:ex+9].all(), 'tower sightline from east road'
    # Leave room for the orbit beside the west wall when looking east.
    assert walk[ez+1:ez+10,ex-15:ex-4].all(), 'west side of inn'

    # Keep the linen sign behind Ves when approaching from the well.
    # Local +Z points out through the door, towards the healer.
    clinic, = (o for o in objects if o['shape'].endswith('/ves-cottage.glb'))
    dx, dz = np.subtract(residents[204][::2], clinic['position'][::2])
    _, sine, _, cosine = clinic['rotation']
    facing = dx*2*sine*cosine + dz*(1-2*sine*sine)
    assert 6 < facing < 10 and facing > .98*np.hypot(dx,dz)
    for start, end in [((256,256), (244,273)), ((244,273), residents[204][::2])]:
        u, v = np.linspace(start, end, 201).astype(int).T
        assert walk[v,u].all(), 'well to Ves'

    # Project the full foliage bounds into cottage space. Leave two
    # metres between the beds and keep the ferns clear of both walls.
    from check_budgets import glb, render_primitives
    door = 2*np.arctan2(sine,cosine)
    beds = {-1:set(), 1:set()}
    for plant in objects:
        if not plant['shape'].startswith('obj/decor/'):
            continue
        offset = np.subtract(plant['position'][::2], clinic['position'][::2])
        across, depth = np.array([[np.cos(door),-np.sin(door)],
                                  [np.sin(door), np.cos(door)]]) @ offset
        if abs(across) >= 5 or not 0 < depth < 7:
            continue
        assert depth < facing-3, plant
        side = np.sign(across)
        beds[side].add(Path(plant['shape']).stem)
        _, a, _, b = plant['rotation']
        turn = 2*np.arctan2(a,b)-door
        model = glb(plant['shape'])
        for part in render_primitives(model):
            box = model['accessors'][part['attributes']['POSITION']]
            lo, hi = (np.multiply(box[k], plant['scale']) for k in ('min','max'))
            corners = np.array([[u,v] for u in (lo[0],hi[0]) for v in (lo[2],hi[2])])
            span, reach = corners.T
            edge = across + span*np.cos(turn) + reach*np.sin(turn)
            front = depth - span*np.sin(turn) + reach*np.cos(turn)
            assert min(side*edge) > 1, plant
            assert min(side*edge) > 2.6 or min(front) > 2.1, plant
    for bed in beds.values():
        assert {'white-spray','sun-cups','bee-balm','crown-fern'} <= bed

    # The forge and the scout are nearly due north/south of each other.
    # Check the walk along the east side of the cottage between them.
    x, z = smith
    u, v = scout
    assert abs(x-u) < 4 and v < z
    # The orbit swings west of Nara when turning to face the meadow.
    # Clear the full camera sweep behind the scout along the east path.
    assert walk[v-2:v+3,u-9:u+1].all()
    # Approaching Nara from the south, the left edge of the view used
    # to cut through the cottage window. Keep the whole rendered box
    # west of a 45 degree sightline, including the projecting roof.
    slate, = (o for o in objects if o['shape'].endswith('/slate-cottage.glb')
              and v < o['position'][2] < z and abs(o['position'][0]-u) < 10)
    cx, _, cz = slate['position']
    _, sine, _, cosine = slate['rotation']
    angle = 2*np.arctan2(sine, cosine)
    c, s = np.cos(angle), np.sin(angle)
    # The wall corner can cross the segment between two walkable cells.
    # Leave half a metre east of it for the straight approach from Orin.
    from check_reach import collision_mesh
    wall = collision_mesh(P/slate['shape']).reshape(-1,3) * slate['scale']
    east_edge = cx + np.max(c*wall[:,0] + s*wall[:,2])
    assert u+.5-east_edge > .5 and walk[v:v+16,u].all(), 'east wall in scout approach'
    model = glb(slate['shape'])
    for part in render_primitives(model):
        box = model['accessors'][part['attributes']['POSITION']]
        lo, hi = (np.multiply(box[k], slate['scale']) for k in ('min', 'max'))
        for dx in (lo[0], hi[0]):
            for dz in (lo[2], hi[2]):
                east = cx + c*dx + s*dz
                south = cz - s*dx + c*dz
                for step, distance, pitch in [(4,5.4,16), (1,8.5,30.367)]:
                    camera_z = v + step + distance*np.cos(np.radians(pitch))
                    assert u-east + south-camera_z > .4, 'slate cottage in scout approach'
    # Turning back to the square puts the camera northeast of Nara.
    # Keep the awning and its fringe beyond the starting orbit.
    awning, = (o for o in objects if o['shape'].endswith('/awning.glb')
               and o['position'][0] > u and o['position'][2] < v)
    ax, _, az = awning['position']
    assert 12 <= np.hypot(ax-u,az-v) <= 14
    assert walk[v-5:v+1,u:u+8].all()
    # Facing Orin from the north road used to put the eye inside
    # the ridge cottage. Keep the eaves and lit window west of the
    # left edge of the returning camera, and leave the direct walk open.
    rx, _, rz = cottage['position']
    _, sine, _, cosine = cottage['rotation']
    angle = 2*np.arctan2(sine, cosine)
    c, s = np.cos(angle), np.sin(angle)
    wall = collision_mesh(P/cottage['shape']).reshape(-1,3) * cottage['scale']
    assert u+.5-rx-np.max(c*wall[:,0]+s*wall[:,2]) > .5
    assert walk[v:z+1,u].all(), 'lane from the ridge cottage to Orin'
    model = glb(cottage['shape'])
    for part in render_primitives(model):
        box = model['accessors'][part['attributes']['POSITION']]
        lo, hi = (np.multiply(box[k], cottage['scale']) for k in ('min', 'max'))
        for dx in (lo[0], hi[0]):
            for dz in (lo[2], hi[2]):
                east = rx + c*dx + s*dz
                south = rz - s*dx + c*dz
                camera_z = z - 6 - 7*np.cos(np.radians(12))
                assert x-east + camera_z-south > .5, 'ridge cottage in forge approach'
    # Both approaches to Nara use the canopy from the town map.
    north, flag = sorted((o for o in objects if o['shape'].endswith('/scout-pennant.glb')),
                         key=lambda o: o['position'][2])
    bx, _, bz = north['position']
    assert 260 < bx < 269 and 204 < bz < 211
    assert walk[190:220,254:259].all()
    _, s, _, c = north['rotation']
    normal = np.array([2*s*c, 1-2*s*s])
    for point in ((256,192), (256,201), (256,208), (271,215)):
        view = np.subtract(point, (bx,bz))
        assert abs(normal @ view) > .5*np.linalg.norm(view)
    # The marker stands outside the direct walk to the next bend.
    for t in np.linspace(0,1,40):
        cx, cz = 256+9*t, 208+4*t
        assert np.hypot(cx-bx,cz-bz) > 1.7
        assert walk[int(cz),int(cx)]
    assert v < flag['position'][2] < z and abs(flag['position'][0]-x) < 8
    lane = 298
    assert cottage['position'][0] < lane < flag['position'][0]
    assert walk[v:z+1, lane-1:lane+1].all()
    assert walk[z, x:lane+1].all() and walk[v, u:lane+1].all()
    for key in ('ready', 'done'):
        line = labels['vale.q5.' + key]
        assert 'Press I' in line and 'right-click each new piece' in line.lower()
        assert 'north between the cottage and the flag' in line and 'Nara' in line

    fitting = labels[chain[5]['description']]
    assert 'two pack slots' in fitting and 'east forge' in fitting
    wear, route, onward = labels['vale.q5.ready'].split('<br>')
    assert wear.index('Orin') < wear.index('Press I') < wear.index('Right-click')
    assert 'north' in route and 'Nara' in onward and labels['vale.q6.title'] in onward

    # Nara introduces the skill journal and the numbered bar together.
    for key in ('offer', 'description'):
        line = labels['vale.q6.' + key].lower()
        assert line.index('press k') < line.index('drag a bright skill') < line.index('numbered slot')
    offer = labels['vale.q6.offer']
    assert offer.index('numbered slot') < offer.index('Tap its number')
    assert offer.index('east from my awning') < offer.index('across the inner loop')
    assert offer.index('inner loop') < offer.index('gold shell') < offer.index('north of the east road') < offer.index('Press K')
    # The marked clearing is directly across the meadow from Nara.
    # Keep the crossing passable without a detour to the east road.
    camp, = by_id('quest_locations')[305]['points']
    assert u < camp['x'] and abs(v-camp['z']) < 10 and camp['z'] < 256
    east, south = np.linspace((u,v+1),(camp['x'],camp['z']),501).astype(int).T
    assert all(walk[south+i,east].all() for i in (-1,0,1))
    for key in ('q6.summary','q6.active','directions305'):
        line = labels['vale.' + key]
        assert line.index('east') < line.index('Cross the inner loop')
        assert 'Nara’s blue awning' in line
        assert line.index('inner loop') < line.index('gold shell')
        if key == 'directions305':
            assert line.index('inner loop') < line.index('north of the east road')
        else:
            assert line.index('inner loop') < line.index('three bellcap crawlers') < line.index('west to Nara')

    # Turn south at the previous crossing. Check the gap through the
    # white pear rows and the approach to the marked boar clearing.
    for key in ('q7.description','q7.offer'):
        assert 'white pear blossoms' in labels['vale.' + key].lower()
    for key in ('q7.offer','q7.summary','q7.active','directions304'):
        line = labels['vale.' + key].lower()
        assert line.index('go east') < line.index('south at the inner loop') < line.index('blossom') < line.index('cross the east road')
        if key in ('q7.summary','q7.active'):
            assert line.index('east road') < line.index('three reedbank boars') < line.index('return to nara')
    target, = by_id('quest_locations')[304]['points']
    assert (target['x'],target['z']) == (339,335)
    path = [(u,v+1),(326,225),(332,256),(328,312),(335,323),(target['x'],target['z'])]
    for start,end in zip(path,path[1:]):
        east,south = np.linspace(start,end,200).astype(int).T
        assert all(walk[south+j,east+i].all() for i in (-1,0,1) for j in (-1,0,1))



    def posts(name):
        return {tuple(o['position'][::2]) for o in objects
                if o['shape'] == 'obj/blocking/twinlight/' + name + '.glb'}

    # Cross at the shell or follow the blossom south past the east road.
    assert posts('shell-post') == {(333.5,221.5)}
    assert posts('blossom-post') == {(324.5,238.5),(334.5,283.5)}
    for point in posts('shell-post') | posts('blossom-post'):
        x, z = map(int, point)
        assert not walk[z,x] and walk[z-1:z+2,x-1:x+2].sum() == 8

    # The two ram signs stand west of the turn and uphill of the fork.
    assert posts('ram-post') == {(245.5,125.5),(189.5,131.5)}
    assert posts('spire-post') == {(253.5,120.5)}
    for x,z in posts('ram-post') | posts('spire-post'):
        col,row = int(x),int(z)
        assert not walk[row,col] and walk[row-1:row+2,col-1:col+2].sum() == 8

    red = posts('pennant')
    assert red == {(266,251),(272,246),(277,241),(280.5,240.5)}
    # Leave the centre of the view clear as the player approaches
    # Tavi from the east and looks back across the captain's shield.
    for x,z,tx,tz,pitch,reach in [(280.5,237,279,236.1,11,3.45),
                                  (280,237,279,236.1,26,3.7),
                                  (280,238,278.37,237.08,12,3.8)]:
        direction = np.subtract([x,z],[tx,tz])
        offset = reach*np.cos(np.radians(pitch))*direction/np.linalg.norm(direction)
        orbit = np.linspace([x,z], [x,z]+offset, 60)
        for post in red:
            assert np.linalg.norm(orbit-post,axis=1).min() > 1.55
    # At Tavi the camera swings east as the player turns to Pella.
    # Allow space for the lamp bracket and the gilt edge of the cloth.
    player = np.array([278,237])
    away = player - residents[201][::2]
    camera = player + 7.2 * away / np.linalg.norm(away)
    orbit = np.linspace(player,camera,100)
    for post in red:
        assert np.linalg.norm(orbit-post,axis=1).min() > 1.75
    assert posts('west-pennant') == {(245,252),(236,252),(216,252),(211,251)}
    # Look back at Pella from the stones. At lamp height leave
    # space for the whole crossbar on the market side of the road.
    for x,z in [(225,250),(226,251),(225,252),(226,252),(226,253)]:
        away = np.subtract([x,z],residents[201][::2])
        away = away / np.linalg.norm(away)
        orbit = [x,z] + np.linspace(0,8.5*np.cos(.53),80)[:,None]*away
        for post in posts('west-pennant'):
            assert np.linalg.norm(orbit-post,axis=1).min() > 1.65, post
    # Clear the bread stall roof when pointing west across the stones.
    bread, = (o for o in objects if o['shape'].endswith('/bread-canopy.glb')
              and o['position'][0] < 256)
    roof = np.array(bread['position'][::2])
    for x,z,tx,tz,pitch,reach in [(226,251,222,253,29,5.9),
                                  (226,251,222,252,26,5.6),
                                  (226,252,222,252,30.367,8.5)]:
        away = np.subtract([x,z],[tx,tz])
        offset = reach*np.cos(np.radians(pitch))*away/np.linalg.norm(away)
        orbit = [x,z] + np.linspace(0,1,80)[:,None]*offset
        # A 6.37 by 4.6 m canopy needs a 3.93 m radius.
        assert np.linalg.norm(orbit-roof,axis=1).min() > 4.25
    assert walk[240:245,238:243].all()
    # Keep the diagonal from Lio to Sen open between walk samples.
    assert walk[243,235] and walk[243,236] and walk[242,235]
    # Give the camera room for the first two steps away from Pella.
    # Check the rays at cloth height towards both Orin and the tower.
    for heading in ([2,3],[9,1]):
        direction = np.array(heading)/np.linalg.norm(heading)
        for travel in (1.2,2.4):
            player = np.array([221,252])+travel*direction
            centre = player-np.linspace(0,4.0,40)[:,None]*direction
            for post in posts('west-pennant'):
                assert np.linalg.norm(centre-post,axis=1).min() > 1.75, post

    # The ready journal shows one line below the count. The routes
    # meet at the same crossing on the way back to the awning.
    shells, onward = labels['vale.q6.ready'].split('<br>')
    assert shells.index('west') < shells.index('loop') < shells.index('Nara') < shells.index('awning')
    assert labels['vale.q7.title'] in onward
    boars, onward = labels['vale.q7.ready'].split('<br>')
    assert boars.index('north') < boars.index('east road') < boars.index('west') < boars.index('Nara')
    assert labels['vale.q8.title'] in onward

    # Pella faces the market path from Sen. Leave the approach clear
    # of both trunks and crowns when looking down the lane.
    for tree in (o for o in objects if '/lakewood/' in o['shape']):
        x, z = tree['position'][::2]
        assert not (217 < x < 228 and 239 <= z <= 252), (x,z)
    # The two objective buttons show the route out, Location the way back.
    hunt = labels['vale.directions301'].lower()
    home = labels['vale.directions207'].lower()
    assert hunt.index('south') < hunt.index('pella') < hunt.index('west') < hunt.index('lantern')
    assert hunt.index('gold star on blue') < hunt.rindex('south') < hunt.index('skippers')
    # Backing the camera around the player at Tavi’s hand-in used
    # to run through the cottage when looking towards the tower.
    assert walk[226:234,279:287].all()
    # By level opens the same map at Tavi before the first visit.
    # Both approaches meet at Pella for the turn up the footpath.
    assert home.index('tavi') < home.index('west') < home.index('tower') < home.index('skipper pin')
    assert home.index('skipper pin') < home.index('north') < home.index('lantern')
    assert home.index('lantern') < home.index('east') < home.index('pella')
    assert home.index('pella') < home.index('reed stones') < home.rindex('north') < home.index('green cottage')
    # Follow the west road past Pella, turn beside the tall lantern
    # and cross the green to the skipper pin. Check both directions
    # on the shared walk grid.
    light, = (o for o in objects if o['shape'].endswith('/lake-light.glb')
              and 200 < o['position'][0] < 210 and 260 < o['position'][2] < 265)
    assert finds[302]['x'] < min(x for x,z in posts('west-pennant'))
    assert finds[302]['z'] < min(z for x,z in posts('west-pennant'))
    mx, mz = finds[301]['x'], finds[301]['z']
    lane = 207
    assert mx < light['position'][0] < lane < px
    assert pz < 256 < light['position'][2] < mz
    assert walk[pz:257, px].all() and walk[256, lane:px+1].all()
    assert walk[256:mz+1, lane].all() and walk[mz, mx:lane+1].all()

    # The blue cloth on the north lantern should also face travellers
    # coming from Nara. Check the normal against the last three bends.
    light, = (o for o in objects if o['shape'].endswith('/lake-light.glb')
              and o['position'][::2] == [249.5,207])
    _,s,_,c = light['rotation']
    normal = np.array([2*s*c, 1-2*s*s])
    for bend in [(271,215),(265,212),(256,208)]:
        view = np.subtract(bend,light['position'][::2])
        assert -normal @ view > .60*np.linalg.norm(view)

    # From the south, keep the smaller flag off the lantern cloth.
    # Allow for the third-person orbit behind the player at the turn.
    post, = [(x,z) for x,z in posts('road-pennant') if z<230]
    for distance in (7,12,18,25):
        camera = np.array([256,215+distance])
        star = np.subtract(light['position'][::2],camera)
        flag = np.subtract(post,camera)
        assert np.dot(star,flag) < .995*np.linalg.norm(star)*np.linalg.norm(flag)

    # Keep the meadow plants on the soil around Bellrest’s paving.
    for plant in objects:
        if plant['shape'].startswith('obj/decor/banks/'):
            x,_,z = plant['position']
            assert np.hypot(x-256,z-256) >= 14.5, plant

    # Keep the camera clear on the west road, on the walk across the
    # square and when turning to Tavi. Reserve both market trunks.
    market_pears = ((250.5,236.5), (263.5,234.5))
    # The walk from Tavi to Sen runs from (278,237) to (223,239).
    # Leave room for the camera to follow in both directions by the kiosk.
    kx,kz = market_pears[1]
    assert 237 + (278-kx)*2/55 - kz >= 3
    assert walk[235:245,int(kx)].all()
    for x,z in market_pears:
        assert not walk[int(z),int(x)] and walk[237:245,int(x)].all()
    for x,z in ((238,250), (238,262), (273,232), *market_pears):
        tree, = (o for o in objects if o['position'][::2] == [x, z])
        model = glb(tree['shape'])
        tips = (model['accessors'][prim['attributes']['POSITION']]['max'][1]
                for prim in render_primitives(model))
        assert max(tips) * tree['scale'][1] <= 3.5, tree['shape']

    # Leave the line from the smith to the red star on the bell tower
    # open. Keep the flowering pear beside the tea stall and its trunk
    # off the walkable grid.
    ex, ez = 275, 268
    pear, = (o for o in objects if o['position'][::2] == [ex, ez])
    assert pear['shape'].endswith('/lakewood/snow-flower.glb')
    assert not walk[ez-1:ez+1, ex-1:ex+1].any()
    assert walk[260:265, 271:279].all()

    # A name identifies the destination. The second text box gives directions.
    for r in locations:
        hint = labels[r['caption']].strip()
        assert hint and hint != labels[r['description']] and hint != labels[r['name']], r
    assert len({labels[r['caption']] for r in locations}) == len(locations)
    bindings = {r['action']: r['keys'] for r in read('profile/controls/bindings.toml')['bind']}
    assert 'KeyI' in bindings['window:inventory']
    for action, key in [('move_forward','KeyW'), ('turn_left','KeyA'), ('turn_right','KeyD')]:
        assert key in bindings[action], 'Check the movement instructions for Tavi'
    marked = {r['template']:r for r in locations if r.get('map_mark')}
    assert marked.keys()==residents.keys()
    restored = read('profile/ui.toml')['hide_all']['restore']
    assert not any(row['window']=='war_timer' for row in restored)
    desk = (P/'ui/layouts/task_bar_sub.cslayout').read_text()
    assert 'Vale atlas' in desk and 'Weir atlas' not in desk
    chart = read('ui/layouts/world_map.cslayout')['root']
    field, = (r for r in chart['children'] if r['id']=='field')
    area, = (r for r in field['children'] if r['id']=='ground')
    # HUD, contract directions and the full atlas must use the same artwork.
    zone, = rows('zones')
    guide, = rows('quest_maps')
    art, = (r for r in field['children'] if r['id']=='chart')
    assert guide['zones'] == page['minimap_zones'] == [zone['id']]
    assert guide['area'] == page['world']
    assert guide['image'] == zone['minimap'] == art['texture']
    # NQP-045 centres img_point on the projected location. Its tip and
    # the key must agree even when the marker overlaps a road or roof.
    view = {n['id']: n for n in read('ui/layouts/quest_map.cslayout')['root']['children']}
    pin = view['img_point']
    assert pin['texture'] == view['destination_key']['texture'] == view['player_key']['texture']
    assert pin['rect'] == [0,0,64,64] and pin['uv'] == [0,0,128,128]
    assert view['destination_key']['uv'] == [0,0,72,72]
    assert view['player_key']['uv'] == [136,0,184,48]
    with Image.open((P/pin['texture']).with_suffix('.png')) as marks:
        assert marks.size == (256,128) and marks.getpixel((64,64))[3] > 240
        assert min(marks.getpixel((30,30))) > 210
        # Visible pin pixels, measured from the destination tip at
        # the centre of the 128 px tile, drawn at half size.
        pin_z, pin_x = np.nonzero(np.asarray(marks)[:128,:128,3])
        pin_x = (pin_x-64)*.5
        pin_z = (pin_z-64)*.5
    x0,z0,x1,z1 = guide['area']
    l,t,r,b = view['img_map']['rect']
    for location in locations:
        point, = location['points']
        assert location['show_point'] and point['nation'] == 0
        x = l + round((point['x']-x0)*(r-l)/(x1-x0))
        z = t + round((point['z']-z0)*(b-t)/(z1-z0))
        assert l+32 <= x <= r-32 and t+32 <= z <= b-32, location['id']
        if location['template'] == 201:
            # The star sits 17 px northwest of the tip. Allow 7 px
            # for its points and 7 px for the rotating player arrow.
            sx, sz = residents[207][::2]
            player_x = l + round((sx-x0)*(r-l)/(x1-x0))
            player_z = t + round((sz-z0)*(b-t)/(z1-z0))
            assert ((x-17-player_x)**2 + (z-17-player_z)**2) > 14**2

    with Image.open((P/art['texture']).with_suffix('.png')) as image:
        assert art['uv'] == [0,0,*image.size]
    # The key is painted behind the two atlas menus. They must cover it
    # completely without touching the plotted field.
    layers = {child['id']: child for child in chart['children']}
    key = layers['vale_key']
    left,top,right,bottom = key['rect']
    assert left > field['rect'][2]
    for menu in ('grp_finder','grp_page_list'):
        box = layers[menu]
        assert chart['children'].index(box) > chart['children'].index(key)
        l,t,r,b = box['rect']
        assert l <= left < right <= r and t <= top < bottom <= b
    chips = [c for c in key['children'] if c.get('texture') == art['texture']]
    assert len({tuple(c['uv']) for c in chips}) == 11
    # Sen stands southeast of the cottage. Check that its key swatch
    # samples the roof above the market, clear of the resident's marker.
    house, = (o['position'][::2] for o in objects if o['shape'].endswith('/sen-cottage.glb'))
    hx,hz = (2*n-8 for n in house)
    assert [hx-16,hz-16,hx+16,hz+16] in [c['uv'] for c in chips]
    width = area['rect'][2] - area['rect'][0]
    assert (sx*2-hx-11)*width/1024 > style['size']/2
    assert (sz*2-hz-12)*width/1024 > style['size']/2
    title, divider, first = key['children'][:3]
    assert title['rect'][3] <= divider['rect'][1] < divider['rect'][3] <= first['rect'][1]
    # Keep Pella's fringe below Sen's roof and above the pennants.
    mx, mz = indigo['position'][::2]
    mx, mz = 2*mx-10, 2*mz-13
    assert [mx-13,mz-13,mx+13,mz+13] in [c['uv'] for c in chips]
    assert hz+12 < mz-10 < mz+10 < min(2*z-5 for x,z in posts('west-pennant'))
    for actor in (201,207):
        x,_,z = residents[actor]
        assert max(abs(2*x-mx)-13,abs(2*z-mz)-10)*width/1024 > style['size']/2
    # Leave the north edge of the forge clear for Orin's name on hover.
    forge, = (o['position'][::2] for o in objects if o['shape'].endswith('/forge.glb'))
    fx,fz = (2*n+8 for n in forge)
    assert [fx-16,fz-16,fx+16,fz+16] in [c['uv'] for c in chips]
    assert (fz-13-2*smith[1])*width/1024 > style['size']/2
    # The gold key sits below the inn, outside Enna's hover target.
    ex, ez = residents[206][::2]
    inn, = (o for o in objects if o['shape'].endswith('/bank.glb'))
    ix,iz = (2*n+14 for n in inn['position'][::2])
    assert [ix-16,iz-16,ix+16,iz+16] in [c['uv'] for c in chips]
    assert (ix-15-2*ex)*width/1024 > style['size']/2
    assert (iz-12-2*ez)*width/1024 > style['size']/2
    dot, = (c for c in chart['children'] if c.get('texture') == style['image'])
    assert dot['rect'][1] > field['rect'][3] and dot['rect'][2] < left
    # Match the linen roll in the key to the board southwest of Ves.
    vx,vz = residents[204][::2]
    dx,_,dz = clinic['position']
    dx,dz = 2*dx-14,2*dz+14
    assert [dx-16,dz-16,dx+16,dz+16] in [c['uv'] for c in chips]
    assert (2*vx-dx-15)*width/1024 > style['size']/2
    assert (dz-15-2*vz)*width/1024 > style['size']/2
    # The key samples the canopy northeast of Nara, clear of the hover area.
    cx,cz = 2*ax+6,2*az-6
    assert [cx-16,cz-16,cx+16,cz+16] in [c['uv'] for c in chips]
    assert (cx-15-2*scout[0])*width/1024 > style['size']/2
    assert (2*scout[1]-cz-12)*width/1024 > style['size']/2
    # The two trail signs leave room for the player at the fork.
    with Image.open((P/art['texture']).with_suffix('.png')) as image:
        fork_x, fork_z = 2*326, 2*225
        for name, offset, radius, colour, hunt in [
                ('shell-post',(19,29),13,(255,184,44),305),
                ('blossom-post',(-12,10),16,(239,152,29),304)]:
            post, = (o for o in objects if o['shape'].endswith('/'+name+'.glb')
                     and o['position'][2] < 256)
            x,z = [round(2*n)+shift for n,shift in zip(post['position'][::2],offset)]
            assert image.getpixel((x,z+2))[:3] == colour
            assert image.getpixel((x-radius,z))[:3] == (17,37,54)
            # Allow for the corners of each badge and the rotating arrow.
            scale = (view['img_map']['rect'][2]-view['img_map']['rect'][0])/1024
            assert (np.hypot(x-fork_x,z-fork_z)-radius*1.12)*scale > 8
            camp, = by_id('quest_locations')[hunt]['points']
            u = (x-2*camp['x'])*scale
            v = (z-2*camp['z'])*scale
            assert np.maximum(abs(pin_x-u),abs(pin_z-v)).min() > radius*scale+2

        # The two ram signs share one badge, off the west arm of
        # the loop. Test the player arrow at both forks and both pins.
        (a,b),(u,v) = posts('ram-post')
        rx,rz = round(a+u),round(b+v)-20
        assert image.getpixel((rx,rz))[:3] == (255,247,220)
        assert image.getpixel((rx-10,rz))[:3] == (255,207,86)
        for x,z in ((197,140),(256,130)):
            assert (np.hypot(rx-2*x,rz-2*z)-17)*scale > 8
        for hunt in (306,307):
            camp, = by_id('quest_locations')[hunt]['points']
            ram_x = (rx-2*camp['x'])*scale
            ram_z = (rz-2*camp['z'])*scale
            assert np.hypot(pin_x-ram_x,pin_z-ram_z).min() > 17*scale+2

        # The blue turn clears the stall key and points towards
        # the meadow without disappearing under its destination pin.
        x,z = min(posts('west-pennant'))
        u,v = 2*x-19,2*z-10
        assert u+8 < mx-13 and image.getpixel((u,v)) == (136,234,255)
        for point in ((u+4,v+8),(u+8,v+10),(u+12,v+10)):
            assert image.getpixel(point) == (48,143,242)
        camp, = by_id('quest_locations')[302]['points']
        assert camp['z'] < v/2 < z and camp['x'] < x
        tx,tz = (u-2*camp['x'])*scale,(v-2*camp['z'])*scale
        assert np.hypot(pin_x-tx,pin_z-tz).min() > 5*scale+1

        # Each landmark must match the location of its model.
        assert image.getpixel((mx,mz-4)) == (85,64,188)
        assert image.getpixel((mx,mz+3)) == (255,250,237)
        assert image.getpixel((hx,hz-4)) == (68,237,172)
        assert image.getpixel((fx+2,fz-4)) == (255,145,72)
        assert image.getpixel((dx+2,dz-5)) == (255,245,215)
        assert image.getpixel((cx,cz-5)) == (128,239,242)
        assert image.getpixel((ix+9,iz+4)) == (255,190,68)
        # Turn lamps are fixed to the two posts named in directions.
        assert [484,399,514,429] in [c['uv'] for c in chips]
        assert {(203,262.5),(249.5,207)} <= posts('lake-light')
        for x,z in posts('lake-light'):
            marked_turn = (x,z) in {(203,262.5),(249.5,207)}
            assert (image.getpixel((round(2*x),round(2*z))) == (255,248,191)) == marked_turn
        for shape in ('pennant','west-pennant'):
            for x,z in posts(shape):
                assert image.getpixel((2*x,2*z)) == (255,245,191)
    icons = [c['uv'] for c in key['children'] if c.get('texture') == 'ui/twinlight/pennants.ktx2']
    assert icons == [[0,0,64,64],[64,0,128,64]]
    x0,z0,x1,z1 = area['rect']
    # Ensure the hit areas are disjoint at design size, before scaling.
    centres = []
    for actor,location in marked.items():
        x,_,z = residents[actor]
        assert location['kind']=='npc' and location['zone']==1
        assert location['points']==[dict(nation=0,x=x,z=z)]
        u,v = x*(x1-x0)/512,z*(z1-z0)/512
        assert all(max(abs(u-i),abs(v-j))>style['size'] for i,j in centres)
        centres.append((u,v))


def progression(race,job,quests,combat):
    """Follow only guaranteed rewards. No optional fights or party credits."""
    thresholds = {r['level']:r['experience'] for r in rows('levels')}
    items = by_id('items')
    steps = rows('quest_steps')
    nation = race['nation']
    xp,bag = 0,{}
    for q in range(1,11):
        assert quests[q].get('requires',[])==([q-1] if q>1 else [])
        assert quests[q]['level_min']<=q
        step, = [s for s in steps if s['quest']==q and job in s.get('classes',[job])
                 and nation in s.get('nations',[nation])]
        assert step['step']==1
        for kill in step.get('kills',[]):
            target, = kill['templates']
            if target == 302:
                assert kill['item']==4302 and items[411]['icon']=='ui/icons/waxwing-scale.ktx2'
                assert kill['count']==2 and not step.get('needs')
            npc = combat[target]
            xp += kill['count']*npc['experience']
            drops = by_id('drop_tables')[npc['drop_table']]
            assert drops['mode']=='each' and drops['rolls']==1
            for r in rows('drop_entries'):
                if r['table']==drops['id'] and r['kind']=='item' and r['chance']==1000000:
                    i = r['value']
                    bag[i] = bag.get(i,0)+r['count_min']*kill['count']
        for need in step.get('needs',[]):
            i = need['item']
            assert bag[i]>=need['count']
            if need['consume']:
                bag[i] -= need['count']
        if q==3:
            assert bag[410]==1 and items[410]['price']>0 and by_id('shops')[1]['buys']
            del bag[410]
        if q==5:
            kit = [items[r['item']] for r in step['rewards'] if r['kind']=='item' and not r['pick']]
            assert sorted(i['slots'] for i in kit)==[[2],[3]]
            assert all(job in i['classes'] and race['id'] in i['races'] and i['level_min']<=5 for i in kit)
        xp += sum(r['count'] for r in step['rewards'] if r['kind']=='experience')
        if q<10:
            assert xp==thresholds[q],(race['id'],job,q,xp)
        else:
            assert xp<thresholds[q] and bag[415]==bag[416]==0


def targeting():
    from world import RESIDENTS
    import json

    labels = read("strings/en/vale.toml")
    templates = by_id("npc_templates")
    for i,(name,job,_,_) in RESIDENTS.items():
        assert labels[templates[i]["name"]] == f"[{job.title()}] {name}"
    for i in (301,302,304,305,306,307,308):
        actor = templates[i]
        assert labels[actor["name"]].endswith(f" ({actor['level']})")

    # HUD-060 projects precisely four vertices. A second primitive or a
    # tessellated disk would leave part of the mark floating over slopes.
    target = read("profile/hud.toml")["target"]
    raw = (P/target["marker"]).read_bytes()
    size, = struct.unpack_from("<I",raw,12)
    doc = json.loads(raw[20:20+size])
    root, = doc["scenes"][doc["scene"]]["nodes"]
    node = doc["nodes"][root]
    assert "CS_shape" in node["extensions"]
    index = node["children"][target["ring_part"]]
    primitive, = doc["meshes"][doc["nodes"][index]["mesh"]]["primitives"]
    assert doc["accessors"][primitive["attributes"]["POSITION"]]["count"] == 4
    paint = doc["materials"][primitive["material"]]["extensions"]["CS_material"]
    assert not paint["depth_write"] and paint["blend"]["src"] == "src_alpha"
    with Image.open((P/paint["texture"]).with_suffix(".png")) as art:
        assert art.mode == "RGBA" and art.size == (256,256)
        assert art.getpixel((128,128))[3] == art.getpixel((0,0))[3] == 0
        assert art.getpixel((128,22))[3] == 255


def feedback():
    import wave

    # SKC-013. Give unlearned skills a mark distinct from an empty slot.
    icon = read("profile/skills.toml")["window"]["unknown_icon"]
    assert icon == "ui/twinlight/unlearned.ktx2"
    with Image.open((P/icon).with_suffix(".png")) as art:
        assert art.mode == "RGBA" and art.size == (32,32)
        assert art.getchannel("A").getextrema() == (0,255)

    lines = read("profile/ui/items.toml")["tooltip"]["lines"]
    titles = [line for line in lines if line.get("style") == "title"]
    # Orin’s clothes need a level. Highlight that line only below the minimum.
    minimum, = (line for line in lines if "{level_min}" in line.get("text",""))
    assert minimum["when"] == "slots != [] & level_min > 1"
    low,met = minimum["colours"]
    assert low["when"] == "player.level < level_min" and met["when"] == "default"
    assert low["colour"] != met["colour"]
    assert read("profile/ui/items.toml")["iwn"]["loot"]["notice_item_colour"]
    messages = read("strings/en/items.toml")
    # IWN-051 and IWN-063. Quotes are per item, receipts give the whole order.
    assert all('no_sell' not in r.get('flags',[]) for r in rows('items') if r.get('price',0)>0)
    for verb,condition,price in (('bought','ctx = shop_buy','{buy_price}'),
                                 ('sold','ctx = shop_sell & price > 0','{sell_price}')):
        quote, = [line for line in lines if line.get('when')==condition]
        assert price in quote['text'] and 'copper each' in quote['text']
        assert all(field in messages['items.shop.'+verb] for field in ('{item}','{count}','{price}'))
    for key in ("self", "notice", "notice_money"):
        line = messages["items.loot." + key]
        assert "{count" in line and ("{item}" in line) == (key != "notice_money")
        if key != "self":
            assert "{receiver}" in line
    title, = titles
    assert title["text"] == "{name}" and "when" not in title
    palette = title["colours"]
    assert palette[-1]["when"] == "default"
    assert len({r["colour"] for r in palette}) == 4
    assert all(r["colour"] >> 24 == 255 for r in palette)
    assert {r["value"] for r in rows("drop_entries")} == {410,411,413,414,415,416,417}

    labels = read("strings/en/vale.toml")
    tip, turn, market, smith, scout_tip = rows("tips")
    assert tip["quest"] == {"quest": 2, "status": "active"}
    assert tip["title"] == by_id("quests")[2]["title"]
    assert tip["id"] == 2 and turn["id"] == 3
    assert turn["quest"] == {"quest": 1, "status": "ready"}
    assert labels[turn["title"]] == "Turn around"
    # Each travel tip names the next contract only when the previous
    # one has been handed in. XP changes alone must never show it.
    for index, row, quest in [(4, market, 2), (5, smith, 4), (6, scout_tip, 5)]:
        assert row["id"] == index and row["quest"] == {"quest": quest, "status": "done"}
        assert row["title"] == by_id("quests")[quest+1]["title"]
    route = " ".join(labels[key] for key in market["lines"])
    assert route.index("West") < route.index("Pella")
    assert route.index("Pella") < route.index("north") < route.index("Sen")
    route = " ".join(labels[key] for key in smith["lines"])
    assert route.index("east") < route.index("tower") < route.index("right") < route.index("anvil") < route.index("Orin")
    route = " ".join(labels[key] for key in scout_tip["lines"])
    assert route.index("north") < route.index("flag") < route.index("blue awning") < route.index("Nara") < route.index("left")
    directions = " ".join(labels[key] for key in turn["lines"])
    assert directions.index("left edge") < directions.index("Click the road") < directions.index("red pennants")
    assert "red pennants" in directions and "northeast" in directions and "Tavi" in directions
    events = read("profile/effects.toml")["events"]
    effects = by_id("effects")
    def event(name):
        key, = events[name]["ids"]
        row = effects[key]
        return row, read(row["effect"].removesuffix(".cseffect")+".effect.toml")

    signs = set()
    for state in ("available", "ready", "active"):
        _,fx = event("quest_"+state)
        part, = fx["part"]
        assert fx["life"] == part["life"] == 0
        assert part["kind"] == "billboard"
        height = part["billboard"]["height"]
        assert height >= .60 and part["offset"][1]-height/2 > 2.75
        signs.add(part["frames"][0])
    assert len(signs) == 3

    row,fx = event("level_up")
    assert {p["kind"] for p in fx["part"]} == {"billboard", "ground"}
    assert all(p["start_time"]+p["life"] <= fx["life"] for p in fx["part"])
    ring = next(p for p in fx["part"] if p["kind"] == "ground")
    with Image.open((P/ring["frames"][0]).with_suffix(".png")) as image:
        coverage = np.count_nonzero(np.asarray(image.getchannel("A"))) / (image.width*image.height)
        assert .10 < coverage < .50, "Keep the expanding ring hollow"
    sample = by_id("sound")[row["sound"]]
    assert sample["kind"] == "positional"
    with wave.open(str((P/sample["asset"]).with_suffix(".wav"))) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (48000, 1, 2)
        pcm = np.frombuffer(w.readframes(w.getnframes()),"<i2").astype(float)
        assert pcm[0] == pcm[-1] == 0 and 16000 < abs(pcm).max() < 31000
        assert 1 < len(pcm)/48000 <= fx["life"]


def creation_choices(looks):
    import json

    profile = read('profile/looks.toml')
    assert profile['face_slot'] == 'head' and profile['hair_slot'] == 'hair'
    options = set()
    for race in rows('races'):
        look = looks[race['looks']]
        assert look['character'] == race['select_character']
        parts = read(look['character'])['parts']
        classes = [r for r in rows('creation') if r['race'] == race['id']]
        assert len(classes) == 4
        assert all(r['looks'] == race['looks'] and not any(r['parts'][2:4]) for r in classes)
        for slot, field in [('head', 'face'), ('hair', 'hair')]:
            count = race[field + '_count']
            pattern = look[field + '_pattern']
            assert count == 3 and pattern.count('{nn}') == 1
            meshes, skins = set(), set()
            for number in range(count):
                path = P/pattern.replace('{nn}', f'{number:02d}')
                assert path.parent == (P/parts[slot]).parent/'choices'
                data = path.read_bytes()
                if number == 0:
                    assert data == (P/parts[slot]).read_bytes()
                # Compare the binary mesh payload, excluding the material
                # path in the JSON. Renaming a part is not a new hairstyle.
                size = int.from_bytes(data[12:16], 'little')
                glb = json.loads(data[20:20+size])
                meshes.add(data[28+size:])
                material, = glb['materials']
                image = (P/material['extensions']['CS_material']['texture']).with_suffix('.png')
                skins.add(image.read_bytes())
                options.add(path)
            assert len(meshes) == len(skins) == count, (race['id'], slot)
    assert options == set((P/'chr').glob('**/choices/*.part.glb')) and len(options) == 48


def check_catalogue():
    targeting()
    feedback()
    stock = rows('items')
    # A kill display item must never mask a pickup on the following row.
    kills = {k['templates'][0]: k['item'] for step in rows('quest_steps') for k in step.get('kills',[])}
    assert set(kills) == {301,302,304,305,306,307}
    assert not set(kills.values()) & {r['value'] for r in rows('drop_entries')}
    targets = {item['id']:item for item in stock if item['id'] in kills.values()}
    labels = read('strings/en/vale.toml')
    for actor, item in kills.items():
        assert labels[targets[item]['name']].startswith('Defeat ')
        assert targets[item]['icon'] == f'ui/twinlight/targets/{actor}.ktx2'
        with Image.open((P/targets[item]['icon']).with_suffix('.png')) as icon:
            assert icon.size == (32,32) and icon.getpixel((16,16))[3] == 255
    for step in rows('quest_steps'):
        assert not any(r.get('item') in targets for r in step.get('needs',[]) + step['rewards'])
    # A tradeable drop can still be needed for a hand-in. Check the
    # tooltip against the contract and its recipient, including Lio.
    goods = by_id('items')
    # Pella and Ves sell the same dressing. Keep the tooltip in step
    # with the item timer and the self-heal it actually invokes.
    dressing = goods[400]
    skill = by_id('skills')[dressing['use_skill']]
    effect, = (e for e in rows('skill_effects') if e['skill']==skill['id'])
    assert skill['aim']==skill['affects']=='self' and effect['kind']=='spell'
    assert effect['amount']>0 and dressing['use_cooldown']==skill['cooldown']
    effect_text,controls = labels[dressing['description']].split('|',1)
    assert effect_text == f"Restores {effect['amount']} HP. Wait {skill['cooldown']} seconds between uses."
    assert 'Right-click' in controls and 'numbered slot' in controls
    for step in rows('quest_steps'):
        for need in step.get('needs',[]):
            if need['kind'] != 'item':
                continue
            title,handoff,first,turn = labels[goods[need['item']]['description']].split('|')
            # Both legs of the return fit on the item card.
            assert max(len(first),len(turn)) <= 42
            if need['item'] == 410:
                assert 'west road' in first and turn.index('Pella') < turn.index('north to Sen')
            elif need['item'] == 415:
                assert 'north road' in first and turn.index('lamp') < turn.index('east to Nara')
            else:
                assert 'south past both loops' in first and 'Bellrest square' in turn
            assert title == labels[f"vale.q{step['quest']}.title"]
            name = labels[f"vale.actor{step['npc']}"].split('] ')[-1]
            assert need['count'] == 1 and need['consume']
            assert handoff.startswith(f'Give one to {name} at the ')
    assert all(r.get('level_min',0)<=10 for r in stock)
    services = by_id('item_services')
    assert {r['key'] for r in services.values()} == {'temper','hatch'}
    assert set(read('profile/ui/items.toml')['iwn']['services']) == {r['key'] for r in services.values()}
    assert {r['service'] for r in rows('service_recipes')} == set(services)
    models = {r['model'] for r in stock if r.get('model')}
    models.update(r['plug_model'] for r in rows('clan_cloaks') if r.get('plug_model'))
    appearances = rows('item_looks')
    assert models == {r['model'] for r in appearances}
    # Each upper and lower garment has a wearable preview for its body.
    garments = {r['part'] for r in appearances if 'part' in r}
    previews = set()
    for view in (P/'chr').rglob('worn.cschr'):
        parts = read(view)['parts']
        for slot in ('upper','lower'):
            path = view.parent / (slot + '.part.glb')
            assert path.is_file() and P/parts[slot] == path, view
            previews.add(parts[slot])
    assert garments == previews, garments ^ previews
    for r in stock:
        if 'icon' in r:
            assert (P/Path(r['icon']).with_suffix('.png')).is_file()
    looks = by_id('looks')
    assert len(looks) == len(rows('looks')), 'duplicate appearance ID'
    templates = by_id('npc_templates')
    keeper = templates[205]['look']
    scout = templates[217]['look']
    assert looks[keeper]['character'] == 'npc/bell-keeper/resident.cschr'
    assert looks[scout]['character'] == 'npc/quest-giver/resident.cschr'
    creation_choices(looks)
    template_looks = {r['look'] for r in rows('npc_templates')+rows('forms')}
    assert set(looks)==template_looks|{r['looks'] for r in rows('races')}
    assert set(read('profile/controls/controls.toml')['move']['npc_never_collide'])<=set(looks)
    takes = set()
    for binding in read('profile/entities/bindings.toml')['binding']:
        if 'looks' in binding:
            group = set(binding['looks'])
            assert group and group <= set(looks)
            if keeper in group or scout in group:
                assert {keeper, scout} <= group
                takes.add(binding['action'])
    assert {'idle', 'talk'} <= takes
    required = {looks[i]['character'] for i in template_looks}
    assert required=={f.relative_to(P).as_posix() for f in (P/'npc').rglob('*.cschr')}
    scene = read('zones/twinlight.zone.toml')
    soundscape(scene)
    # Check the active sky, weather and water against the source catalogue.
    zone, = rows('zones')
    env = read(zone['environment'])
    sky, weather = env['sky'], env['weather']
    textures = {sky[k] for k in ('sun_disc','sun_glow','sun_flare','moon')}
    textures.update(sky['clouds'], weather['petal_textures'])
    textures.add(weather['snow_texture'])
    terrain = read(Path(scene['terrain']).with_suffix('.terrain.toml'))
    textures.update(pool['texture'] for pool in terrain['water'])
    expected = {Path(zone['environment'])} | {Path(t).with_suffix('.png') for t in textures}
    actual = {f.relative_to(P) for f in (P/'environment').rglob('*')
              if f.is_file() and f.name!='provenance.toml'}
    assert expected == actual, sorted(actual ^ expected)
    placed = {o['shape'] for o in scene['objects']}
    # Runtime bundles and player stalls can appear anywhere on the walk.
    spawned = {read('profile/items.toml')['ground']['model']}
    spawned.update(style['model'] for style in read('profile/ui/stalls.toml')['mch']['stall']['styles'])
    assert placed | spawned == {f.relative_to(P).as_posix() for f in (P/'obj').rglob('*.glb')}
    tracks = {r['id']:Path(r['asset']).with_suffix('.wav') for r in rows('sound') if r['kind']=='music'}
    assert set(tracks)=={r['music_town'] for r in rows('zones')}|{r['music'] for r in rows('story_scenes')}
    assert set(tracks.values())=={f.relative_to(P) for f in (P/'music').rglob('*.wav')}
    guide = read('strings/en/guide.toml')
    pages = by_id('help_pages')
    topics = by_id('help_topics')
    assert set(pages)==set(range(1,7))
    root, = (r for r in topics.values() if 'parent' not in r)
    assert root['kind']=='menu' and len(topics)==1+len(pages)
    for i,page in pages.items():
        topic = topics[10+i]
        assert topic['kind']=='page' and topic['parent']==root['id'] and topic['order']==i
        assert guide[topic['title']]==guide[page['title']]
        assert guide[topic['body']]==guide[page['body']].replace('|','<br>')
    assert not any(k.startswith(('guide.route','guide.recruit','guide.dispatch')) for k in guide)
    print(f"Checked {len(looks)} active looks, {len(required)} NPCs and {len(pages)} guide pages.")


def check():
    check_catalogue()
    # Recompute the CHR-051 rows from each rig. All four levels must
    # follow the same distance policy, including the smallest fauna.
    from assetlib import lod_thresholds
    for path in P.rglob('*.cschr'):
        rig = read(path)
        assert rig['lod']['thresholds']==lod_thresholds(rig['skeleton']), path
    zone, = rows("zones")
    assert zone['zone']=="zones/twinlight.cszone"
    assert by_id('hostility')[zone['hostility']]['players']=='never'
    assert len(list((P/'zones').glob('*.zone.toml')))==1
    assert len(list((P/'zones').glob('*.cszsrv')))==1
    server = read(zone['server'])
    assert not any(server.get(k) for k in ('warp','object','exit'))
    events = {e['id']:e for e in read(server['events'])['event']}
    scripts = {s['quest']:s['complete_event'] for s in rows('quest_scripts')}
    chain = by_id('quests')
    assert scripts.keys() == chain.keys()
    assert len(scripts) == len(events) and set(scripts.values()) == events.keys()
    # Completion messages belong to the player who handed in. They
    # should match the next actual giver and title in the chain.
    from world import RESIDENTS
    labels = read('strings/en/vale.toml')
    notice = read('profile/hud.toml')['notices']['next_contract']
    assert notice['show']=='chat' and notice['channel']=='say'
    for i in range(1, 10):
        event = events[scripts[i]]
        action, = event['do']
        assert not event['when'] and action['op']=='notice'
        assert action['kind']=='next_contract' and action['to']=='self'
        hint = labels[action['text']]
        giver, = chain[i+1]['giver']
        assert RESIDENTS[giver['template']][0] in hint
        assert labels[chain[i+1]['title']] in hint and len(hint)<=54
    event = events[scripts[10]]
    action, = event['do']
    assert action==dict(op='story_scene',scene=21,to='self') and not event['when']
    scene = by_id('story_scenes')[action['scene']]
    assert by_id('sound')[scene['music']]['asset']=='music/twinlight/two-pulls.opus'
    assert len(scene['captions'])==2
    # BLC-042 measures the closing delay from the end of the last caption.
    assert read('profile/ui/boards.toml')['blc']['story']['fill'] is True
    assert scene['close_after']==2.5
    # BLC-042 scales the two visible windows as a single centred frame.
    # Keep them adjacent so the whole picture and the Escape hint fit.
    picture = read('ui/layouts/story_top.cslayout')
    banner = read('ui/layouts/story_bottom.cslayout')
    assert picture['design_size'] == banner['design_size'] == [1024,768]
    strip = banner['root']
    assert strip['rect'] == [0,0,1024,128]
    assert picture['root']['rect'] == [0,128,1024,768]
    x0,y0,x1,y1 = strip['rect']
    hint, = (node for node in strip['children'] if node['id']=='txt_skip')
    left,top,right,bottom = hint['rect']
    assert 0<=left<right<=x1-x0 and top<bottom<=y1-y0
    # Also preserve the hint in the cropped strip if fill is switched off.
    for quarters in range(4,13):
        height = ((y1-y0)*quarters+2)//4
        visible = height*scene['top_visible']//100
        assert height-visible<=(top*quarters+2)//4, quarters/4
    assert hint['kind']=='text' and 'Esc' in hint['text']['literal']
    assert not read('profile/world/helper.toml')['town']['points']
    war = read('profile/war.toml')
    assert not any(war.get(k) for k in ('war','castle','duel','arena','clan_battle'))
    assert not read('profile/wkc.toml')['wkc'].get('war_map')
    assert read('profile/terrain.toml')['fixed_detail']==7
    starts = {r['nation']:r['zone'] for r in read('profile/characters.toml')['start']}
    assert starts == {1:zone['id'],2:zone['id']}
    races = rows('races')
    assert len(races)==8 and all(starts[r['nation']]==zone['id'] for r in races)
    for nation in rows('nations'):
        front = read(nation['select_scene'])
        assert front['zone']==zone['zone']
        for slot in front['slots']:
            x,y,z = slot['position']
            assert y==12 and 56<x<456 and 56<z<456
    for table in ('nation_homes','respawn_points'):
        assert {(r['nation'],r['zone']) for r in rows(table)}==set(starts.items())

    raw = (P/server['walk_grid']).read_bytes()
    assert struct.unpack_from('<3f3I',raw,40)==(0,0,1,512,512,0)
    walk = np.frombuffer(raw,'u1',offset=64).reshape(512,512)
    check_walk(server, walk)
    # The camera looks back through the east hip of the smithy on
    # the path to the moths. Check in local metres, facing east.
    from check_reach import collision_mesh, crossings
    # The working anvil takes a single cell south of the smith.
    # Keep both the east road and the turn towards Nara open.
    anvil, = (o for o in read('zones/twinlight.zone.toml')['objects'] if o['shape'].endswith('/twinlight/anvil.glb'))
    assert anvil['position'][::2] == [298.5,262.5]
    assert not walk[262,298] and walk[261:264,297:300].sum()==8
    assert walk[254:260,291:301].all()
    bounds = collision_mesh(P/anvil['shape']).reshape(-1,3)
    assert bounds[:,1].min() < 0 and 1.12 <= bounds[:,1].max() <= 1.15
    forge = collision_mesh(P/'obj/blocking/stillmere/forge.glb')
    offset = 8.5*np.array([np.cos(.53),np.sin(.53),0])
    for x in (-11,-12):
        assert crossings(np.array([x,1.3,-1]),offset,forge)
    assert not crossings(np.array([-11,1.3,-5.5]),offset,forge)
    # Leave the final metre out of the probe so a late hit fails.
    for x in np.arange(-12.5,-10.9,.25):
        assert crossings(np.array([x,1.6,-1]),offset*(7.5/8.5),forge)
    # Turning north from the smith or across the anvil yard used to
    # put the canopy between the camera and the traveller. Probe both
    # sight lines up to one metre before the chosen camera distance.
    for x, z, dx, dz, pitch, length in [(1,13,3,-13,13,7.5), (-1,9,2,-3,30,4.1)]:
        angle = np.radians(pitch)
        step = np.cos(angle)/np.hypot(dx,dz)
        behind = np.array([dx*step,np.sin(angle),dz*step])
        for height in (1.3, 1.6):
            assert crossings(np.array([x,height,z]), (length-1)*behind, forge)
    # Sight lines under the canopy and outside both ends stay open.
    assert not crossings(np.array([2,1.3,9]), np.array([0,.6,-4]), forge)
    for x in (-1.25, 6.8):
        assert not crossings(np.array([x,1.3,10]), np.array([0,1.6,-4]), forge)
    # The market path starts just in front of Sen's gable.
    cottage = collision_mesh(P/'obj/blocking/reeds/sen-cottage.glb')
    back = np.array([0,offset[1],-offset[0]])
    assert crossings(np.array([0,1.6,9.2]),back*(7.5/8.5),cottage)
    assert not crossings(np.array([3.5,1.3,8.5]),back,cottage)
    # Turn away from Pella's counter at the default pitch, then lower
    # the camera while walking south-east under the edge of the awning.
    stall = collision_mesh(P/'obj/blocking/village/dyers-stall.glb')
    assert crossings(np.array([-.66,1.3,4.19]),back,stall)
    low = np.radians(18)
    assert crossings(np.array([-.77,1.3,4.89]),7*np.array([0,np.sin(low),-np.cos(low)]),stall)
    assert not crossings(np.array([3.5,1.3,4.19]),back,stall)
    # From the turn at (220, 252), look east toward Pella with a short
    # camera. Test both stacks and leave the last metre out (ZON-046).
    low = np.radians(10)
    for side in (-1,1):
        origin = np.array([side*1.25,1.3,3.38])
        behind = np.array([side*.287*np.cos(low),np.sin(low),-.958*np.cos(low)])
        assert crossings(origin, 2.7*behind, stall)
    assert not crossings(np.array([0,1.3,3.38]),np.array([0,.45,-2.6]),stall)
    assert not any(b.any() for b in (walk[:56],walk[-56:],walk[:,:56],walk[:,-56:]))
    x,y,z = server['start']['position']
    seen = reachable(walk,(x,z))
    assert 125000 < len(seen) == walk.sum() <= 400*400
    for axis in np.nonzero(walk):
        assert (axis.min(),axis.max())==(56,455)
    # The outer ring is visible but unreachable. Keep crags, trees and
    # distant roofs beyond the collision wall as well as inside the Vale.
    rim = {o['shape'].split('/')[2] for o in read('zones/twinlight.zone.toml')['objects']
           if any(v<56 or v>=456 for v in o['position'][::2])}
    assert {'village','woodlot','limescar'} <= rim
    # Sample every metre of both loops, the ridge approaches and all four spokes.
    for path in ROADS:
        for (x,z),(u,v) in zip(path,path[1:]):
            n = max(1,abs(u-x),abs(v-z))
            for j in range(n):
                a,b = round(x+(u-x)*j/n),round(z+(v-z)*j/n)
                assert walk[b-1:b+2,a-1:a+2].all(),(a,b)
    terrain = read('terrain/twinlight.terrain.toml')
    assert terrain['samples_per_side']==513 and terrain['cell_size']==1
    assert len([t for t in terrain['tile_textures'] if '/reach-ground/' in t])>=12
    heights = np.asarray(Image.open(P/terrain['height']['image']))* (64./65535)
    assert min(heights[0].min(),heights[-1].min(),heights[:,0].min(),heights[:,-1].min())>40
    # The camera crosses these two cells at the bends in the orchard.
    orchard = read('zones/twinlight.zone.toml')['objects']
    for shape,px,pz in [('arched-bough',325.5,321.5),
                        ('arched-bough',338.5,319.5),('burnt-tip',335.5,316.5)]:
        tree, = (o for o in orchard if o['position'][::2]==[px,pz])
        assert tree['shape'].endswith('/'+shape+'.glb') and max(tree['scale'])<=.55
        u,v = int(px),int(pz)
        assert not walk[v,u] and walk[v-1:v+2,u-1:u+2].sum()==8
    # The flowering trees on the way back from Ves and Enna stay
    # outside the line of sight to the square.
    for shape,px,pz,scale in [('late-bloom',249.5,272.5,.66),
                              ('white-crook',262.5,286.5,.59)]:
        tree, = (o for o in orchard if o['position'][::2]==[px,pz])
        assert tree['shape'].endswith('/'+shape+'.glb') and max(tree['scale'])<=scale
        assert not walk[int(pz),int(px)]
    # Keep the full-grown pears framing the path through the orchard.
    for px,pz,yaw in [(333,314,115),(326,314,150)]:
        tree, = (o for o in orchard if o['position'][::2]==[px,pz])
        assert tree['shape'].endswith('/late-bloom.glb') and min(tree['scale'])>1.15
        assert np.isclose(tree['rotation'][1], np.sin(np.radians(yaw)/2))
        assert np.isclose(tree['rotation'][3], np.cos(np.radians(yaw)/2))
        assert not walk[pz,px-1]
    # Keep both gaps around the northern row of flowering pears clear.
    # The camera looks over them from the edge of the boar clearing.
    assert walk[315:319,338:350].all()
    assert walk[322:325,337:349].all()
    # From the east road look northwest into the Bellcap clearing.
    assert walk[238:250,369:377].all()
    # The broken ring branches west before the final climb to Split Crown.
    from land import OUTER, RIDGE
    crossing, fork = OUTER[0], RIDGE[0]
    assert crossing==(256,130) and fork==(197,142)
    point, = by_id('quest_locations')[306]['points']
    assert point['x'] < fork[0] < crossing[0] and point['z'] < fork[1]
    assert heights[point['z'],point['x']] > heights[fork[1],fork[0]]
    words = read('strings/en/vale.toml')
    # Both ridge hunts leave the scout by the lamp. They split at
    # the outer loop, where the first turns west and the last goes on.
    collect = take_all_caption()
    for quest,place in ((9,306),(10,307)):
        # First light starts at Nara but the clapper goes to Lio.
        journal = words[chain[quest]['description']]
        recipient = 'Nara' if quest==9 else 'Lio'
        landmark = 'northeast awning' if quest==9 else 'bell tower'
        assert recipient in journal and landmark in journal
        # A kill alone does not supply the item. Match the bundle
        # instruction to the button that collects it in the field.
        offer = words[f'vale.q{quest}.offer']
        assert offer.index('Right-click') < offer.index('bundle') < offer.index('Choose '+collect)
        for field in ('summary','active'):
            line = words[f'vale.q{quest}.{field}']
            item = 'bell pin' if quest == 9 else 'dawn clapper'
            assert line.index('Loot') < line.index(item) < line.index(recipient)
        keys = [f'q{quest}.{part}' for part in ('offer','summary','active')]
        for key in [*keys,f'directions{place}']:
            line = words['vale.'+key].lower()
            assert line.index('west') < line.index('lamp') < line.index('north road')
            if quest == 10:
                assert line.index('north road') < line.index('both loops') < line.index('split crown')
                if key in ('q10.offer','directions307'):
                    assert 'twin peaks' in line
            else:
                assert 'horn' in line and 'uphill' in line
    for key in ('q9.offer','q9.summary','directions306'):
        line = words['vale.'+key].lower()
        assert line.index('north road') < line.index('west at the outer loop') < line.index('fork')
    # Location opens the recipient, including on the way home from
    # the ridge. Keep the village landmarks for the earlier visits.
    scout_map = words['vale.directions217']
    assert 'north of the forge' in scout_map and 'red pennants past Tavi' in scout_map
    assert scout_map.index('east') < scout_map.index('lamp') < scout_map.index('north road')
    # From Orin the player is looking north. Stop short of the blue
    # awning and look left, where the atlas places the scout.
    assert 'southwest of the blue awning' in scout_map
    scout_x, _, scout_z = next(s['position'] for s in server['spawn'] if s['template']==217)
    blue, = (o for o in read('zones/twinlight.zone.toml')['objects']
             if o['shape'].endswith('/stillmere-streets/awning.glb'))
    bx, _, bz = blue['position']
    assert scout_x < bx and scout_z > bz
    tower_map = words['vale.directions205']
    assert 'north of the bell tower' in tower_map and 'Right-click Lio' in tower_map
    assert tower_map.index('Split Crown') < tower_map.index('south') < tower_map.index('both loops')
    # Follow First light from the north crossing onto the slate apron.
    # The public roads and the narrow trail both stop outside the camp.
    crown, = (s for s in server['spawn'] if s['template']==307)
    cx,_,cz = crown['position']
    left,top,right,edge = crown['confine']
    assert (cx,cz,edge)==(256,103,111)
    assert walk[cz:131,cx-1:cx+2].all()
    z,x = np.mgrid[:513,:513]
    soil,_ = materials(x,z,heights)
    trail = soil==NAMES.index('pale-road')
    assert trail[edge+2:131,cx].all()
    assert not trail[top:edge+1,left:right+1].any()
    # Follow the worn lane from Orin, past the east wall of the
    # cottage and up to Nara. Leave a clear step to either side.
    steps = [(296,256),(297,251),(298,248),(298,244),(297,238),(296,229),(293,222)]
    for a,b in zip(steps,steps[1:]):
        u,v = np.rint(np.linspace(a,b,40)).astype(int).T
        assert trail[v,u].all()
        assert all(walk[v,u+i].all() for i in (-1,0,1))
    # Keep the worn route to Nara clear of the slate cottage and ladder.
    from land import SCOUT_LANE
    for a,b in zip(SCOUT_LANE,SCOUT_LANE[1:]):
        u,v = np.rint(np.linspace(a,b,60)).astype(int).T
        assert trail[v,u].all(), (a,b)
        assert all(walk[v+j,u+i].all() for i in (-1,0,1) for j in (-1,0,1))
    # The next two hunts share the first stretch across the meadow.
    steps = [(293,222),(299,223),(304,222),(311,222),(319,225),(326,225)]
    for a,b in zip(steps,steps[1:]):
        u,v = np.rint(np.linspace(a,b,40)).astype(int).T
        assert trail[v,u].all()
        assert all(walk[v+i,u].all() for i in (-1,0,1))
    # Shell lesson continues into the woods across the inner loop.
    # Stop before the flowers and leave the Bellcap camp unpaved.
    camp, = by_id('quest_locations')[305]['points']
    cx,cz = camp['x'],camp['z']
    left,top,right,edge = next(s['confine'] for s in server['spawn']
                               if s['template']==305 and s['confine'][0]<=cx<=s['confine'][2]
                               and s['confine'][1]<=cz<=s['confine'][3])
    assert not trail[top:edge+1,left:right+1].any()
    steps = [(326,225),(334,227),(339,228),(346,226),(350,226),(355,228)]
    for a,b in zip(steps,steps[1:]):
        u,v = np.rint(np.linspace(a,b,40)).astype(int).T
        assert trail[v,u].all(), (a,b)
        assert all(walk[v+i,u].all() for i in (-1,0,1))
    # The orchard track leaves the southbound loop at the east road.
    # Keep the gap between the pear trunks open and the pen unpaved.
    point, = by_id('quest_locations')[304]['points']
    cx,cz = point['x'],point['z']
    left,top,right,edge = next(s['confine'] for s in server['spawn']
                               if s['template']==304 and s['confine'][0]<=cx<=s['confine'][2]
                               and s['confine'][1]<=cz<=s['confine'][3])
    assert not trail[top:edge+1,left:right+1].any()
    steps = [(332,256),(330,272),(330,278),(328,286),(328,292),
             (330,298),(329,305),(328,312),(335,323)]
    for a,b in zip(steps,steps[1:]):
        u,v = np.rint(np.linspace(a,b,80)).astype(int).T
        assert trail[v,u].all(), (a,b)
        assert all(walk[v,u+i].all() for i in (-1,0,1)), (a,b)
    # Market day and Reed silk both go south from the green cottage.
    # Keep the stall grasses and the flowers off the worn centre.
    steps = [(224,239),(224,243),(225,247),(225,250),(224,252),(223,255)]
    for a,b in zip(steps,steps[1:]):
        u,v = np.rint(np.linspace(a,b,40)).astype(int).T
        assert trail[v,u].all(), (a,b)
        assert all(walk[v,u+i].all() for i in (-1,0,1))
    for plant in read('zones/twinlight.zone.toml')['objects']:
        px,_,pz = plant['position']
        if 221 <= px <= 227 and 240 <= pz <= 251 and plant['shape'].startswith('obj/decor/'):
            assert not trail[round(pz),round(px)], plant['shape']
    # From the west road, turn north by the pennant or south by
    # the lamp. Leave grass under the moths and the reed skippers.
    for actor, steps in (
            (302, [(210,256),(208,251),(208,248),(208,245),(208,243)]),
            (301, [(206,256),(208,261),(208,265),(207,269),(205,270)])):
        point, = by_id('quest_locations')[actor]['points']
        cx,cz = point['x'],point['z']
        left,top,right,edge = next(s['confine'] for s in server['spawn']
                                   if s['template']==actor and s['confine'][0]<=cx<=s['confine'][2]
                                   and s['confine'][1]<=cz<=s['confine'][3])
        assert not trail[top:edge+1,left:right+1].any(), actor
        for a,b in zip(steps,steps[1:]):
            u,v = np.rint(np.linspace(a,b,40)).astype(int).T
            assert trail[v,u].all(), (a,b)
            assert all(walk[v,u+i].all() for i in (-1,0,1)), (a,b)
    # Approach the north road from the east, just south of the moths.
    lamps = [o['position'][::2] for o in read('zones/twinlight.zone.toml')['objects']
             if o['shape'].endswith('/lake-light.glb')]
    assert (249.5,207) in map(tuple,lamps)
    steps = [(292,222),(287,217),(279,215),(271,215),(265,212),(256,208),(256,181)]
    for a,b in zip(steps,steps[1:]):
        u,v = np.rint(np.linspace(a,b,60)).astype(int).T
        assert trail[v,u].all(), (a,b)
        assert all(walk[v+j,u+i].all() for i in (-1,0,1) for j in (-1,0,1))
    # The broken ring turns off the ridge road at the western fork.
    # Keep a continuous strip to the camp edge and the clearing unpaved.
    ram, = (s for s in server['spawn'] if s['template']==306 and s['confine'][0]==175)
    left,top,right,edge = ram['confine']
    assert not trail[top:edge+1,left:right+1].any()
    steps = [(197,140),(191,129),(194,117),(183,113)]
    for a,b in zip(steps,steps[1:]):
        u,v = np.rint(np.linspace(a,b,40)).astype(int).T
        assert trail[v,u].all() and walk[v,u].all()
    pathmask = np.asarray(roads())>0
    # Keep the centres of all four inner junctions clear of plantings.
    core = np.asarray(roads(-1))>0
    for plant in read('zones/twinlight.zone.toml')['objects']:
        if not plant['shape'].startswith('obj/decor/'):
            continue
        px,_,pz = plant['position']
        for east,south in ((256,181),(332,256),(256,330),(180,256)):
            if np.hypot(px-east,pz-south) < 12:
                assert not core[round(pz),round(px)], plant
    templates = by_id('npc_templates')
    hud = read('profile/hud.toml')
    rule, = hud['relation']['neutral_types']
    assert rule['zones']==[1] and rule['nations']==[0] and set(rule['uses'])=={'target','name'}
    colours = {r['when']:r['colour'] for r in hud['plate']['npc_colours']}
    assert colours['npc_neutral']==0xff83efb0 and colours['npc_enemy']==0xffff8080
    actors = set()
    for spawn in server['spawn']:
        tid = spawn['template']
        actors.add(tid)
        assert (templates[tid].get('type',0)>=rule['min_type']) == (templates[tid]['kind']=='npc')
        if templates[tid]['kind']=='npc':
            x,y,z = spawn['position']
            assert (x,z) in seen and abs(y-heights[z,x]) < .01
            assert not templates[tid].get('nation')
        else:
            l,t,r,b = spawn['confine']
            assert walk[t:b+1,l:r+1].all()
            # Keep the south approach clear of enemies behind the cottages.
            # A traveller starting down the main road should reach the
            # orchard before the first clearing comes within targeting range.
            dx = max(l-256,0,254-r)
            dz = max(t-276,0,274-b)
            assert dx*dx+dz*dz > 40**2, (tid,l,t)
            assert not pathmask[t:b+1,l:r+1].any(),(tid,l,t)
    atlas(server['spawn'], walk)
    menus = by_id('npc_menus')
    combat = by_id('npc_combat')
    for tid,action in ((201,'shop'),(203,'repair'),(204,'shop'),(206,'storage'),(217,'party_board')):
        assert tid in actors and any(c['action']==action for c in menus[combat[tid]['menu']]['choices'])
    # A resident with both talk paths should name the two actual buttons
    # leading from the contract list to the service.
    captions = read('strings/en/vale.toml')
    # The shop layout is shared with Ves, who sells dressings but buys nothing.
    shops = by_id('shops')
    assert read('profile/items.toml')['shop']['sell_divisor'] == 2
    buyers = [captions[menu['title']] for menu in menus.values()
              for c in menu['choices'] if c['action']=='shop' and shops[c['arg']]['buys']]
    assert buyers == ['[Merchant] Pella']
    messages = read('strings/en/items.toml')
    assert 'copper' in messages['items.code.not_enough_money']
    assert read('profile/ui/items.toml')['iwn']['shop'].get('right_click_buy', True)
    refusal = messages['items.code.shop_sell.wrong_state']
    assert 'Pella' in refusal and 'west market' in refusal
    shop = read('ui/layouts/shop.cslayout')['root']['children']
    for prefix,hint in (('bag','Buy · right-click or drag'),('a_slot','Drag to sell (Pella only)')):
        cue, = [n['rect'] for n in shop if n.get('text',{}).get('literal')==hint]
        cells = [n['rect'] for n in shop if n['id'].startswith(prefix+'_')]
        assert min(c[0] for c in cells) <= cue[0] < max(c[2] for c in cells) <= cue[2]
        assert cue[3] < min(c[1] for c in cells)
    nqp = read('profile/ui/quests_party.toml')['nqp']
    guide = read('strings/en/guide.toml')
    board = read('profile/quests_party.toml')['board']
    assert board['page_size'] == nqp['board']['rows']
    assert board['level_bands'] == [[1,5],[6,10]]
    assert [guide[k] for k in nqp['board']['level_texts']] == [
        guide['guide.board.all'], *(f"Lv {lo}–{hi}" for lo,hi in board['level_bands'])]
    board_window = read('ui/layouts/party_board.cslayout')['root']
    parts = {c['id']:c for c in board_window['children']}
    for kind in ('kind','zone','level'):
        popup = parts['filter_'+kind]
        assert popup['hidden'] and popup['rect'][::2] == parts['btn_'+kind]['rect'][::2]
        assert popup['rect'][2] < parts['btn_search']['rect'][0]
        assert any(c['id']=='list_'+kind and c['kind']=='list' for c in popup['children'])
    heading = parts['heading']
    choice, = [c for c in menus[combat[217]['menu']]['choices'] if c['action']=='party_board']
    assert heading['text']['literal'] == captions[choice['label']]
    # Two by two can be handed in immediately, including by solo players.
    board_key, = [b for b in read('profile/controls/bindings.toml')['bind']
                  if b['action']=='window:party_board']
    assert board_key['keys'] == ['KeyP']
    lesson, = [r for r in rows('quest_steps') if r['quest']==8]
    assert lesson['npc']==217 and not lesson.get('kills') and not lesson.get('needs')
    for field in ('offer','description','summary','active'):
        line = captions['vale.q8.'+field]
        assert 'Press P' in line and captions[choice['label']] in line and 'solo' in line
    report, onward, hint = captions[lesson['text_ready']].split('<br>')
    assert 'alone' in report and 'Nara' in report
    assert captions['vale.q9.title'] in onward and 'bell pin' in hint
    more = nqp['quests']['more']
    business = read('strings/en/quests.toml')[more]
    # The two trophies go to different people on separate trips.
    board, pin, clapper = read('strings/en/guide.toml')['guide.page6.body'].split('|')
    assert board.index('Press P') < board.index(captions[choice['label']]) < board.index('Nara')
    assert board.index('blue awning') < board.index(business) < board.rindex(captions[choice['label']])
    assert pin.index('Each traveller') < pin.index('bell pin') < pin.index('east') < pin.index('lamp')
    assert pin.index('canopy flag') < pin.index('Nara') < pin.index(captions['vale.q10.title'])
    assert clapper.index('Hushback') < clapper.index('each') < clapper.index('dawn clapper')
    assert clapper.index('south') < clapper.index('both loops') < clapper.index('Lio') < clapper.index('bell tower')
    assert 'alone' in clapper
    panel = read('ui/layouts/npc_menu.cslayout')['root']
    controls = {c['id']:c for c in panel['children']}
    assert controls['Text_Title']['kind']=='text' and controls['btn_close']['kind']=='button'
    for actor,menu in menus.items():
        assert menu['window']==panel['id']
        service, = menu['choices']
        button = controls[service['control']]
        caption = controls[service['label_control']]
        assert button['kind']=='button' and caption['kind']=='text'
        assert button['hidden'] and caption['hidden']
        assert button['rect'][1::2]==caption['rect'][1::2]
        if actor in (201,203,217):
            assert combat[actor]['talk']=='auto'
            greeting = captions[combat[actor]['quest_text']]
            assert business in greeting and captions[service['label']] in greeting
    # Contract access must work before entering a service menu.
    dispatch = read('profile/world/quests_party.toml')['quests']
    assert dispatch.get('npc_first','always')=='always'
    assert dispatch.get('npc_more', True) is True
    assert dispatch['npc_list_done'] is False
    quests = by_id('quests')
    for n in starts:
        done = set()
        for q,row in quests.items():
            assert set(row.get('requires',[]))<=done
            assert not row.get('nations') and all(g['template'] in actors for g in row['giver'])
            steps = [s for s in rows('quest_steps') if s['quest']==q and n in s.get('nations',[1,2])]
            assert steps and all(s['npc'] in actors for s in steps)
            for step in steps:
                for kill in step.get('kills',[]):
                    assert set(kill['templates'])<=actors
                for need in step.get('needs',[]):
                    source = by_id('quest_locations')[need['source']]['template']
                    assert source in actors and any(
                        r['table']==combat[source]['drop_table'] and r['kind']=='item' and
                        r['value']==need['item'] and r['chance']==1000000 for r in rows('drop_entries'))
            done.add(q)
    assert set(quests)==set(range(1,11))
    boss, = [s for s in server['spawn'] if s['template']==307]
    assert boss['count']==1 and boss['position'][::2]==[256,103]
    assert by_id('looks')[templates[307]['look']]['character']=='npc/hushback/creature.cschr'
    for race in races:
        for job in range(1,5):
            progression(race,job,quests,combat)
    print(f"T-ART-05 data: eight starts, {len(seen)} connected cells, both loops,"
          f" four spokes, {len(actors)} actor types and {len(quests)} shared quests.")


if __name__ == "__main__":
    check()
