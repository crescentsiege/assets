"""Check both climbs using the walk grid shipped with the Chalkbank server zone."""
from spawn_geometry import bounds, centre, clearance
from functools import cache
import sys,tomllib
from pathlib import Path
import numpy as np
from PIL import Image
from quest_givers import giver_templates
from check_sedge import reachable
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src/chalkbank'))
from basin import ROUTES,WHARF,FORK,BENCH,distance
def read(path):
    return tomllib.loads((ROOT/path).read_text())
@cache
def surface(zone):
    data=tomllib.loads((ROOT/f'package/terrain/{zone}.terrain.toml').read_text())
    level=data['height'];start,end=level['range']
    return data['cell_size'],start+np.array(Image.open(ROOT/'package'/level['image']),dtype=float)*(end-start)/65535
def floor(zone,x,z):
    side,h=surface(zone);xx=x/side;zz=z/side;i=int(xx);j=int(zz)
    u=xx-i;v=zz-j;a,b=h[j,i:i+2];c,d=h[j+1,i:i+2]
    if (i+j)%2==0:
        y=a+(b-a)*u+(d-b)*v if u>=v else a+(d-c)*u+(c-a)*v
    else:
        y=a+(b-a)*u+(c-a)*v if u+v<=1 else d+(c-d)*(1-u)+(b-d)*(1-v)
    return round(float(y),5)

def check_inlet():
    """Check the upper surface and its margins against the shipped height samples."""
    from shallows import RUSHES, SHOALS
    pond, = read("package/terrain/chalkbank.terrain.toml")["water"]
    rows,cols = pond["rows"],pond["columns"]
    vertices = np.array([v["position"] for v in pond["vertices"]]).reshape(rows,cols,3)
    # TER-041 fixes the diagonal and winding for every water cell.
    a,b = vertices[1:,:-1],vertices[:-1,:-1]
    c,d = vertices[:-1,1:],vertices[1:,1:]
    assert (np.cross(b-a,c-a)[...,1]>0).all(), "inlet faces downwards"
    assert (np.cross(c-a,d-a)[...,1]>0).all(), "fold in inlet"
    assert np.linalg.norm(vertices-pond["centre"],axis=-1).max() <= pond["radius"]
    for rim in (vertices[[0,-1]],vertices[:,[0,-1]]):
        for x,y,z in rim.reshape(-1,3):
            assert floor("chalkbank",x,z)>pond["ceiling"],(x,z,"exposed water edge")
    # This inlet is level and rectangular. A plant rooted above the water
    # or beyond the charted shallows would appear to grow out of dry dirt.
    low,high = vertices.min(axis=(0,1)),vertices.max(axis=(0,1))
    assert low[1]==high[1]
    depths = []
    for item in read("package/zones/chalkbank.zone.toml")["objects"]:
        if Path(item["shape"]).stem not in (*RUSHES,*SHOALS):
            continue
        x,y,z = item["position"]
        assert low[0]<x<high[0] and low[2]<z<high[2],item
        assert abs(floor("chalkbank",x,z)-y)<.0001 and y<low[1],item
        depths.append(low[1]-y)
    assert depths
    print(f"Inlet: {2*(cols-1)*(rows-1):,} upward triangles, {len(depths)} shoals and reed beds "
          f"{min(depths):.2f} to {max(depths):.2f} m below the surface.")


def check():
    check_inlet()
    mask=np.array(Image.open(ROOT/'src/zones/chalkbank-walk.png'))>0
    z,x=np.mgrid[.5:256,.5:256]
    for route in ROUTES:
        assert route[-1] in reachable(mask[:256,:256] & (distance(x,z,route)<5),route[0]),route
    server=read('src/zones/chalkbank.cszsrv')
    seen=reachable(mask,WHARF)
    for p in [server['start'],*server['bind'],*server['spawn']]:
        x,y,z=centre(p, lambda a,b: floor('chalkbank',a,b))
        assert (int(x),int(z)) in seen and abs(y-floor('chalkbank',x,z))<.001,p
    for which,other in [('sedge','chalkbank'),('chalkbank','sedge')]:
        zone=read(f'src/zones/{which}.cszsrv');dest=read(f'src/zones/{other}.cszsrv')
        here=np.array(Image.open(ROOT/f'src/zones/{which}-walk.png'))
        there=np.array(Image.open(ROOT/f'src/zones/{other}-walk.png'))
        def component(a,zone):
            x,_,z=zone['start']['position'];return reachable(a,(int(x),int(z)))
        edge,=[s for s in zone['warp'] if s['to_zone']=={'chalkbank':5,'sedge':2}[other]]
        x,z,r=edge['trigger']['circle'];assert (int(x),int(z)) in component(here,zone)
        x,y,z=edge['to_position']
        assert (int(x),int(z)) in component(there,dest) and abs(y-floor(other,x,z))<.001
        assert all(clearance(x, z, bounds(s)) > 1 for s in dest['spawn'])
    from check_lower_banks import gear_counts, rows, tables, triangles
    markers = rows('quest_locations')
    for pin in (p for p in markers.values() if p.get('zone')==5):
        assert all((int(p['x']),int(p['z'])) in seen for p in pin['points'])
    events = {e['id'] for e in read('src/events/chalkbank.csevt')['event']}
    objects = {o['event_id']:o for o in read('package/zones/chalkbank.zone.toml')['objects'] if 'event_id' in o}
    for obj in server['object']:
        x,y,z=obj['position']
        assert obj['event'] in events and obj['event_id'] in objects
        assert any((i+.5-x)**2+(j+.5-z)**2<obj['range']**2 for i,j in seen)
    party = read('src/profile/m10/world/quests_party.toml')
    assert party['party']['share_range']==24 and party['quests']['kill_credit']=='party'
    if 1300 in rows('items'):
        fits=gear_counts(1316)
        items=rows('items')
        looks=[r for r in tables('item_looks') if 1300<=r['model']<1316]
        meshes=set()
        for look in looks:
            item=items[look['model']]
            plug=read('package/'+look['plug']);meshes.add(plug['mesh'])
            assert plug['joint']==('hand_l' if item['slots']==[1] else 'hand_r')
            assert 50<=triangles(plug['mesh'])<=400
            if item['kind'] not in (2,5):assert plug['trail']['point_b']>plug['trail']['point_a']
        assert len(looks)==16 and len(meshes)==14
        for item in [items[i] for i in range(1300,1332)]:
            assert item['level_min']==11
            with Image.open((ROOT/'package'/item['icon']).with_suffix('.png')) as icon:assert icon.size==(32,32)
        for nation in (1,2):
            for calling in range(1,5):patrol_route(nation,calling)
        print(f'River Patrol: 64 fits, {min(f[2] for f in fits)}–{max(f[3] for f in fits)} triangles dressed, eight funded contract routes.')
    print(f'Chalkbank: {len(seen):,} connected cells, two 5-metre route corridors, both nations’ binds and reciprocal travel.')

def patrol_route(nation, calling):
    from random import Random
    from check_lower_banks import rehearse, rows, tables
    _, _, xp, _, _, purse, _, _ = rehearse(nation, calling)
    levels = {r['level']: r['experience'] for r in tables('levels')}
    def level():
        return 1 + sum(xp >= threshold for threshold in levels.values())
    start_xp, start_purse = xp, purse
    quests, locations = rows('quests'), rows('quest_locations')
    templates, drops = rows('npc_combat'), rows('drop_tables')
    stock = {r['item']: r['price'] for r in tables('shop_items') if r['shop'] in (6,7)}
    choices = [r for r in tables('quest_steps') if nation in r.get('nations',[1,2])
               and calling in r.get('classes',[1,2,3,4])]
    spawned = {s['template'] for s in read('src/zones/chalkbank.cszsrv')['spawn']}
    events = read('src/events/chalkbank.csevt')['event']
    pack = {}
    done = set(range(1,19))
    random = Random(259)
    def encounter(template):
        nonlocal xp, purse
        assert template in spawned
        combat = templates[template]
        xp += combat['experience']
        purse += random.randint(combat['money_min'],combat['money_max'])
        table = combat['drop_table']
        assert drops[table]['mode']=='each' and drops[table]['rolls']==1
        for draw in sorted((e for e in entries if e['table']==table),key=lambda e:e['index']):
            if random.randint(1,1000000)<=draw['chance']:
                assert draw['kind']=='item'
                value=draw['value']
                pack[value]=pack.get(value,0)+random.randint(draw['count_min'],draw['count_max'])
    entries=tables('drop_entries')
    arms=[1300+(nation-1)*8+i for i in ((0,1),(3,4),(6,),(7,))[calling-1]]
    upper=1316+(calling-1)*4+(nation-1)*2
    cost=sum(stock[i] for i in [*arms,upper+1]);purchase=None
    for number in (19,25,23,20,24,26,21,27,28,22):
        quest=quests[number]
        assert set(quest['requires'])<=done and quest['level_min']<=level(),(number,level())
        assert set(giver_templates(quest)) & spawned
        for step in sorted((s for s in choices if s['quest']==number),key=lambda s:s['step']):
            assert step['npc'] in spawned
            for kill in step.get('kills',[]):
                for _ in range(kill['count']):encounter(kill['templates'][0])
            for need in step.get('needs',[]):
                item=need['item']
                if item in (1101,1103,1104):
                    assert any(any(op.get('quest')==number and 'active' in op['status'] for op in e.get('when',[]))
                               and any(op.get('op')=='give_item' and op['item']==item for op in e['do']) for e in events)
                    pack[item]=1
                for _ in range(100):
                    if pack.get(item,0)>=need['count']:break
                    encounter(locations[need['source']]['template'])
                assert need['consume'] and pack.get(item,0)>=need['count']
                pack[item]-=need['count']
            for r in step['rewards']:
                if r['kind']=='experience':xp+=r['count']
                elif r['kind']=='money':purse+=r['count']
            if number==28:
                assert [r['item'] for r in step['rewards'] if r['kind']=='item' and r['pick']==1]==[upper,upper+1]
        if purchase is None and level()>=11 and purse>=cost:
            purchase=level();purse-=cost
        done.add(number)
    assert purchase and 14<=level()<=15,(xp,level(),purchase)
    return nation,calling,start_xp,xp,level(),purchase,cost,purse-start_purse+cost,purse

if __name__=='__main__':check()
