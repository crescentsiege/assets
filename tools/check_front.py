"""Measure walkable route parity, muster exits and closed/open gate geometry for zone 3."""
import heapq
import math
import numpy as np
from PIL import Image
from check_charter import ROOT,read
from check_sedge import reachable
from check_chalkbank import floor

SITES={'Reedcut':(256,132),'Crown':(256,260),'Kiln':(256,380)}


def route_lengths(mask,start,targets):
    """Eight neighbours on a 1 m grid, disallow diagonal movement past a blocked corner."""
    heap=[(0.,*start)]
    best={start:0.};result={}
    remaining=set(targets)
    while heap and remaining:
        d,x,z=heapq.heappop(heap)
        if d!=best[(x,z)]:continue
        if (x,z) in remaining:
            result[(x,z)]=d;remaining.remove((x,z))
        for a,b in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            xx,zz=x+a,z+b
            if not (0<=xx<mask.shape[1] and 0<=zz<mask.shape[0] and mask[zz,xx]):continue
            if a and b and not (mask[zz,x] and mask[z,xx]):continue
            cost=d+(math.sqrt(2) if a and b else 1)
            if cost<best.get((xx,zz),math.inf):
                best[(xx,zz)]=cost;heapq.heappush(heap,(cost,xx,zz))
    assert not remaining,(start,remaining)
    return result


def check_pools(info,zone,mask):
    ponds=info["water"]
    assert len(ponds)==4
    for pond in ponds:
        rows,cols=pond["rows"],pond["columns"]
        p=np.array([v["position"] for v in pond["vertices"]]).reshape(rows,cols,3)
        a,b,c,d=p[1:,:-1],p[:-1,:-1],p[:-1,1:],p[1:,1:]
        assert (np.cross(b-a,c-a)[...,1]>0).all()
        assert (np.cross(c-a,d-a)[...,1]>0).all()
        assert (p[...,1]==5).all() and pond["ceiling"]>=5
        assert np.linalg.norm(p-pond["centre"],axis=-1).max()<=pond["radius"]
        for edge in (p[0],p[-1],p[:,0],p[:,-1]):
            for x,_,z in np.linspace(edge[:-1],edge[1:],7).reshape(-1,3):
                assert floor("weir",x,z)>pond["ceiling"],("exposed edge",x,z)
        for z in range(int(p[...,2].min()),math.ceil(p[...,2].max())):
            for x in range(int(p[...,0].min()),math.ceil(p[...,0].max())):
                if mask[z,x]:
                    assert floor("weir",x+.5,z+.5)>pond["ceiling"],("flooded cell",x,z)
    counts=[0,0]
    for obj in zone["objects"]:
        x,y,z=obj["position"]
        if not 225<x<287 or y>=5:
            continue
        assert "/blocking/" not in obj["shape"],("submerged prop",obj)
        if "/shallows/" in obj["shape"] or "/banks/" in obj["shape"]:
            assert abs(floor("weir",x,z)-y)<.001 and .07<5-y<.44,(obj["shape"],x,y,z)
            counts[int("/banks/" in obj["shape"])]+=1
    assert counts[0]>=60 and counts[1]>=180,counts
    print(f"Weir pools: {counts[0]} shoals and {counts[1]} rush beds.")


def check():
    server=read('src/zones/weir.cszsrv');zone=read('package/zones/weir.zone.toml')
    info=read('package/terrain/weir.terrain.toml')
    assert (info['samples_per_side'],info['cell_size'])==(257,2)
    mask=np.asarray(Image.open(ROOT/'src/zones/weir-walk.png'))>0
    assert mask.shape==(512,512)
    check_pools(info,zone,mask)
    pads={r['nation']:(int(r['position'][0]),int(r['position'][2])) for r in server['bind']}
    assert 350<=math.dist(pads[1],pads[2])<=400
    # The darkest stripe followed the old needle-shaped grade. Read the
    # delivered 16-bit grid in metres for the two cross-sections at the pads.
    heightmap=np.asarray(Image.open(ROOT/'package'/info['height']['image']),dtype=float)
    low,high=info['height']['range']
    metres=low+heightmap*((high-low)/65535)
    for strip in (metres[128,32:70],metres[128,::-1][32:70]):
        assert np.abs(np.diff(strip)).max()/info['cell_size']<3
    for o in zone['objects']:
        x,_,z=o['position']
        if abs(x-256)<22 and abs(z-256)<22 and (
            o['shape'].startswith('obj/blocking/galleries/') or
            o['shape'].endswith(('levee-wall.glb','supply-chest.glb','spoil-sledge.glb'))
        ):
            assert not mask[int(z),int(x)],('walkable through cover',o['shape'],x,z)
    boards={o['event_id']:o for o in zone['objects'] if 'event_id' in o}
    assert {f['emblem_slot'] for f in zone['flags']}=={41,42,43,44}
    sig={r['slot'] for r in read('src/profile/m12/wkc.toml')['wkc']['objective_flags']}
    assert sig=={f['emblem_slot'] for f in zone['flags'] if f.get('texture')}
    motions={(r['kind'],r['open']):r for r in read('src/tables/object_motions.toml')['row']}
    closed=mask.copy()
    for sw in server['switch']:
        gate=boards[sw['gate']]
        for obj in [gate,boards[sw['object']]]:
            assert obj['flags']['movable'] and obj['flags']['part_collision']
            for opened in (False,True):
                motion=motions[obj['event_kind'],opened]
                assert motion['parts'][0]['part']==0 and motion['rate']>0
        a,b,c,d=sw['block']
        x,y,z=gate['position']
        assert abs(c-a-1)<.01 and 10<=d-b<10.2 and a<=x<=c and b<=z<=d
        zz,xx=np.mgrid[:512,:512]+.5
        closed[(xx>=a)&(xx<=c)&(zz>=b)&(zz<=d)]=False
        assert np.all(mask[math.ceil(b):math.floor(d),int(x)]),(sw,'gate width')
    assert len(server['switch'])==4
    for state,grid in [('open',mask),('closed',closed)]:
        routes=[route_lengths(grid,p,list(SITES.values())) for p in (pads[1],pads[2])]
        for k,p in SITES.items():
            a,b=[r[p] for r in routes]
            assert max(a,b)/min(a,b)<=1.10,(state,k,a,b)
            print(f'{state:6} {k:7}: west {a:.1f} m, east {b:.1f} m; gap {(max(a,b)/min(a,b)-1)*100:.2f}%')
    # North and south must independently carry players past the shoulder.
    z,x=np.mgrid[:512,:512]
    for nation,(px,pz) in pads.items():
        for s in (-1,1):
            approach=mask & ((z-pz)*s>=0) & ((x<148) if nation==1 else (x>364))
            end=(141 if nation==1 else 371,256+s*56)
            assert end in reachable(approach,(px,pz)),(nation,end)
    for r in server['spawn']:
        x,y,z=r['position'];assert mask[int(z),int(x)] and abs(y-floor('weir',x,z))<.001
    for war in read('src/profile/m12/war.toml')['war']:
        if 3 in war['zones']:assert war['cap']==64 and war['arrival_protect']==8


if __name__=='__main__':check()
