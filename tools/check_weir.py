"""Check objective, wave, travel and wearable joins on the staged weir release."""
from pathlib import Path
from check_charter import ROOT,read,rows
from check_sedge import reachable
from PIL import Image
import numpy as np
from check_chalkbank import floor as terrain_height
from functools import cache

def check_spillway(area):
    """Only the two bridge decks may carry walking cells above water."""
    from check_reach import collision_mesh
    pond,=read("package/terrain/spillway.terrain.toml")["water"]
    rows,cols=pond["rows"],pond["columns"]
    p=np.array([v["position"] for v in pond["vertices"]]).reshape(rows,cols,3)
    a,b,c,d=p[1:,:-1],p[:-1,:-1],p[:-1,1:],p[1:,1:]
    assert (np.cross(b-a,c-a)[...,1]>0).all()
    assert (np.cross(c-a,d-a)[...,1]>0).all()
    assert np.linalg.norm(p-pond["centre"],axis=-1).max()<=pond["radius"]
    assert (p[...,1]==2.7).all() and pond["ceiling"]>=2.7
    for edge in (p[0],p[-1],p[:,0],p[:,-1]):
        for x,_,z in np.linspace(edge[:-1],edge[1:],9).reshape(-1,3):
            assert terrain_height("spillway",x,z)>pond["ceiling"],("edge",x,z)
    scene=read('package/zones/spillway.zone.toml')
    bridges=[]
    for obj in scene["objects"]:
        if obj['shape'].split('/')[-1] in ('lamplight-span.glb','timber-hall.glb'):
            points=collision_mesh(ROOT/'package'/obj["shape"]).reshape(-1,3)+obj["position"]
            assert points[:,1].min()>pond["ceiling"]
            bridges.append((points.min(axis=0),points.max(axis=0)))
    assert len(bridges)==2
    counts=[0,0]
    for u,v in area:
        x,z=u+.5,v+.5
        if terrain_height("spillway",x,z)>pond["ceiling"]:
            continue
        found=[j for j,(lo,hi) in enumerate(bridges) if lo[0]<x<hi[0] and lo[2]<z<hi[2]]
        assert len(found)==1,("flooded approach",u,v)
        counts[found[0]]+=1
    assert min(counts)>0
    print(f"Spillway: {len(area)} connected cells, {counts} over water, {2*(rows-1)*(cols-1)} upward triangles.")


def check():
    war=read('src/profile/m12/war.toml');nation,siege,event=war['war']
    assert nation['zones']==siege['zones']==[3] and event['zones']==[4] and event['victory']==['cleared']
    assert len({w['id'] for w in war['war']})==3 and war['castle'][0]['war']==siege['id']
    objectives=list(rows('war_objectives').values())
    assert len({(o['war'],o['index']) for o in objectives})==len(objectives)
    zone=read('package/zones/weir.zone.toml')
    placed={o['event_id'] for o in zone['objects'] if 'event_id' in o}
    server=read('src/zones/weir.cszsrv')
    for o in objectives:
        if o['kind']=='monument':assert any(s.get('objective')==o['link'] and s['war']==o['war'] for s in server['spawn'])
        else:assert o['link'] in placed
    assert all(s['object'] in placed and s['gate'] in placed for s in server['switch'])
    waves=list(rows('war_waves').values());assert [(w['at'],w['count']) for w in waves]==[(0,4),(30,3),(65,1)]
    wave_start, = [s['at'] for s in event['steps'] if s['action'] == 'waves']
    assert event['joinable'] and 0 < event['steps'][0]['at'] < wave_start
    for sample in read('src/profile/m12/wave-session.toml')['sample']:
        emitted=sum(w['count'] for w in waves if wave_start + w['at'] <= sample['at'])
        alive=emitted-sample['defeated']
        assert alive==sample['alive'] and sample['cleared']==(emitted==8 and alive==0)
    @cache
    def connected(name):
        a=np.asarray(Image.open(ROOT/f'src/zones/{name}-walk.png'))
        start=read(f'src/zones/{name}.cszsrv')['start']['position']
        return reachable(a,(int(start[0]),int(start[2])))
    area=connected('spillway')
    assert len(area)==np.count_nonzero(np.asarray(Image.open(ROOT/"src/zones/spillway-walk.png")))
    check_spillway(area)
    for w in waves:
        assert w['war']==event['id'] and w['template'] in rows('npc_templates')
        assert all((x,z) in area for x in range(w['x']-3,w['x']+4) for z in range(w['z']-3,w['z']+4))
    for name in ('sedge','weir','spillway'):
        seen=connected(name)
        for w in read(f'src/zones/{name}.cszsrv')['warp']:
            x,z,_=w['trigger']['circle'];assert (int(x),int(z)) in seen
            dest=Path(rows('zones')[w['to_zone']]['server']).stem
            if dest!='reach':
                x,_,z=w['to_position'];assert (int(x),int(z)) in connected(dest)
    for zone_id,slug in ((3,'weir'),(4,'spillway')):
        server=read(f'src/zones/{slug}.cszsrv')
        arrivals=[w['to_position'] for other in ('sedge','weir','spillway')
                  for w in read(f'src/zones/{other}.cszsrv')['warp'] if w['to_zone']==zone_id]
        for x,y,z in [server['start']['position'],*(r['position'] for r in server['spawn']),*arrivals]:
            assert abs(terrain_height(slug,x,z)-y)<.002
    for home in rows('nation_homes').values():
        from math import floor
        dest=Path(rows('zones')[home['zone']]['server']).stem
        seen=connected(dest)
        x,z,u,v=map(floor,home['area']);assert all((a,b) in seen for a in range(x,u+1) for b in range(z,v+1))
    for design in rows('clan_cloaks').values():
        fits=[r for r in rows('item_looks').values() if r['model']==design['plug_model']]
        assert {r['body'] for r in fits}==set(range(1,9)) and all((ROOT/'package'/r['plug']).is_file() for r in fits)
    print(f'Weir: three wars, {len(objectives)} objectives, four linked gate levers, two home areas, eight wave spawns and sixteen cloak fits.')
if __name__=='__main__':check()
