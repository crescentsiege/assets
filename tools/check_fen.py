"""Trace both lamp routes against the authored walk grid and packed terrain samples."""
from spawn_geometry import centre
import sys, math
from pathlib import Path
import numpy as np
from PIL import Image
from quest_givers import giver_templates
from check_chalkbank import floor,read,ROOT
from check_sedge import reachable
sys.path.insert(0,str(ROOT/'src/fen'))
from mire import BIND,HOUSE,LAMP,DRY,distance

def check_pools():
    """Catch inverted surfaces, open rims and floating ledges under the lamp road."""
    from shallows import SHOALS, RUSHES
    waters = read("package/terrain/fen.terrain.toml")["water"]
    assert len(waters)==4
    triangles = 0
    for pond in waters:
        rows,cols = pond["rows"],pond["columns"]
        v = np.array([p["position"] for p in pond["vertices"]]).reshape(rows,cols,3)
        a,b,c,d = v[1:,:-1],v[:-1,:-1],v[:-1,1:],v[1:,1:]
        assert (np.cross(b-a,c-a)[...,1]>0).all(),pond["texture"]
        assert (np.cross(c-a,d-a)[...,1]>0).all(),pond["texture"]
        if pond is waters[-1]:
            continue
        triangles += 2*(rows-1)*(cols-1)
        assert np.linalg.norm(v-pond["centre"],axis=-1).max() <= pond["radius"]
        assert (v[...,1]==2.83).all()
        for rim in (v[0],v[-1],v[:,0],v[:,-1]):
            for x,_,z in np.linspace(rim[:-1],rim[1:],5).reshape(-1,3):
                assert floor("fen",x,z)>pond["ceiling"],("exposed rim",x,z)
    counts = [0,0]
    for obj in read("package/zones/fen.zone.toml")["objects"]:
        name = Path(obj["shape"]).stem
        if name not in SHOALS and name not in RUSHES:
            continue
        x,y,z = obj["position"]
        if name in RUSHES and (y>=2.83 or abs(floor("fen",x,z)-y)>.0001):
            continue
        assert abs(floor("fen",x,z)-y)<.0001 and 0<2.83-y<.55,obj
        counts[int(name in RUSHES)] += 1
    assert min(counts)>0
    print(f"Lamp pools: {triangles:,} upward triangles, {counts[0]} shoals and {counts[1]} submerged rush beds.")


def check():
    check_pools()
    grid=np.asarray(Image.open(ROOT/'src/zones/fen-walk.png'))>0
    z,x=np.mgrid[.5:256,.5:256]
    lengths=[]
    for route in (LAMP,DRY):
        corridor=grid[:256,:256] & (distance(x,z,route)<4)
        assert HOUSE in reachable(corridor,BIND),route
        lengths.append(round(sum(math.dist(a,b) for a,b in zip(route,route[1:]))))
    seen=reachable(grid,BIND)
    from zones.hunting import FIELDS
    from narrows import FORD, LEVEL, centreline, width
    spur = np.asarray(FIELDS['fen']['spur'],dtype=float)
    fen_scene = read('package/zones/fen.zone.toml')
    for a,b in zip(spur,spur[1:]):
        delta = b-a
        length = np.linalg.norm(delta)
        bank = np.array([-delta[1],delta[0]])/length
        for point in np.linspace(a,b,math.ceil(length)+1):
            for offset in (-2,-1,0,1,2):
                x,z = point+offset*bank
                assert (int(x),int(z)) in seen, ('Inkfen towpath',x,z)
                assert any(r['min'][0] <= x <= r['max'][0] and r['min'][1] <= z <= r['max'][1]
                           for r in fen_scene['sound_areas']), (x,z)
    for x in (541,620,790,891):
        z = centreline(x)
        assert not grid[int(z),x] and .38 < LEVEL-floor('fen',x,z) < .53
    for x in (FORD-1,FORD,FORD+1):
        z = centreline(x)
        assert .04 < LEVEL-floor('fen',x,z) < .16
        assert all((x,zz) in seen for zz in range(int(z-width(x)-3),int(z+width(x)+3)))
    for x in (516,519,522):
        for z in (933,936,939):
            assert abs(floor('fen',x,z)-6.52)<.02, ('netters house',x,z)
    print('Inkfen Narrows: 440 m of reachable towpath, one shallow ford and a level netters’ yard.')
    server=read('src/zones/fen.cszsrv')
    for record in [server['start'],*server['bind'],*server.get('spawn',[])]:
        a,h,b=centre(record, lambda x,z: floor('fen',x,z))
        assert (int(a),int(b)) in seen and abs(floor('fen',a,b)-h)<.001,record
    assert {b['nation'] for b in server['bind']}=={1,2}
    for name,other,number in [('chalkbank','fen',6),('fen','chalkbank',5)]:
        world=read('src/zones/'+name+'.cszsrv')
        link,=[w for w in world['warp'] if w['to_zone']==number]
        a,h,b=link['to_position'];assert abs(floor(other,a,b)-h)<.001
        for slug,pt in [(other,(a,b)),(name,link['trigger']['circle'][:2])]:
            start=read(f'src/zones/{slug}.cszsrv')['start']['position']
            assert tuple(map(int,pt)) in reachable(np.asarray(Image.open(ROOT/f'src/zones/{slug}-walk.png')),(int(start[0]),int(start[2])))
    for obj in server.get('object',[]):
        px,_,pz=obj['position']
        assert any((a+.5-px)**2+(b+.5-pz)**2<obj['range']**2 for a,b in seen),obj
    from check_lower_banks import rows,tables,gear_counts,triangles
    if 32 in rows('quests'):
        strings=read('src/profile/a5/strings/en/fen.toml')
        events={e['id']:e for e in read('src/events/fen.csevt')['event']}
        complete,=[r['complete_event'] for r in tables('quest_scripts') if r['quest']==32]
        action,=[op for op in events[complete]['do'] if op['op']=='story_scene']
        scene=rows('story_scenes')[action['scene']]
        painting=ROOT/'package'/Path(scene['backdrop']).with_suffix('.png')
        with Image.open(painting) as image:
            width,height=image.size
        left,top,right,bottom=scene['backdrop_uv']
        assert 0<=left<right<=width and 0<=top<bottom<=height
        last=0
        for caption in scene['captions']:
            assert strings[caption['text']] and last<=caption['start']<caption['end']<=scene['top_visible']
            last=caption['end']
        pins=rows('quest_locations')
        for q in range(29,41):
            quest=rows('quests')[q]
            assert pins[quest['location']]['zone']==6 and quest['giver'] and strings[quest['title']]
    if 1400 in rows('items'):
        issue=[rows('items')[i] for i in range(1400,1432)]
        assert len({r['icon'] for r in issue})==32
        for r in issue:
            with Image.open(ROOT/'package'/Path(r['icon']).with_suffix('.png')) as icon:
                assert icon.size==(32,32)
        assert len(gear_counts(1416))==64
        for r in (r for r in tables('item_looks') if 1400<=r['model']<1416):
            item=rows('items')[r['model']];plug=read('package/'+r['plug'])
            assert plug['joint']==('hand_l' if item['slots']==[1] else 'hand_r')
            assert 50<=triangles(plug['mesh'])<=400
            if item['kind'] not in (2,5):assert plug['trail']['point_b']>plug['trail']['point_a']
        for n in (1,2):
            for c in range(1,5):expedition(n,c)
    print(f'Lantern Fen: {len(seen):,} connected cells, {lengths[0]} m lamp road and {lengths[1]} m dry detour.')

def expedition(nation,calling):
    from collections import Counter
    from random import Random
    from check_lower_banks import rows,tables
    from check_chalkbank import patrol_route
    _,_,_,xp,_,_,_,_,cash=patrol_route(nation,calling)
    start_xp,start_cash=xp,cash
    thresholds=[r['experience'] for r in tables('levels')]
    def level():return 1+sum(v<=xp for v in thresholds)
    quests=rows('quests');pins=rows('quest_locations');mobs=rows('npc_combat');items=rows('items')
    server=read('src/zones/fen.cszsrv')
    spawned={s['template'] for s in server['spawn']}
    services={s['event_id']:s['event'] for s in server['object']}
    objects={o['event_id'] for o in read('package/zones/fen.zone.toml')['objects'] if 'event_id' in o}
    assert set(services)<=objects
    events={e['id']:e for e in read('src/events/fen.csevt')['event']}
    def collect(q,step,item):
        station={(29,1):604,(31,1):604,(31,2):605,(31,3):606,(32,1):603,(33,1):603,(36,1):602,(37,1):602}[q,step]
        event=events[services[station]]
        while True:
            gates=[w for w in event['when'] if w['op']=='quest']
            if any(w['quest']==q and w['step_min']<=step<=w['step_max'] and 'active' in w['status'] for w in gates):
                assert any(op['op']=='give_item' and op['item']==item for op in event['do'])
                assert any(w['op']=='item' and w['item']==item and w['not'] for w in event['when'])
                return
            event=events[event['else']]
    draws=tables('drop_entries');drop_tables=rows('drop_tables')
    pack=Counter();rng=Random(933)
    def fight(template):
        nonlocal xp,cash
        mob=mobs[template];assert template in spawned
        xp+=mob['experience'];cash+=rng.randint(mob['money_min'],mob['money_max'])
        table=mob['drop_table'];assert drop_tables[table]['mode']=='each'
        for e in sorted((r for r in draws if r['table']==table),key=lambda r:r['index']):
            if rng.randint(1,1000000)<=e['chance']:pack[e['value']]+=rng.randint(e['count_min'],e['count_max'])
    hand=[1400+(nation-1)*8+i for i in ((0,1),(3,4),(6,),(7,))[calling-1]]
    upper=1416+4*(calling-1)+2*(nation-1)
    prices={r['item']:r['price'] for r in tables('shop_items') if r['shop'] in (8,9)}
    price=sum(prices[i] for i in [*hand,upper+1]);purchase=None
    done=set(range(1,29));steps=tables('quest_steps')
    for q in (29,34,36,30,35,31,37,38,39,32,40,33):
        quest=quests[q];assert set(giver_templates(quest))&spawned and set(quest['requires'])<=done and quest['level_min']<=level(),(q,level())
        for s in sorted((s for s in steps if s['quest']==q and nation in s.get('nations',[1,2]) and calling in s.get('classes',range(1,5))),key=lambda s:s['step']):
            assert s['npc'] in spawned and s['npc']==pins[s['location']]['template']
            for kills in s.get('kills',[]):
                for _ in range(kills['count']):fight(kills['templates'][0])
            for need in s['needs']:
                item=need['item']
                if item in (1110,1112):collect(q,s['step'],item);pack[item]=1
                for _ in range(100):
                    if pack[item]>=need['count']:break
                    fight(pins[need['source']]['template'])
                assert need['consume'] and pack[item]>=need['count'];pack[item]-=need['count']
            for reward in s['rewards']:
                if reward['kind']=='experience':xp+=reward['count']
                if reward['kind']=='money':cash+=reward['count']
            if q==40:assert {r['item'] for r in s['rewards'] if r['kind']=='item' and r['pick']==1}=={upper,upper+1}
        done.add(q)
        if purchase is None and level()>=16:
            assert price<=cash and all(items[i]['level_min']==16 and calling in items[i]['classes'] for i in hand+[upper+1])
            purchase=level();cash-=price
    assert purchase==16 and 19<=level()<=20,(purchase,level(),xp)
    return nation,calling,start_xp,xp,level(),purchase,price,cash-start_cash+price,cash

if __name__=='__main__':check()
