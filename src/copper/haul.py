"""Set out the wet industrial route and its upper haul-road return."""
import math,json,sys
import numpy as np
from PIL import Image
from sluices import P,ROOT,QUAY,GATE,LOW,HAUL,PANS,ground,distance,pan_edge
sys.path.insert(0, str(ROOT/'src'))
from zones import hunting
from zones.boundaries import close_band, wall
from zones.waygates import with_waygates
from plant import SIZES
from channels import dress
STATIONS=(('ore-platform',39,39,16),('ore-hopper',47,49,32),('sample-bench',67,68,16),
          ('pump-shed',136,94,-24),('pump-wheel',130,97,0),('sample-bench',143,101,20),
          ('splitter-gate',202,173,42),('haul-beacon',199,189,-25))
def places():
    for k,x,z,yaw in STATIONS:yield k,x,z,yaw,1
    for a,b,w,h in PANS:
        for sign in (-1,1):
            for xx in np.arange(a-w+2.55,a+w,5.05):yield 'pan-wall',xx,b+sign*h,0,1
            for zz in np.arange(b-h+2.55,b+h,5.05):yield 'pan-wall',a+sign*w,zz,90,1
    for a,b in zip(LOW[1:-1],LOW[2:]):
        dx,dz=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dz);theta=math.degrees(math.atan2(dx,dz))
        for t in (np.arange(int(length/5.5))+.5)/(length/5.5):
            yield 'launder',a[0]+dx*t+dz*5.15/length,a[1]+dz*t-dx*5.15/length,theta,1
    for i in range(8):yield 'delivery-pipe',141+i*3.8,95+i*3.2,50,1
    for x,z in ((39,91),(76,151),(144,181),(180,188)):yield 'haul-beacon',x+5,z,0,1
    bank_rng=np.random.default_rng(815)
    for cx,cz,w,h in PANS:
        for j in range(38):
            theta=bank_rng.uniform(0,2*math.pi);r=bank_rng.uniform(1.13,1.65)
            x=cx+r*(w+2)*math.cos(theta);z=cz+r*(h+2)*math.sin(theta)
            if pan_edge(x,z)<2 or min(distance(x,z,r) for r in (LOW,HAUL))<3.7:continue
            yield ('obj/decor/sedge/reed-bed' if j%3 else 'obj/decor/meadow/white-clover'),x,z,j*53,bank_rng.uniform(.40,.90)
    for a,b in zip(HAUL[1:-1],HAUL[2:]):
        for t in (.22,.48,.76):
            x=a[0]+(b[0]-a[0])*t+6;z=a[1]+(b[1]-a[1])*t-5
            yield 'obj/decor/spillway/river-stones',x,z,93*t,1.25
    rng=np.random.default_rng(5355)
    for i,(x,z) in enumerate(rng.uniform(3,253,(1100,2))):
        if min(distance(x,z,r) for r in (LOW,HAUL))<6 or pan_edge(x,z)<4 or any(math.hypot(x-a,z-b)<9 for _,a,b,_ in STATIONS):continue
        if min(x,z,256-x,256-z)<13 or (x<97 and z>110 and i%2==0):
            yield 'obj/blocking/forest/'+('forked-beech','low-coppice','silver-fir')[i%3],x,z,i*73,rng.uniform(.7,1.18)
        elif i%17==0:yield 'obj/decor/spillway/river-stones',x,z,i*28,rng.uniform(.82,1.6)
def build():
    sys.path.insert(0,str(ROOT/'tools'));from check_reach import collision_mesh
    z,x=np.mgrid[.5:256,.5:256];walk=(pan_edge(x,z)>1)&(x>3)&(z>3)&(x<253)&(z<253)
    out=['terrain="terrain/copper.csterrain"','ray_top=84','[grid]','sub_cell_size=2','sub_cells_per_cell=8'];boxes={}
    for key,cx,cz,yaw,scale in places():
        shape=key if '/' in key else 'obj/blocking/copper/'+key;h=ground(cx,cz)
        a=math.radians(yaw);co=math.cos(a);si=math.sin(a)
        if key=='pan-wall':h=3+.059*cz+.018*cx-.83
        out+=['','[[objects]]',f'shape="{shape}.glb"',f'position={json.dumps([round(float(q),4) for q in (cx,h,cz)])}',
              f'rotation={[0,round(math.sin(a/2),7),0,round(math.cos(a/2),7)]}',f'scale={[round(float(scale),4)]*3}']
        event={(67,68):701,(143,101):702,(202,173):703}.get((cx,cz))
        if event:out.append(f'event_id={event}')
        if '/blocking/' in shape:
            if shape not in boxes:
                v=collision_mesh(P/(shape+'.glb')).reshape(-1,3);boxes[shape]=(v.min(0),v.max(0))
            lo,hi=boxes[shape];u=(x-cx)*co-(z-cz)*si;v=(x-cx)*si+(z-cz)*co
            walk &= ~((u>=lo[0]*scale-.25)&(u<=hi[0]*scale+.25)&(v>=lo[2]*scale-.25)&(v<=hi[2]*scale+.25))
    beds=ROOT/'src/copper/beds.toml'
    if beds.exists():out.append(beds.read_text().rstrip())
    walk = hunting.district("copper", walk, ground, out)
    dress(out)
    from stockyards import dress as yards
    yards(out,walk)
    from oxides import dress as cliffs
    cliffs(out)
    from cartmarks import dress as roadside
    roadside(out)
    from pinon import dress as trees
    trees(out,walk)
    from liners import dress as retaining_walls
    retaining_walls(out)
    from spoil import dress as ore
    ore(out)
    from zones.roadside import plant
    from copse import STORES, LOGS, BRAMBLES
    from talus import HERBS, OUTCROPS, CHIPS
    from woodlot import FIR, COPSE
    plant("copper",out,walk,ground,{
        "goods":("blocking/copse",tuple(STORES)),
        "spoil":("blocking/talus",tuple(OUTCROPS)),
        "tree":("blocking/woodlot",tuple(FIR)+tuple(COPSE)),
        "log":("blocking/copse",tuple(LOGS)),
        "brush":("decor/thickets",tuple(BRAMBLES)),
        "herbs":("decor/downland",tuple(HERBS)),
        "chips":("decor/downland",tuple(CHIPS)),
    })
    from stockyards import windbreaks
    windbreaks(out,walk)
    close_band(walk, 18)
    # Do not leave isolated spawnable cells between successive trough hulls.
    walk[1:-1,1:-1] &= walk[:-2,1:-1] | walk[2:,1:-1] | walk[1:-1,:-2] | walk[1:-1,2:]
    out.append(wall(1024, 18))
    (P/'zones/copper.zone.toml').write_text(with_waygates('copper', '\n'.join(out)));Image.fromarray(np.uint8(walk)*255).save(ROOT/'src/zones/copper-walk.png')
    env=(P/'environment/reach.csenv').read_text()
    for old,new in {'#CCD4C8FF':'#E1CCAAFF','#82ABC9FF':'#96AFB9FF','#F4DEB8FF':'#F1C89DFF'}.items():env=env.replace(old,new)
    (P/'environment/copper.csenv').write_text(env)
if __name__=='__main__':build()
