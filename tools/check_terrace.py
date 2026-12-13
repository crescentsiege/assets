"""Trace neutral access, both banks, final contracts and level-30 Gatewarden proofs."""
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
from check_copper import walk,rehearsal as copper_rehearsal
from check_sedge import reachable
sys.path.insert(0,str(ROOT/'src/terrace'))
from banks import CAMP,OUTLET,WEST,EAST,distance
from zones.hunting import FIELDS


def check_bellglass_track(reachable_cells):
    scene = read('package/zones/terrace.zone.toml')
    route = np.asarray(FIELDS['terrace']['spur'], dtype=float)
    for start, end in zip(route, route[1:]):
        dx, dz = end - start
        length = math.hypot(dx, dz)
        normal = np.array([-dz, dx]) / length
        for centreline in np.linspace(start, end, math.ceil(length) + 1):
            for offset in (-2, -1, 0, 1, 2):
                x, z = centreline + offset * normal
                assert (int(x), int(z)) in reachable_cells, ('Bellglass trail blocked', x, z)
                assert any(area['min'][0] <= x <= area['max'][0] and
                           area['min'][1] <= z <= area['max'][1] for area in scene['sound_areas']), (x, z)

def check_bellglass_charter():
    quests, mobs = rows('quests'), rows('npc_combat')
    steps = tables('quest_steps')
    curve = {r['level']: r['experience'] for r in tables('levels')}
    # Take the poorest eligible traveller and give no XP for collecting scutes
    # or pinions. A player may already hold enough of both when a step opens.
    xp = curve[29]
    prior = 57
    copper = 0
    for q in range(150, 158):
        contract = quests[q]
        assert contract['requires'] == [prior] and contract['repeat'] == 'once' and contract['notice']
        assert not contract.get('nations') and not contract.get('classes')
        assert xp >= curve[contract['level_min'] - 1], (q, xp)
        route = sorted((s for s in steps if s['quest'] == q), key=lambda s: s['step'])
        assert route and all(s['variant'] == 0 for s in route)
        for step in route:
            for kill in step.get('kills', []):
                xp += kill['count'] * min(mobs[n]['experience'] for n in kill['templates'])
            for reward in step['rewards']:
                if reward['kind'] == 'experience':
                    xp += reward['count']
                elif reward['kind'] == 'money':
                    copper += reward['count']
        prior = q
    assert xp >= curve[39] and copper > 0
    print(f'Bellglass charter: eight contracts, ten hand-ins, at least {xp:,} XP at the witness mark.')


def check_signal_issue():
    items = rows('items')
    stock = {r['item']: r['price'] for r in tables('shop_items') if r['shop'] in (14, 15)}
    assert set(stock) == set(range(1700, 1732))
    fits = gear_counts(1716)
    assert len(fits) == 64
    for slot, price in stock.items():
        piece = items[slot]
        assert price == piece['price'] and piece['level_min'] == 33
        if slot < 1716:
            look, = [r for r in tables('item_looks') if r['model'] == slot]
            plug = read('package/' + look['plug'])
            assert plug['joint'] == ('hand_l' if piece['slots'] == [1] else 'hand_r')
            assert 50 <= triangles(plug['mesh']) <= 400
    recipes = {r['id']: r for r in tables('service_recipes') if r['service'] == 4}
    assert set(recipes) == set(range(1, 17))
    for order, recipe in recipes.items():
        item = 1699 + order
        finished = items[recipe['success']['change_to']]
        assert finished['model'] == item and finished['level_min'] == 38
        assert recipe['match'][0]['condition'] == f'number = {item} & player.level >= 38'
        assert recipe['cost'] == 112 and recipe['chance'] == 1000000
        assert recipe['materials'] == [{'item': 1140, 'count': 1}]
        assert recipe['success']['consume'] == [1] and recipe['success']['full_durability']
        stat = 'attack' if 'attack' in items[item] else 'defence'
        assert finished[stat] > items[item][stat]
    earnings = sum(r['count'] for s in tables('quest_steps') if 150 <= s['quest'] <= 157
                   for r in s['rewards'] if r['kind'] == 'money')
    for nation in (1, 2):
        for calling, offsets in enumerate(((0, 1), (3, 4), (6,), (7,)), 1):
            hand_ids = [1700 + (nation - 1) * 8 + offset for offset in offsets]
            upper = 1716 + 4 * (calling - 1) + 2 * (nation - 1)
            loadout = [*hand_ids, upper, upper + 1]
            assert all(calling in items[item]['classes'] for item in loadout)
            assert sum(stock[item] for item in loadout) + 112 <= earnings
    print('Signal crew issue: 64 fitted halves, 32 priced offers and 16 funded weapon bindings.')


@cache
def rehearsal(nation,calling):
    _,_,_,xp,_,_,_,_,cash=copper_rehearsal(nation,calling)
    start_xp,start_cash=xp,cash
    cap=read('src/profile/a5/world.toml')['level']['max'];ceiling=tables('levels')[-1]['experience']-1
    def level():return min(cap,1+sum(r['experience']<=xp for r in tables('levels')))
    quests,loc,mobs,items=(rows(n) for n in ('quests','quest_locations','npc_combat','items'))
    spawned={s['template'] for s in read('src/zones/terrace.cszsrv')['spawn']}
    stations={s['event_id']:s['event'] for s in read('src/zones/terrace.cszsrv')['object']}
    events={e['id']:e for e in read('src/events/terrace.csevt')['event']}
    def collect(q,item,pin):
        obj={197:801,198:802,199:803,200:804}[pin];event=events[stations[obj]]
        while not any(w.get('quest')==q and w['step_min']==1 and 'active' in w['status'] for w in event['when']):
            event=events[event['else']]
        assert any(op['op']=='give_item' and op['item']==item for op in event['do'])
        assert any(w['op']=='item' and w['item']==item and w['not'] for w in event['when'])
    rng=Random(371);pack=Counter()
    drops=tables('drop_entries');catalogue=rows('drop_tables')
    def fight(n):
        nonlocal cash,xp
        m=mobs[n];assert n in spawned
        xp=min(ceiling,xp+m['experience']);cash+=rng.randint(m['money_min'],m['money_max']);table=m['drop_table']
        assert catalogue[table]['mode']=='each'
        for r in sorted((a for a in drops if a['table']==table),key=lambda a:a['index']):
            if rng.randint(1,1000000)<=r['chance']:pack[r['value']]+=rng.randint(r['count_min'],r['count_max'])
    hands=[1600+(nation-1)*8+i for i in ((0,1),(3,4),(6,),(7,))[calling-1]]
    upper=1616+4*(calling-1)+2*(nation-1)
    prices={r['item']:r['price'] for r in tables('shop_items') if r['shop'] in (12,13)}
    price=sum(prices[i] for i in [*hands,upper+1]);purchase=0;done=set(range(1,53))
    for q in (53,58,54,60,59,55,61,63,56,62,64,57):
        r=quests[q];assert r['level_min']<=level() and set(giver_templates(r))<=spawned and set(r['requires'])<=done,(q,level())
        steps=[s for s in tables('quest_steps') if s['quest']==q and nation in s.get('nations',[1,2]) and calling in s.get('classes',range(1,5))]
        assert len(steps)==1;s=steps[0];assert s['npc'] in spawned and loc[s['location']]['template']==s['npc']
        for kill in s.get('kills',[]):
            for _ in range(kill['count']):fight(kill['templates'][0])
        for need in s['needs']:
            item=need['item'];pin=need['source']
            if item in (1130,1131):collect(q,item,pin);pack[item]=1
            else:
                for _ in range(100):
                    if pack[item]>=need['count']:break
                    fight(loc[pin]['template'])
            assert need['consume'] and pack[item]>=need['count'];pack[item]-=need['count']
        for reward in s['rewards']:
            if reward['kind']=='experience':xp=min(ceiling,xp+reward['count'])
            if reward['kind']=='money':cash+=reward['count']
            if reward['kind']=='item' and not reward['pick']:pack[reward['item']]+=reward['count']
        if q==64:assert {r['item'] for r in s['rewards'] if r['kind']=='item' and r['pick']==1}=={upper,upper+1}
        done.add(q)
        if not purchase and level()>=26:
            assert price<=cash and all(items[i]['level_min']==26 and calling in items[i]['classes'] for i in [*hands,upper+1])
            purchase=level();cash-=price
    assert purchase==26 and level()==30,(purchase,level(),xp)
    key=hands[0];recipe,=[r for r in tables('service_recipes') if r['service']==3 and r['id']==key-1599]
    assert pack[1133]>=1 and cash>=recipe['cost'] and recipe['chance']==1000000
    cash-=recipe['cost'];pack[1133]-=1
    assert items[recipe['success']['change_to']]['model']==key
    return nation,calling,start_xp,xp,level(),purchase,price+recipe['cost'],cash-start_cash+price+recipe['cost'],cash

def check_pools(mask):
    """Check both triangles, the exposed shoreline and the shallow planting."""
    ponds = read("package/terrain/terrace.terrain.toml")["water"]
    assert len(ponds)==2
    objects = read("package/zones/terrace.zone.toml")["objects"]
    triangles = 0
    for pond in ponds:
        rows,cols = pond["rows"],pond["columns"]
        p = np.array([v["position"] for v in pond["vertices"]]).reshape(rows,cols,3)
        a,b,c,d = p[1:,:-1],p[:-1,:-1],p[:-1,1:],p[1:,1:]
        assert (np.cross(b-a,c-a)[...,1]>0).all()
        assert (np.cross(c-a,d-a)[...,1]>0).all()
        triangles += 2*(rows-1)*(cols-1)
        u,level,v = pond["centre"]
        assert (p[...,1]==level).all() and level<=pond["ceiling"]
        assert np.linalg.norm(p-pond["centre"],axis=-1).max()<=pond["radius"]
        for edge in (p[0],p[-1],p[:,0],p[:,-1]):
            for x,_,z in np.linspace(edge[:-1],edge[1:],7).reshape(-1,3):
                assert floor("terrace",x,z)>pond["ceiling"],("exposed edge",x,z)
        w,h = np.ptp(p[...,0])/2,np.ptp(p[...,2])/2
        def inside(x,z):
            return ((x-u)/w)**2+((z-v)/h)**2<=1
        for j in range(int(v-h),int(v+h)+1):
            for i in range(int(u-w),int(u+w)+1):
                if inside(i+.5,j+.5) and mask[j,i]:
                    assert floor("terrace",i+.5,j+.5)>pond["ceiling"],("flooded cell",i,j)
        counts = [0,0]
        for obj in objects:
            x,y,z = obj["position"]
            stone = "/shallows/" in obj["shape"]
            if not inside(x,z) or not (stone or "/banks/" in obj["shape"]):
                continue
            if not stone and (y>=level or abs(y-floor("terrace",x,z))>.0001):
                continue
            assert 0<level-y<.5 and abs(y-floor("terrace",x,z))<.0001,obj
            counts[int(not stone)] += 1
        assert min(counts)>0
        print(f"Pool at {u}, {v} has {counts[0]} shoals and {counts[1]} submerged plantings.")
    print(f"Siltglass ponds have {triangles:,} upward triangles.")


def check():
    mask=np.asarray(Image.open(ROOT/'src/zones/terrace-walk.png'))>0;z,x=np.mgrid[.5:192,.5:192]
    for path in (WEST,EAST):assert OUTLET in reachable(mask[:192,:192]&(distance(x,z,path)<5),CAMP)
    seen=walk('terrace');server=read('src/zones/terrace.cszsrv')
    assert len(seen)==np.count_nonzero(mask), "Isolated walk cells in the sounding district"
    check_bellglass_track(seen)
    check_bellglass_charter()
    check_signal_issue()
    assert {r['nation'] for r in server['bind']}=={1,2}
    for r in [server['start'],*server['spawn'],*server['bind']]:
        a,h,b=centre(r, lambda x,z: floor('terrace',x,z));assert (int(a),int(b)) in seen and abs(h-floor('terrace',a,b))<.001,r
    wars=read('src/profile/m12/war.toml')['war']
    assert all(8 not in w['zones'] for w in wars)
    for zone,number in (('copper',7),('sedge',2),('weir',3),('spillway',4)):
        other=walk(zone)
        for world,which,target,here,there in [('terrace',number,zone,seen,other),(zone,8,'terrace',other,seen)]:
            routes=[r for r in read(f'src/zones/{world}.cszsrv')['warp'] if r['to_zone']==which]
            for nation in (1,2):
                warp,=[r for r in routes if nation in r.get('nations',[1,2])]
                a,z,_=warp['trigger']['circle'];x,h,b=warp['to_position']
                assert (int(a),int(z)) in here and (int(x),int(b)) in there and abs(floor(target,x,b)-h)<.001,(world,warp)
    check_pools(mask)
    ids={r['event_id'] for r in read('package/zones/terrace.zone.toml')['objects'] if 'event_id' in r}
    assert ids=={r['event_id'] for r in server['object']}
    for r in server['object']:
        a,h,b=r['position'];assert abs(h-floor('terrace',a,b))<.001
        assert any(math.hypot(a-x-.5,b-z-.5)<r['range'] for x,z in seen)
    for r in rows('quest_locations').values():
        if r['zone']==8:assert all((int(p['x']),int(p['z'])) in seen for p in r['points']),r
    fits=gear_counts(1616)
    for r in (r for r in tables('item_looks') if 1600<=r['model']<1616):
        item=rows('items')[r['model']];plug=read('package/'+r['plug'])
        assert plug['joint']==('hand_l' if item['slots']==[1] else 'hand_r') and 50<=triangles(plug['mesh'])<=400
        if item['kind'] not in (2,5):assert plug['trail']['point_b']>plug['trail']['point_a']
    recipes=[r for r in tables('service_recipes') if r['service']==3]
    assert len(recipes)==16
    for recipe in recipes:
        key=1599+recipe['id'];proof=rows('items')[recipe['success']['change_to']]
        assert proof['model']==key and proof['level_min']==30 and recipe['cost']==96
        assert recipe['match'][0]['condition']==f'number = {key} & player.level >= 30'
        assert recipe['materials']==[{'item':1133,'count':1}] and recipe['success']['consume']==[1]
        with Image.open((ROOT/'package'/proof['icon']).with_suffix('.png')) as stamp:assert stamp.size==(32,32)
    skills=rows('skills');assert rows('npc_combat')[372]['special_skill']==951 and skills[951]['projectile_count']==3
    script,=[r for r in tables('quest_scripts') if r['quest']==57]
    event,=[r for r in read(server['events'].replace('events/', 'src/events/'))['event'] if r['id']==script['complete_event']]
    assert event['do']==[{'op':'story_scene','scene':23,'to':'self'}]
    scene=rows('story_scenes')[23]
    assert scene['backdrop']=='ui/terrace/common-warning.ktx2'
    assert all(0<=c['start']<c['end']<=scene['top_visible'] for c in scene['captions'])
    for closed in (True,False):
        restricted={z for w in wars if w['kind']=='siege' and closed for z in w['zones']}
        assert not restricted.intersection((7,8,2))
        for n in (1,2):
            bind,=[b for b in server['bind'] if b['nation']==n]
            assert (int(bind['position'][0]),int(bind['position'][2])) in seen
            assert all(rows('quest_locations')[s['location']]['zone']==8 for s in tables('quest_steps') if 53<=s['quest']<=64)
    for n in (1,2):
        for c in range(1,5):rehearsal(n,c)
    print(f'Siltglass terrace: {len(seen):,} connected cells, {len(fits)} fitted garments, eight funded rehearsals.')
if __name__=='__main__':check()
