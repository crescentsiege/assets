"""Trace the two Copper routes, splitter contracts and all eight Sluice Guard purchases."""
from spawn_geometry import centre
from collections import Counter
from random import Random
from functools import cache
import math,sys
import numpy as np
from PIL import Image
from quest_givers import giver_templates
from check_chalkbank import ROOT,floor,read
from check_lower_banks import rows,tables,gear_counts,triangles
from check_fen import expedition
from check_sedge import reachable
sys.path.insert(0,str(ROOT/'src/copper'))
from sluices import QUAY,GATE,LOW,HAUL,distance

def walk(zone):
    start=read(f'src/zones/{zone}.cszsrv')['start']['position']
    return reachable(np.asarray(Image.open(ROOT/f'src/zones/{zone}-walk.png'))>0,(int(start[0]),int(start[2])))

@cache
def rehearsal(nation,calling):
    _,_,_,xp,_,_,_,_,cash=expedition(nation,calling)
    start_xp,start_cash=xp,cash
    def level():return 1+sum(r['experience']<=xp for r in tables('levels'))
    quests,loc,mobs,items=(rows(n) for n in ('quests','quest_locations','npc_combat','items'))
    spawned={s['template'] for s in read('src/zones/copper.cszsrv')['spawn']}
    stations={s['event_id']:s['event'] for s in read('src/zones/copper.cszsrv')['object']}
    events={e['id']:e for e in read('src/events/copper.csevt')['event']}
    def collect(q,item,pin):
        obj={187:701,188:702,189:703}[pin];event=events[stations[obj]]
        while not any(w.get('quest')==q and w['step_min']==1 and 'active' in w['status'] for w in event['when']):
            event=events[event['else']]
        assert any(op['op']=='give_item' and op['item']==item for op in event['do'])
        assert any(w['op']=='item' and w['item']==item and w['not'] for w in event['when'])
    rng=Random(361);pack=Counter()
    drops=tables('drop_entries');catalogue=rows('drop_tables')
    def fight(n):
        nonlocal cash,xp
        m=mobs[n];assert n in spawned
        xp+=m['experience'];cash+=rng.randint(m['money_min'],m['money_max']);table=m['drop_table']
        assert catalogue[table]['mode']=='each'
        for r in sorted((a for a in drops if a['table']==table),key=lambda a:a['index']):
            if rng.randint(1,1000000)<=r['chance']:pack[r['value']]+=rng.randint(r['count_min'],r['count_max'])
    hands=[1500+(nation-1)*8+i for i in ((0,1),(3,4),(6,),(7,))[calling-1]]
    upper=1516+4*(calling-1)+2*(nation-1)
    prices={r['item']:r['price'] for r in tables('shop_items') if r['shop'] in (10,11)}
    price=sum(prices[i] for i in [*hands,upper+1]);purchase=0;done=set(range(1,41))
    for q in (41,46,42,47,48,43,49,50,44,51,52,45):
        r=quests[q];assert r['level_min']<=level() and set(giver_templates(r))<=spawned and set(r['requires'])<=done,(q,level())
        steps=[s for s in tables('quest_steps') if s['quest']==q and nation in s.get('nations',[1,2]) and calling in s.get('classes',range(1,5))]
        assert len(steps)==1;s=steps[0];assert s['npc'] in spawned and loc[s['location']]['template']==s['npc']
        for kill in s.get('kills',[]):
            for _ in range(kill['count']):fight(kill['templates'][0])
        for need in s['needs']:
            item=need['item'];pin=need['source']
            if item in (1120,1122):collect(q,item,pin);pack[item]=1
            else:
                for _ in range(100):
                    if pack[item]>=need['count']:break
                    fight(loc[pin]['template'])
            assert need['consume'] and pack[item]>=need['count'];pack[item]-=need['count']
        for reward in s['rewards']:
            if reward['kind']=='experience':xp+=reward['count']
            if reward['kind']=='money':cash+=reward['count']
        if q==52:assert {r['item'] for r in s['rewards'] if r['kind']=='item' and r['pick']==1}=={upper,upper+1}
        done.add(q)
        if not purchase and level()>=21:
            assert price<=cash and all(items[i]['level_min']==21 and calling in items[i]['classes'] for i in [*hands,upper+1])
            purchase=level();cash-=price
    assert purchase==21 and 24<=level()<=25,(level(),xp)
    return nation,calling,start_xp,xp,level(),purchase,price,cash-start_cash+price,cash

def check_hushsalt_register():
    quests = rows('quests')
    combat = rows('npc_combat')
    locations = rows('quest_locations')
    drops = tables('drop_entries')
    curve = {r['level']: r['experience'] for r in tables('levels')}
    xp, coin, handins = curve[39], 0, 0
    giver, previous = 243, 157
    for q in range(160, 168):
        contract = quests[q]
        assert contract['requires'] == [previous] and contract['heading'] == 16
        assert contract['notice'] and contract['repeat'] == 'once'
        assert giver_templates(contract) == [giver] and locations[contract['location']]['template'] == giver
        assert not contract.get('nations') and not contract.get('classes')
        assert xp >= curve[contract['level_min'] - 1], (q, xp)
        route = sorted((s for s in tables('quest_steps') if s['quest'] == q), key=lambda s: s['step'])
        for number, step in enumerate(route, 1):
            assert step['step'] == number and step['variant'] == 0
            giver = step['npc']
            assert locations[step['location']]['template'] == giver
            for need in step.get('needs', []):
                assert need['consume']
                source = locations[need['source']]
                if source['kind'] == 'monster':
                    drop = combat[source['template']]['drop_table']
                    assert any(r['table'] == drop and r['value'] == need['item'] and r['chance'] > 0 for r in drops)
                else:
                    assert q == 162 and need['item'] == 1152 and source['id'] == 1815
            for kill in step.get('kills', []):
                xp += kill['count'] * min(combat[t]['experience'] for t in kill['templates'])
            for reward in step['rewards']:
                if reward['kind'] == 'experience':
                    xp += reward['count']
                elif reward['kind'] == 'money':
                    coin += reward['count']
            handins += 1
        previous = q
    assert handins == 10 and giver == 243 and xp >= curve[49]
    rack, = (r for r in read('src/zones/copper.cszsrv')['object'] if r['event_id'] == 704)
    event, = (r for r in read('src/events/copper.csevt')['event'] if r['id'] == rack['event'])
    assert event['when'] == [dict(op='quest', quest=162, status=['active'], step_min=1, step_max=1),
                             dict(op='item', item=1152, **{'not': True})]
    assert event['do'] == [dict(op='give_item', item=1152, count=1)]
    pin, = locations[1815]['points']
    assert math.hypot(pin['x'] - rack['position'][0], pin['z'] - rack['position'][2]) <= rack['range']
    print(f'Hushsalt register: eight contracts, {handins} hand-ins, at least {xp:,} XP and {coin:,} copper.')


def check_spring_issue():
    items = rows('items')
    offers = {r['item']: r['price'] for r in tables('shop_items') if r['shop'] in (16, 17)}
    assert set(offers) == set(range(2100, 2132)) and len(gear_counts(2116)) == 64
    assert all(items[i]['price'] == price and items[i]['level_min'] == 43 for i, price in offers.items())
    recipes = {r['id']: r for r in tables('service_recipes') if r['service'] == 5}
    assert set(recipes) == set(range(1, 17))
    assert rows('npc_combat')[247]['menu'] == 247 and rows('item_services')[5]['help'] == 17
    for i in range(16):
        item = items[2100 + i]
        recipe = recipes[1 + i]
        finished = items[recipe['success']['change_to']]
        stat = 'attack' if 'attack' in item else 'defence'
        assert finished['model'] == item['model'] and finished['level_min'] == 48 and finished[stat] > item[stat]
        assert recipe['match'][0]['condition'] == f'number = {2100+i} & player.level >= 48'
        assert recipe['cost'] == 156 and recipe['chance'] == 1000000
        assert recipe['materials'] == [dict(item=1151, count=1)] and recipe['success']['consume'] == [1]
        look, = (r for r in tables('item_looks') if r['model'] == item['model'])
        plug = read('package/' + look['plug'])
        assert plug['joint'] == ('hand_l' if item['slots'] == [1] else 'hand_r')
        assert 50 <= triangles(plug['mesh']) <= 400
    cash = sum(r['count'] for step in tables('quest_steps') if 160 <= step['quest'] <= 167
               for r in step['rewards'] if r['kind'] == 'money')
    for nation in (1,2):
        for cls, offsets in enumerate(((0,1),(3,4),(6,),(7,)), 1):
            upper = 2116 + (cls-1)*4 + (nation-1)*2
            kit = [upper, upper+1, *(2100 + (nation-1)*8 + i for i in offsets)]
            assert all(cls in items[i]['classes'] and cls+4 in items[i]['classes'] for i in kit)
            assert sum(offers[i] for i in kit) + 156 <= cash
    print('Spring stock: 64 fitted halves, 32 prices and 16 choir-bead inlays funded from the register.')


def check_liners(ponds,scene):
    """Trace short segments through the exported wall at every water edge sample."""
    from check_reach import crossings
    from measure_quality import GLB
    from liners import PITS
    samples = 0
    for name,pond in zip(PITS,ponds,strict=True):
        path = f"obj/decor/liners/{name}.glb"
        liner, = [o for o in scene["objects"] if o["shape"]==path]
        assert liner["rotation"]==[0,0,0,1] and liner["scale"]==[1,1,1]
        assert np.allclose(liner["position"],pond["centre"])
        mesh = GLB(ROOT/"package"/path)
        primitive, = mesh.doc["meshes"][0]["primitives"]
        vertices = np.asarray(mesh.array(primitive["attributes"]["POSITION"]))
        faces = np.asarray(mesh.array(primitive["indices"])).reshape(-1,3)
        triangles = vertices[faces]+liner["position"]
        points = np.array([v["position"] for v in pond["vertices"]]).reshape(pond["rows"],pond["columns"],3)
        assert np.linalg.norm(points-pond["centre"],axis=-1).max()<=pond["radius"]
        for rim,axis in ((points[0],2),(points[-1],2),(points[:,0],0),(points[:,-1],0)):
            delta = np.eye(3)[axis]*1.56
            for pos in rim:
                for dy in (-.43,0,.074):
                    assert crossings(pos-delta/2+[0,dy,0],delta,triangles),(name,pos,dy)
                    samples += 1
    print(f"Settling pans: {samples:,} liner intersections across the three waterlines.")


def check():
    check_spring_issue()
    check_hushsalt_register()
    mask=np.asarray(Image.open(ROOT/'src/zones/copper-walk.png'))>0;z,x=np.mgrid[.5:256,.5:256]
    for path in (LOW,HAUL):assert GATE in reachable(mask[:256,:256]&(distance(x,z,path)<5),QUAY)
    seen=walk('copper');fen=walk('fen');server=read('src/zones/copper.cszsrv')
    from zones.hunting import FIELDS
    spring = np.array(FIELDS['copper']['spur'], dtype=float)
    scene = read('package/zones/copper.zone.toml')
    for start, end in zip(spring, spring[1:]):
        diff = end - start
        length = np.linalg.norm(diff)
        bank = np.array((-diff[1], diff[0])) / length
        for trail_point in np.linspace(start, end, int(np.ceil(length))+1):
            for offset in (-2, 0, 2):
                x, z = trail_point + offset * bank
                assert (int(x), int(z)) in seen, ('Hushsalt Steps', x, z)
                assert any(a['min'][0] <= x <= a['max'][0] and a['min'][1] <= z <= a['max'][1]
                           for a in scene['sound_areas'])
    for x in (526, 529, 532, 536, 538):
        for z in (936, 938, 940):
            assert abs(floor('copper', x, z) - 18.1) < .05, ('pump foundation', x, z)
    for prop in ('brine-fin', 'depth-comb'):
        assert any(o.get('shape') == f'obj/blocking/hushsalt/{prop}.glb' for o in scene['objects'])

    assert {r['nation'] for r in server['bind']}=={1,2}
    for r in [server['start'],*server['spawn'],*server['bind']]:
        a,h,b=centre(r, lambda x,z: floor('copper',x,z));assert (int(a),int(b)) in seen and abs(h-floor('copper',a,b))<.001,r
    for world,number,other,here,there in [('copper',6,'fen',seen,fen),('fen',7,'copper',fen,seen)]:
        warp,=[r for r in read(f'src/zones/{world}.cszsrv')['warp'] if r['to_zone']==number]
        x,z,_=warp['trigger']['circle'];a,h,b=warp['to_position']
        assert (int(x),int(z)) in here and (int(a),int(b)) in there and abs(floor(other,a,b)-h)<.001
    ponds=read('package/terrain/copper.terrain.toml')['water']
    assert len(ponds)==6
    check_liners(ponds[:3],scene)
    for pond in ponds[3:]:
        cx, level, cz = pond['centre']
        depth = level - floor('copper', cx, cz)
        assert .15 < depth < .30, ('seep water depth', cx, cz, depth)
        vertices = np.array([v['position'] for v in pond['vertices']]).reshape(pond['rows'],pond['columns'],3)
        rim = [*vertices[:,0,:], *vertices[:,-1,:]]
        assert all(floor('copper', x, z) >= level-.04 for x,_,z in rim), ('seep edge', cx, cz)
    for pond in ponds:
        points=np.array([v['position'] for v in pond['vertices']]).reshape(pond['rows'],pond['columns'],3)
        down,left,right=points[1:,:-1],points[:-1,:-1],points[:-1,1:]
        assert (np.cross(left-down,right-down)[:,:,1]>0).all()
        assert (np.cross(right-down,points[1:,1:]-down)[:,:,1]>0).all()
    ids={r['event_id'] for r in read('package/zones/copper.zone.toml')['objects'] if 'event_id' in r}
    assert ids=={r['event_id'] for r in server['object']}
    for r in server['object']:
        a,h,b=r['position'];assert abs(h-floor('copper',a,b))<.001
        assert any(math.hypot(a-x-.5,b-z-.5)<r['range'] for x,z in seen)
    for r in rows('quest_locations').values():
        if r['zone']==7:assert all((int(p['x']),int(p['z'])) in seen for p in r['points']),r
    fits=gear_counts(1516)
    for r in (r for r in tables('item_looks') if 1500<=r['model']<1516):
        item=rows('items')[r['model']];plug=read('package/'+r['plug'])
        assert plug['joint']==('hand_l' if item['slots']==[1] else 'hand_r') and 50<=triangles(plug['mesh'])<=400
        if item['kind'] not in (2,5):assert plug['trail']['point_b']>plug['trail']['point_a']
    for n in (1,2):
        for c in range(1,5):rehearsal(n,c)
    print(f'Copper Sluices: {len(seen):,} connected cells, {len(fits)} fitted garments, eight funded rehearsals.')
if __name__=='__main__':check()
