"""A pile-supported lamp road over three pools and a second dry tow around the peat islands."""
import json,math,sys
from pathlib import Path
import numpy as np
from PIL import Image
from mire import P,ROOT,BIND,HOUSE,LAMP,DRY,POOLS,ground,pool_edge,distance
sys.path.insert(0, str(ROOT/'src'))
from zones import hunting
from zones.boundaries import close_band, wall
from zones.waygates import with_waygates
from poolside import dress
STATIONS=[('reedwright-house',30,52,138),('leaning-lamphouse',212,180,-15),('wick-frame',40,50,20),
          ('medicine-rack',46,146,-25),('shade-cradle',201,178,45)]
LAMPS=[(57,65),(84,76),(110,96),(137,116),(164,136),(188,157)]
def placements():
    for key,x,z,yaw in STATIONS:yield key,x,z,yaw,1
    for x,z in LAMPS:yield 'lamp-post',x,z,18,1
    for x,z in ((30,85),(45,120),(86,180),(144,198),(179,199)):yield 'island-waymark',x,z,-24,1
    a=np.array(LAMP[1]);b=np.array(LAMP[-2]);length=np.linalg.norm(b-a);n=math.ceil(length/4.96)
    for t in (np.arange(n)+.5)/n:
        x,z=a+(b-a)*t;yield 'boardwalk',x,z,math.degrees(math.atan2(*(b-a))),1
    rng=np.random.default_rng(817)
    for i,(x,z) in enumerate(rng.uniform(2,254,(2100,2))):
        road=min(distance(x,z,LAMP),distance(x,z,DRY))
        if road<5 or any(math.hypot(x-a,z-b)<8 for _,a,b,_ in STATIONS):continue
        shore=pool_edge(x,z)
        if -4<shore<3 and i%2==0:
            yield 'obj/decor/sedge/reed-bed',x,z,i*39,rng.uniform(.65,1.45)
        elif min(x,z,256-x,256-z)<13 or (shore>6 and math.sin(x*.07)+math.cos(z*.09)>1.35):
            yield 'obj/blocking/forest/'+('forked-beech','low-coppice','silver-fir')[i%3],x,z,i*37,rng.uniform(.80,1.28)
        elif shore>2 and i%11==0:yield 'obj/decor/meadow/white-clover',x,z,i*37,1.3
def build():
    sys.path.insert(0,str(ROOT/'tools'))
    from check_reach import collision_mesh
    z,x=np.mgrid[.5:256,.5:256]
    walk=(ground(x,z)>3.16)&(x>3)&(z>3)&(x<253)&(z<253)
    out=['terrain="terrain/fen.csterrain"','ray_top=65','[grid]','sub_cell_size=2','sub_cells_per_cell=8']
    boxes={}
    for key,cx,cz,yaw,scale in placements():
        shape=key if '/' in key else 'obj/blocking/fen/'+key;h=ground(cx,cz)
        if key=='boardwalk':h=3.69
        if key=='lamp-post':h=max(2.69,h)
        a=math.radians(yaw);co=math.cos(a);si=math.sin(a)
        out+=['','[[objects]]',f'shape="{shape}.glb"',f'position={json.dumps([round(float(q),4) for q in (cx,h,cz)])}',
              f'rotation={[0,round(math.sin(a/2),7),0,round(math.cos(a/2),7)]}',f'scale={[round(float(scale),4)]*3}']
        event={'medicine-rack':602,'shade-cradle':603}.get(key)
        if key=='lamp-post':event={LAMPS[0]:604,LAMPS[2]:605,LAMPS[4]:606}.get((cx,cz))
        if event:out.append(f'event_id={event}')
        if '/blocking/' in shape and key!='boardwalk':
            if shape not in boxes:
                v=collision_mesh(P/(shape+'.glb')).reshape(-1,3);boxes[shape]=(v.min(0),v.max(0))
            lo,hi=boxes[shape];u=(x-cx)*co-(z-cz)*si;v=(x-cx)*si+(z-cz)*co
            walk &= ~((u>=lo[0]*scale-.28)&(u<=hi[0]*scale+.28)&(v>=lo[2]*scale-.28)&(v<=hi[2]*scale+.28))
    areas=Path(__file__).with_name('beds.toml')
    if areas.exists():out.append(areas.read_text().rstrip())
    walk = hunting.district("fen", walk, ground, out)
    dress(out)
    from hollows import dress as plant
    plant(out,walk)
    from cutbank import dress as banks
    banks(out)
    from footpath import dress as roadside
    roadside(out)
    from birch import dress as trees
    trees(out,walk)
    from reflections import dress as margins
    margins(out)
    from narrows import radius, FORD
    z, x = np.mgrid[.5:1024,.5:1024]
    walk &= (radius(x,z) >= .84) | (np.abs(x-FORD) <= 2.5)
    from zones.roadside import plant
    from poolside import MARSH
    from copse import ROCKS, BRAMBLES, LOGS
    from roadwork import LOADS
    from banks import STONES
    plant("fen",out,walk,ground,{
        "goods":("blocking/roadwork",LOADS),
        "spoil":("blocking/copse",tuple(ROCKS)),
        "tree":("blocking/strand",("pool-willow","flood-comb","punt-shade",
                                  "river-braid","night-roost","storm-willow")),
        "log":("blocking/copse",tuple(LOGS)),
        "brush":("decor/thickets",tuple(BRAMBLES)),
        "herbs":("decor/marsh",tuple(MARSH)),
        "chips":("decor/banks",tuple(STONES)),
    })
    from hollows import windbreaks
    windbreaks(out,walk)
    close_band(walk, 18)
    out.append(wall(1024, 18))
    (P/'zones/fen.zone.toml').write_text(with_waygates('fen', '\n'.join(out)))
    Image.fromarray(np.uint8(walk)*255).save(ROOT/'src/zones/fen-walk.png')
    env=(P/'environment/reach.csenv').read_text()
    for old,new in {'#CCD4C8FF':'#B7C9B3FF','#82ABC9FF':'#8EAFAEFF','#F4DEB8FF':'#D8DCC6FF','#BECBC9FF':'#B3C7B8FF'}.items():env=env.replace(old,new)
    (P/'environment/fen.csenv').write_text(env)
if __name__=='__main__':build()
