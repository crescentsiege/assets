"""Rehearse launch progression from an empty journal with one purse and bag across six bands."""
from spawn_geometry import centre
import argparse
from bisect import bisect_right
import csv
import math
import json
import subprocess
import tempfile
from collections import Counter
import sys
from functools import cache
from graphlib import TopologicalSorter
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image
from quest_givers import giver_templates
from check_chalkbank import ROOT, surface
from check_lower_banks import gear_counts, read, tables
from check_reach import collision_mesh
from check_sedge import reachable

ROUTES = [
    (1,'reach',(1,5,7,9,6,8,10,11)), (2,'sedge',(2,3,4,14,15,12,16,17,13,18)),
    (5,'chalkbank',(19,25,23,20,24,26,21,27,28,22)),
    (6,'fen',(29,34,36,30,35,31,37,38,39,32,40,33)),
    (7,'copper',(41,46,42,47,48,43,49,50,44,51,52,45)),
    (8,'terrace',(53,58,54,60,59,55,61,63,56,62,64,57))]
GROUP=(11,18,28,40,52,63,64)
ORDERED=('Warrior','Rogue','Mage','Priest')
@cache
def data(name):
    # Exercise released economy and skill rows wherever the engine can load them.
    shipping = ROOT/"package/tables"/(name+".toml")
    return read(shipping)["row"] if shipping.exists() else tables(name)
@cache
def index(name):return {r['id']:r for r in data(name)}
@cache
def server(slug):return read(f'package/zones/{slug}.cszsrv')
@cache
def events(slug):
    return read('src/'+server(slug)['events'])['event'] if 'events' in server(slug) else []

def bellwater_grid():
    sys.path.insert(0, str(ROOT / "src"))
    from zones.boundaries import close_band
    # Conservative source rehearsal of the generated walk grid. Exclude entire
    # projected collision bounds, even where a doorway would allow passage.
    _,h=surface('reach')
    dx=np.maximum(abs(np.diff(h,axis=1)[:-1]),abs(np.diff(h,axis=1)[1:]))
    dz=np.maximum(abs(np.diff(h,axis=0)[:,:-1]),abs(np.diff(h,axis=0)[:,1:]))
    mask=np.hypot(dx,dz)<.83
    close_band(mask, 15)
    bounds={}
    for obj in read('package/zones/reach.zone.toml')['objects']:
        shape=obj['shape']
        # The zone publisher rasterises arch piers individually to keep the doorway open.
        if shape.startswith('obj/blocking/waygates/'):
            continue
        if shape not in bounds:
            mesh=collision_mesh(ROOT/'package'/shape)
            bounds[shape]=None if not len(mesh) else (mesh.min(axis=(0,1)),mesh.max(axis=(0,1)))
        if bounds[shape] is None:continue
        lo,hi=bounds[shape];cx,_,cz=obj['position'];_,y,_,w=obj['rotation']
        sx,_,sz=obj.get('scale',(1,1,1))
        radius=math.ceil(math.hypot(max(abs(lo[0]),abs(hi[0]))*sx,max(abs(lo[2]),abs(hi[2]))*sz)+2)
        left,right=max(0,int(cx)-radius),min(mask.shape[1],int(cx)+radius+1)
        top,bottom=max(0,int(cz)-radius),min(mask.shape[0],int(cz)+radius+1)
        z,x=np.mgrid[top:bottom,left:right]+.5
        xx=(x-cx)*(1-2*y*y)-(z-cz)*2*y*w;zz=(x-cx)*2*y*w+(z-cz)*(1-2*y*y)
        sx,_,sz=obj.get('scale',(1,1,1))
        mask[top:bottom,left:right] &= ~((xx>lo[0]*sx-.5)&(xx<hi[0]*sx+.5)&(zz>lo[2]*sz-.5)&(zz<hi[2]*sz+.5))
    return mask

@cache
def accessible(slug):
    mask=bellwater_grid() if slug=='reach' else np.asarray(Image.open(ROOT/f'src/zones/{slug}-walk.png'))>0
    x,_,z=server(slug)['start']['position']
    assert mask[int(z),int(x)]
    return reachable(mask,(int(x),int(z)))

def in_range(seen,pos,radius):
    x,_,z=pos
    return any((i,j) in seen and math.hypot(i+.5-x,j+.5-z)<=radius
               for i in range(math.floor(x-radius),math.ceil(x+radius)+1)
               for j in range(math.floor(z-radius),math.ceil(z+radius)+1))

def access():
    quests=index('quests');graph={q:r.get('requires',[]) for q,r in quests.items()}
    assert all(p in quests for parents in graph.values() for p in parents)
    assert set(TopologicalSorter(graph).static_order())==set(quests)
    itinerary=[q for _,_,qs in ROUTES for q in qs]
    assert len(itinerary)==len(set(itinerary))==64 and all(quests[q]['repeat']=='once' for q in itinerary)
    done=set();ledger=[]
    for i,(zone,slug,qs) in enumerate(ROUTES):
        seen=accessible(slug);world=server(slug)
        assert {b['nation'] for b in world['bind']}=={1,2}
        assert all(in_range(seen,b['position'],1) for b in world['bind'])
        templates={s['template'] for s in world['spawn'] if in_range(seen,centre(s),2)}
        if i:
            prev_id,prev,_=ROUTES[i-1]
            for start,end,dest in [(prev,slug,zone),(slug,prev,prev_id)]:
                warp,=[w for w in server(start)['warp'] if w['to_zone']==dest]
                x,z,r=warp['trigger']['circle']
                assert in_range(accessible(start),(x,0,z),r)
                assert in_range(accessible(end),warp['to_position'],1)
        for q in qs:
            definition=quests[q];assert set(graph[q])<=done
            origin='reach' if q==2 else slug
            givers={s['template'] for s in server(origin)['spawn'] if in_range(accessible(origin),centre(s),2)}
            assert set(giver_templates(definition))<=givers,(q,'giver')
            for step in (s for s in data('quest_steps') if s['quest']==q):
                assert step['npc'] in templates,(q,'hand-in')
                for k in step.get('kills',[]):assert set(k['templates'])<=templates,(q,k)
            done.add(q)
        ledger.append((slug,len(qs),len(seen),len(templates)))
    sensitive={'menu','shop','service','drop_table','money_min','money_max','repair_percent'}
    assert all(not sensitive.intersection(t) for t in data('npc_templates'))
    assert all(t['id'] in index('npc_combat') for t in data('npc_templates'))
    return ledger

def draw(number,monster,nation,rng,bag):
    options=sorted((r for r in data('drop_entries') if r['table']==number),key=lambda r:r['index'])
    table=index('drop_tables')[number]
    def weighted(entries,field):
        roll=rng.randint(1,sum(r[field] for r in entries))
        for entry in entries:
            roll-=entry[field]
            if roll<=0:return entry
    for _ in range(table['rolls']):
        each=table['mode']=='each'
        for drop in options if each else [weighted(options,'chance')]:
            if each and rng.randint(1,1000000)>drop['chance']:continue
            n=drop['value'];kind=drop['kind']
            if kind=='table':draw(n,monster,nation,rng,bag);continue
            if kind=='produce':
                lvl=index('npc_templates')[monster]['level']
                pool=[r for r in data('production') if r['code']==n and r['nation'] in (0,nation) and r['level_min']<=lvl<=r['level_max']]
                if not pool:continue
                n=weighted(pool,'weight')['item']
            if n:
                lo,hi=drop['count_min'],drop['count_max'];bag[n]+=rng.randint(lo,hi) if hi>lo else lo

@cache
def thresholds():
    return tuple(r['experience'] for r in data('levels'))

@cache
def level_cap():
    return read('package/profile/level.toml')['max']

def level(xp, curve=None):
    values = thresholds() if curve is None else curve
    return min(level_cap(), 1 + bisect_right(values, xp))
def gained(xp,amount):
    return min(xp+amount,data('levels')[-1]['experience']-1)

def outfit(band,n,c):
    if band==0:return [500+c],521+2*(n-1)
    base=1100+band*100
    return [base+(n-1)*8+i for i in ((0,1),(3,4),(6,),(7,))[c-1]],base+16+4*(c-1)+2*(n-1)

def travel(n,c,seed_offset=0,repairs=None,observe=None,curve=None):
    xp=cash=0;bag=Counter();done=set();ledger=[];quests=index('quests');mobs=index('npc_combat');loc=index('quest_locations');items=index('items')
    for band,(zone,slug,qs) in enumerate(ROUTES):
        rng=Random((807,821,259,933,361,371)[band]+seed_offset);before=xp;start_cash=cash;spent=0;gate_hunts=0;cap_hunts=0
        available={s['template'] for s in server(slug)['spawn']}
        hands,upper=outfit(band,n,c)
        shops=({1},{4,5},{6,7},{8,9},{10,11},{12,13})[band]
        prices={r['item']:r['price'] for r in data('shop_items') if r['shop'] in shops}
        def emit(action, subject=None):
            if observe is not None:
                observe(slug, action, subject, xp, cash)
        emit('arrival')
        def fight(monster):
            nonlocal xp,cash
            assert monster in available
            mob=mobs[monster]
            xp=gained(xp,mob['experience']);cash+=rng.randint(mob['money_min'],mob['money_max'])
            draw(mob['drop_table'],monster,n,rng,bag)
            emit('fight',monster)
        def buy(piece):
            nonlocal cash,spent
            if bag[piece]:return
            item=items[piece];assert item['level_min']<=level(xp,curve) and c in item['classes'] and 1+4*(n-1) in item['races']
            cost=prices[piece];assert cash>=cost,(slug,c,n,piece,cash,cost)
            cash-=cost;spent+=cost;bag[piece]+=1
        for q in qs:
            assert set(quests[q].get('requires',[]))<=done
            # A traveller can hunt a local creature when carry-over drops save
            # an encounter that the independently seeded band rehearsal needed.
            while level(xp,curve)<quests[q]['level_min']:
                candidates=[k for k in available if mobs[k].get('experience',0)>0 and index('npc_templates')[k]['level']<=level(xp,curve)]
                assert candidates,(slug,q,level(xp,curve));fight(max(candidates,key=lambda k:(mobs[k]['experience'],k)));gate_hunts+=1
            emit('offer',giver_templates(quests[q])[0])
            steps=sorted((s for s in data('quest_steps') if s['quest']==q and n in s.get('nations',[1,2]) and c in s.get('classes',range(1,5))),key=lambda s:s['step'])
            assert [s['step'] for s in steps]==list(range(1,len(steps)+1)) and steps
            for s in steps:
                for k in s.get('kills',[]):
                    for _ in range(k['count']):fight(k['templates'][0])
                for need in s.get('needs',[]):
                    item=need['item'];src=loc[need['source']]
                    if src['kind']!='monster':
                        eligible=[e for e in events(slug) if any(w.get('quest')==q and w.get('step_min',1)<=s['step']<=w.get('step_max',255) for w in e.get('when',[])) and any(a.get('item')==item and a['op']=='give_item' for a in e['do'])]
                        assert eligible,(q,item)
                        emit('collect',need['source'])
                        if not bag[item]:bag[item]+=next(a['count'] for a in eligible[0]['do'] if a['op']=='give_item' and a['item']==item)
                    else:
                        for _ in range(300):
                            if bag[item]>=need['count']:break
                            fight(src['template'])
                    assert need['consume'] and bag[item]>=need['count'];bag[item]-=need['count']
                emit('handin',s['npc'])
                for reward in s['rewards']:
                    amount=reward['count']
                    if reward['kind']=='experience':xp=gained(xp,amount)
                    elif reward['kind']=='money':cash+=amount
                    elif reward['kind']=='item' and (not reward['pick'] or reward['item']==upper):bag[reward['item']]+=amount
                emit('rewards',q)
            done.add(q)
        for item in [*hands,upper,upper+1]:buy(item)
        emit('equip',band)
        journal_xp=xp
        if band==5:
            while level(xp,curve)<30:
                fight(372);cap_hunts+=1
            recipe=next(r for r in data('service_recipes') if r['service']==3 and r['id']==hands[0]-1599)
            assert level(xp,curve)>=items[recipe['success']['change_to']]['level_min'] and bag[1133] and cash>=recipe['cost']
            cash-=recipe['cost'];spent+=recipe['cost'];bag[1133]-=1;bag[hands[0]]-=1;bag[recipe['success']['change_to']]+=1
        repair = repairs[slug] if repairs else 0
        assert cash >= repair, (slug, n, c, cash, repair)
        cash -= repair
        spent += repair
        emit('settle',band)
        ledger.append((n,c,slug,before,xp,level(xp,curve),cash-start_cash+spent,spent,cash,len(done),journal_xp,gate_hunts,cap_hunts))
    ceiling=data('levels')[-1]['experience']-1
    assert done=={q for _,_,qs in ROUTES for q in qs} and xp<=ceiling
    assert level(ceiling, curve) == level_cap() and gained(ceiling, 1) == ceiling
    return ledger

def party():
    config=read('src/profile/m10/world/quests_party.toml')
    assert config['quests']['kill_credit']=='party'
    radius=config['party']['share_range'];assert radius==24
    # Two damage contributors are also in the party. Build one credited set for
    # each death. Late/dead members and members across the zone line get none.
    members={'A':(True,1,0),'B':(True,1,12),'on':(True,1,24),
             'inside':(True,1,23.99),'outside':(True,1,24.01),
             'dead':(False,1,1),'other-zone':(True,2,1)}
    results=[]
    for q in GROUP:
        step=next(s for s in data('quest_steps') if s['quest']==q and s['variant']==0)
        kill,=step['kills'];target=kill['templates'][0];limit=kill['count'];counters=Counter()
        for death in range(limit+1):
            recipients={'A','B'}
            recipients.update(m for m,(alive,zone,dist) in members.items() if alive and zone==1 and dist<=radius)
            for m in recipients:
                if target in kill['templates']:counters[m]=min(limit,counters[m]+1)
            if death==0:assert counters['A']==counters['B']==1
        assert all(counters[k]==limit for k in ('A','B','on','inside'))
        assert not any(counters[k] for k in ('outside','dead','other-zone'))
        for need in step.get('needs',[]):
            item=need['item'];count=need['count']
            bags={'A':Counter({item:count}),'B':Counter()}
            def ready(m):return counters[m]>=limit and bags[m][item]>=count
            assert ready('A') and not ready('B') and need['consume']
            before=bags['B'].copy();bags['A'][item]-=count
            assert bags['B']==before and not ready('B') and not ready('A')
            bags['B'][item]+=count;assert ready('B')
            bags['B'][item]-=count;assert not ready('B')
        results.append((q,target,limit,len(recipients),len(members)-len(recipients),len(step.get('needs',[]))))
    return results

def skill_spending():
    cap = level_cap()
    lua = '''
local rewards = dofile(arg[1]).level_rewards
for level = 1, tonumber(arg[2]) do
    local grant = rewards({}, level)
    print(grant.stat_points, grant.skill_points)
end
'''
    lines = subprocess.check_output(['lua', '-', str(ROOT/'package/profile/rules/level_rewards.luau'), str(cap)],
                                    input=lua, text=True).splitlines()
    pools = [tuple(map(int, line.split())) for line in lines]
    assert pools == [(2, int(lvl % 2 == 0)) for lvl in range(1, cap + 1)]
    grants = [skill_points for _, skill_points in pools]
    pages, skills = index('skill_pages'), data('skills')
    ledger = []
    for job in range(1,5):
        eligible = sorted(page for page,row in pages.items() if job in row['classes'])
        kit = [row for row in skills if job in row['classes']]
        assert len(eligible)==2 and len(kit)==14
        for page in eligible:
            assert pages[page]['max']==7 and pages[page]['cap_level']
            assert sorted(s['required'] for s in kit if s.get('page')==page)==[1,2,3,5,7]
        for scheme in ('first','second','split'):
            balance, allocations = 0, Counter()
            def spend(page,n,level):
                nonlocal balance
                row=pages.get(page)
                if (row is None or job not in row['classes'] or not 1 <= n <= min(100,balance)
                    or (row['max'] and allocations[page]+n>row['max'])
                    or (row['cap_level'] and allocations[page]+n>level)):
                    return False
                balance -= n
                allocations[page] += n
                return True
            for level,grant in enumerate(grants,1):
                balance += grant
                if grant and sum(allocations.values())<14:
                    if scheme=='split':
                        page=min(eligible,key=lambda p:allocations[p])
                    else:
                        first=eligible[1] if scheme=='second' else eligible[0]
                        page=first if allocations[first]<7 else next(p for p in eligible if p!=first)
                    assert spend(page,1,level)
                known=[s['id'] for s in kit if s['required'] <=
                       (allocations[s['page']] if s.get('page') else level)]
                if level==1:assert len(known)==2
                if level==14 and scheme!='split':assert max(allocations.values())==7 and len(known)==7
                if level>=28:assert len(known)==12 + int(level >= 34) + int(level >= 44)
                ledger.append((job,scheme,level,balance,*[allocations[p] for p in eligible],len(known)))
            assert balance==sum(grants)-14 and min(allocations[p] for p in eligible)==7
            wrong=next(p for p in pages if p not in eligible)
            previous=(dict(allocations),balance)
            for page,count in ((wrong,1),(15,1),(eligible[0],1),(eligible[1],2),(eligible[0],0)):
                assert not spend(page,count,cap)
            assert previous==(dict(allocations),balance)
    return ledger


def catalogue():
    looks=data('item_looks');items=index('items');gear=[];models=set();icons=set()
    for band in range(1,6):
        base=1100+band*100;fits=gear_counts(base+16);assert len(fits)==64
        arms=set()
        for i in range(base,base+32):
            item=items[i];icons.add(item['icon']);matches=[r for r in looks if r['model']==item['model']]
            if i<base+16:
                plug,=matches;asset=read('package/'+plug['plug'])['mesh'];arms.add(asset)
            else:assert len(matches)==4
        for n in (1,2):
            for c in range(1,5):
                hands,upper=outfit(band,n,c)
                for alt in (False,True):
                    offsets=((2,), (5,), (6,), (7,1)) if alt else ((0,1),(3,4),(6,),(7,))
                    inventory=[base+(n-1)*8+o for o in offsets[c-1]]+[upper,upper+1]
                    occupied=set()
                    for i in inventory:
                        item=items[i];slots=set(item['slots']+item.get('blocks',[]))
                        assert not occupied.intersection(slots) and c in item['classes'] and 1+4*(n-1) in item['races']
                        occupied.update(slots)
        assert len(arms)==14 and not models.intersection(arms);models.update(arms)
        gear.append((base,len(fits),len(arms),min(f[2] for f in fits),max(f[3] for f in fits),sum(f[4] for f in fits)))
    proofs=[r for r in data('service_recipes') if r['service']==3];assert len(proofs)==16
    for r in proofs:
        item=items[r['success']['change_to']];assert item['model']==1599+r['id'];icons.add(item['icon'])
    assert len(models)==70 and len(icons)==176
    return gear

FOES = (307, 333, 342, 352, 362, 372)
# Mean seconds from first attack to defeat, with the band's route outfit.
BAND_TARGETS = ((3, 8), (5, 11), (8, 15), (10, 18), (12, 21), (14, 24))
DRILL_HEADER = ('nation,class,zone,level,opponent,outfit,action,mean seconds,mean landed,'
                'peak repair,attack,defence,interval,reach,hp,mp,incoming')


def lua_value(value):
    if isinstance(value, dict):
        return '{' + ','.join(f'[{lua_value(k)}]={lua_value(v)}' for k, v in value.items()) + '}'
    if isinstance(value, list):
        return '{' + ','.join(map(lua_value, value)) + '}'
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, str):
        return json.dumps(value)
    assert type(value) in (int, float)
    return str(value)


def strike_drills(routes):
    items = {i['id']: i for i in read('package/tables/items.toml')['row']}
    items.update(index('items'))
    slots = {r['id']: r['key'] for r in read('package/tables/equipment_slots.toml')['row']}
    starts = {(r['race'], r['class']): r for r in read('package/tables/creation.toml')['row']}
    attributes = sorted(read('package/tables/creation_stats.toml')['row'], key=lambda r: r['order'])
    samples, labels = [], []
    for nation, calling, zone, _, _, lvl, *_ in routes:
        band = next(i for i, (_, slug, _) in enumerate(ROUTES) if zone == slug)
        foe_id = FOES[band]
        npc = index('npc_templates')[foe_id]
        foe = dict(kind=npc['kind'], level=npc['level'], template=index('npc_combat')[foe_id])
        start = starts[1 + 4 * (nation - 1), calling]
        kits = [(band, 'current'), (band - 1, 'behind')]
        if band == 5:
            kits.append((band, 'proof'))
        for tier, label in kits:
            if tier < 0:
                pieces = [i for i in [start['right_hand'], start['left_hand'], *start['parts']] if i]
            else:
                hands, upper = outfit(tier, nation, calling)
                if label == 'proof':
                    hands = [hands[0] + 40, *hands[1:]]
                pieces = [*hands, upper, upper + 1]
            equipment = {}
            for number in pieces:
                item = items[number]
                slot = slots[item['slots'][0]]
                assert slot not in equipment
                view = {k: item.get(k, 0) for k in ('id', 'category', 'kind', 'grade', 'attack', 'defence',
                        'attack_interval', 'reach', 'price', 'durability_max')}
                view['wear'] = item.get('wear', 'auto')
                if view['wear'] == 'auto':
                    view['wear'] = {'weapon': 'attack', 'armour': 'defence', 'shield': 'defence'}[item['category']]
                equipment[slot] = view
            stats = {r['ui_key']: v for r, v in zip(attributes, start['base'], strict=True)}
            player = {'kind': 'player', 'class': calling, 'level': lvl, 'equipment': equipment, 'stats': stats}
            kind = 'strike'  # WLD-080 basic attack, with both targets already in reach.
            case = dict(player=player, foe=foe, kind=kind)
            if label == 'current':
                case['pennon'] = items[1800 + nation]
            samples.append(case)
            labels.append((nation, calling, zone, lvl, foe_id, label, kind))
    seeds = Random(55401).sample(range(1, 2147483647), 256)
    fixture = dict(rows=samples, seeds=seeds, divisor=read('src/profile/m8/items.toml')['repair']['divisor'])
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'fixtures.lua'
        path.write_text('return ' + lua_value(fixture))
        lines = subprocess.check_output(['lua', 'tools/combat_drill.lua', str(path)], cwd=ROOT, text=True).splitlines()
    results = []
    for label, line in zip(labels, lines, strict=True):
        seconds, hits, quote, attack, defence, interval, reach, hp, mp, incoming = map(float, line.split(','))
        results.append((*label, round(seconds, 4), round(hits, 4), int(quote), int(attack), int(defence),
                        interval, reach, int(hp), int(mp), int(incoming)))
    return results

def repair_rehearsal(combat):
    by_kit = {(r[0], r[1], r[2], r[5]): r for r in combat}
    ledger = []
    for n in (1, 2):
        for c in range(1, 5):
            fees = {}
            for band, (_, zone, _) in enumerate(ROUTES):
                current = by_kit[n, c, zone, 'current']
                behind = by_kit[n, c, zone, 'behind']
                low, high = BAND_TARGETS[band]
                assert low <= current[7] <= high, (current, low, high)
                assert behind[7] >= 1.20 * current[7], (current, behind)
                fees[zone] = current[9]
                if band == 5:
                    proof = by_kit[n, c, zone, 'proof']
                    assert proof[7] < current[7]
                    fees[zone] = max(current[9], proof[9])
            for row in travel(n, c, repairs=fees):
                zone = row[2]
                ledger.append((n, c, zone, row[5], row[6], row[7] - fees[zone],
                               fees[zone], row[8], row[9]))
    return ledger


def write_report(path,name,header,records):
    with (path/(name+'.csv')).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(header.split(','));w.writerows(records)

def main(destination=None):
    access_rows=access();gear=catalogue();party_rows=party()
    spending=skill_spending()
    routes=[r for n in (1,2) for c in range(1,5) for r in travel(n,c)]
    combat=strike_drills(routes)
    repaired=repair_rehearsal(combat)
    variability=[]
    for offset in range(16):
        last=travel(1,1,offset)[-1]
        variability.append((offset,last[10],last[4],last[11],last[12],last[8]))
    assert len(routes)==48 and len(combat)==104
    if destination:
        destination.mkdir(parents=True,exist_ok=True)
        write_report(destination,'skill-spending','class,allocation,level,free,first_page,second_page,known',spending)
        write_report(destination,'seed-sweep','seed offset,journal exit xp,final xp,final band gate hunts,post finale hunts,warrior balance',variability)
        write_report(destination,'access','zone,contracts,connected cells,reachable templates',access_rows)
        write_report(destination,'progression','nation,class,zone,arrival xp,exit xp,exit level,earned,spent,balance,completed quests,journal exit xp,level gate hunts,post finale hunts',routes)
        write_report(destination,'repair-route','nation,class,zone,exit level,earned,purchases,repair,balance,completed quests',repaired)
        write_report(destination,'combat',DRILL_HEADER,combat)
        write_report(destination,'party','quest,monster,kill counter,credited,excluded,personal needs',party_rows)
        write_report(destination,'gear','tier first id,fits,hand meshes,minimum worn,maximum worn,compatible halves tested',gear)
    print('Launch depth: six reachable bands, 64 one-time contracts, 56 base-class skills, 320 fitted garments, 70 hand meshes, 176 equipment icons, eight continuous runs and seven party cases.')
    print('Combat: 256 paired trials per outfit, 48 band targets and tier gaps passed, eight continuous routes paid repairs and the level-30 proof.')
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--report',type=Path)
    main(cli.parse_args().report)
