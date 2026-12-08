"""Trace the two Copper routes, splitter contracts and all eight Sluice Guard purchases."""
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

def check():
    mask=np.asarray(Image.open(ROOT/'src/zones/copper-walk.png'))>0;z,x=np.mgrid[.5:256,.5:256]
    for path in (LOW,HAUL):assert GATE in reachable(mask&(distance(x,z,path)<5),QUAY)
    seen=walk('copper');fen=walk('fen');server=read('src/zones/copper.cszsrv')
    assert {r['nation'] for r in server['bind']}=={1,2}
    for r in [server['start'],*server['spawn'],*server['bind']]:
        a,h,b=r['position'];assert (int(a),int(b)) in seen and abs(h-floor('copper',a,b))<.001,r
    for world,number,other,here,there in [('copper',6,'fen',seen,fen),('fen',7,'copper',fen,seen)]:
        warp,=[r for r in read(f'src/zones/{world}.cszsrv')['warp'] if r['to_zone']==number]
        x,z,_=warp['trigger']['circle'];a,h,b=warp['to_position']
        assert (int(x),int(z)) in here and (int(a),int(b)) in there and abs(floor(other,a,b)-h)<.001
    ponds=read('package/terrain/copper.terrain.toml')['water']
    assert len(ponds)==3
    for pond in ponds:
        points=np.array([v['position'] for v in pond['vertices']]).reshape(pond['rows'],pond['columns'],3)
        down,left,right=points[1:,:-1],points[:-1,:-1],points[:-1,1:]
        assert (np.cross(left-down,right-down)[:,:,1]>0).all()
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
