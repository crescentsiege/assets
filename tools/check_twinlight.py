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
from land import ROADS, roads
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


def atlas(residents):
    page, = (r for r in rows('world_map_pages') if r['kind']=='zone')
    assert page['npc_marks'] and page['zones']==[1] and page['world']==[0,0,512,512]
    style = read('profile/ui/helper.toml')['hlp']['world_map']['npc_mark']
    assert style['image']!=style['hover_image']
    for key in ('image','hover_image'):
        with Image.open((P/style[key]).with_suffix('.png')) as art:
            assert art.mode=='RGBA' and art.size==(16,16) and art.getbbox()
    locations = rows('quest_locations')
    labels = read('strings/en/vale.toml')
    # A name identifies the destination. The second text box gives directions.
    for r in locations:
        hint = labels[r['caption']].strip()
        assert hint and hint != labels[r['description']] and hint != labels[r['name']], r
    assert len({labels[r['caption']] for r in locations}) == len(locations)
    bindings = {r['action']: r['keys'] for r in read('profile/controls/bindings.toml')['bind']}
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
    with Image.open((P/art['texture']).with_suffix('.png')) as image:
        assert art['uv'] == [0,0,*image.size]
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
                assert kill['item']==411 and items[411]['icon']=='ui/icons/waxwing-scale.ktx2'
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

    titles = [line for line in read("profile/ui/items.toml")["tooltip"]["lines"]
              if line.get("style") == "title"]
    assert read("profile/ui/items.toml")["iwn"]["loot"]["notice_item_colour"]
    messages = read("strings/en/items.toml")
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

    tip, = rows("tips")
    assert tip["quest"] == {"quest": 2, "status": "active"}
    assert tip["title"] == by_id("quests")[2]["title"]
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


def check_catalogue():
    targeting()
    feedback()
    stock = rows('items')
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
    template_looks = {r['look'] for r in rows('npc_templates')+rows('forms')}
    assert set(looks)==template_looks|{r['looks'] for r in rows('races')}
    assert set(read('profile/controls/controls.toml')['move']['npc_never_collide'])<=set(looks)
    for binding in read('profile/entities/bindings.toml')['binding']:
        if 'looks' in binding:
            assert binding['looks'] and set(binding['looks'])<=set(looks)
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
    for i,page in pages.items():
        topic = topics[10+i]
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
    event, = read(server['events'])['event']
    script, = rows('quest_scripts')
    assert script==dict(quest=10,complete_event=event['id'])
    action, = event['do']
    assert action==dict(op='story_scene',scene=21,to='self') and not event['when']
    scene = by_id('story_scenes')[action['scene']]
    assert by_id('sound')[scene['music']]['asset']=='music/twinlight/two-pulls.opus'
    assert len(scene['captions'])==2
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
    pathmask = np.asarray(roads())>0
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
    atlas({s['template']:s['position'] for s in server['spawn']
           if templates[s['template']]['kind']=='npc'})
    menus = by_id('npc_menus')
    combat = by_id('npc_combat')
    for tid,action in ((201,'shop'),(203,'repair'),(204,'shop'),(206,'storage'),(217,'party_board')):
        assert tid in actors and any(c['action']==action for c in menus[combat[tid]['menu']]['choices'])
    assert read('profile/world/quests_party.toml')['quests']['npc_list_done'] is False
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
