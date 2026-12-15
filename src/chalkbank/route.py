"""Place the working quarry and trace the server walk mask against the same hulls."""
import math, tomllib
from pathlib import Path
import numpy as np
from PIL import Image
from basin import ROOT,P,WHARF,FORK,BENCH,ROUTES,ground,coast,distance,quarry
from works import SIZES
from talus import dress
import sys
sys.path.insert(0,str(ROOT/'tools'))
from check_reach import collision_mesh
sys.path.insert(0, str(ROOT/'src'))
from zones import hunting
import heath
import scarp
import cartways
import thorn
import inlet
from zones.boundaries import close_band, wall
from zones.waygates import with_waygates

LANDMARKS=[('wharf-crane',48,37,70),('weigh-table',53,46,14),('datum-stone',84,103,18),
           ('lime-kiln',165,109,-13),('spoil-sledge',108,135,25),('rake-rack',159,112,13),
           ('bench-beacon',176,184,-10)]
def placements():
    local='obj/blocking/chalkbank/'
    for name,x,z,a in LANDMARKS:yield local+name,x,z,a,1
    for x,z in [(83,92),(92,112),(103,125),(117,151),(151,166),(183,156)]:
        yield local+'datum-stone',x,z,11,.60
    yield local+'chalk-bench',132,123,0,1
    yield 'obj/blocking/weighhouse/counting-house',58,48,-21,.93
    yield 'obj/blocking/sedge/rope-punt',43,31,68,.95
    rng=np.random.default_rng(9603)
    for j in range(108):
        x=rng.uniform(3,253);z=rng.uniform(1,7)
        yield 'obj/blocking/forest/'+('silver-fir','forked-beech','low-coppice')[j%3],x,z,j*29,rng.uniform(.95,1.6)
    for i in range(1500):
        x,z=rng.uniform(2,254,2)
        path=min(float(distance(x,z,r)) for r in ROUTES)
        if z<coast(x)+4 or path<6 or any(math.hypot(x-a,z-b)<10 for _,a,b,_ in LANDMARKS):continue
        if quarry(x,z)>1.0:continue
        rim=min(x,256-x,256-z)
        if rim<11 or (np.sin(x/15)+np.cos(z/17)>1.3 and i%2==0):
            yield 'obj/blocking/forest/'+('forked-beech','silver-fir','low-coppice')[i%3],x,z,i*31,.8+rng.random()*.65
        elif (abs(x-128)<19 and abs(z-127)<44) or i%13==0:
            yield 'obj/blocking/tower/fallen-ashlar',x,z,i*49,.8+rng.random()*1.6
        elif i%3==0:
            yield 'obj/decor/meadow/'+('white-clover','oxeye-drift')[i%2],x,z,i*17,1+rng.random()
def position(x,z):
    return [x,round(float(ground(x,z)),4),z]
def build():
    lines=['terrain="terrain/chalkbank.csterrain"','ray_top=90','[grid]','sub_cell_size=2','sub_cells_per_cell=8']
    z,x=np.mgrid[.5:256,.5:256];walk=(ground(x,z)>3.2)&(z>coast(x)+1)&(x>3)&(x<253)&(z<253)
    rise=np.hypot(ground(x+.5,z)-ground(x-.5,z),ground(x,z+.5)-ground(x,z-.5))
    walk &= (quarry(x,z)<.2)|(rise<.85)
    masks={}
    for asset,cx,cz,angle,scale in placements():
        yaw=math.radians(angle);h=ground(cx,cz)
        if asset.endswith('/chalk-bench'):h=16
        if asset.endswith('/rope-punt'):h=2.85
        lines+=['','[[objects]]',f'shape="{asset}.glb"',f'position={[round(float(cx),4),round(float(h),4),round(float(cz),4)]}',f'rotation={[0,round(math.sin(yaw/2),8),0,round(math.cos(yaw/2),8)]}',f'scale={[round(scale,5)]*3}']
        service={'datum-stone':501,'weigh-table':502,'rake-rack':503}.get(asset.rsplit('/',1)[-1])
        if service and scale==1:lines.append(f'event_id={service}')
        if '/blocking/' in asset:
            if asset not in masks:
                v=collision_mesh(P/(asset+'.glb')).reshape(-1,3);masks[asset]=(v.min(0),v.max(0))
            lo,hi=masks[asset];u=(x-cx)*math.cos(yaw)-(z-cz)*math.sin(yaw);v=(x-cx)*math.sin(yaw)+(z-cz)*math.cos(yaw)
            walk &= ~((u>=lo[0]*scale-.3)&(u<=hi[0]*scale+.3)&(v>=lo[2]*scale-.3)&(v<=hi[2]*scale+.3))
    audio=Path(__file__).with_name('areas.toml')
    if audio.exists():lines.append(audio.read_text().rstrip())
    walk = hunting.district("chalkbank", walk, ground, lines)
    dress(lines)
    heath.dress(lines,walk)
    scarp.dress(lines)
    cartways.dress(lines)
    thorn.vary(lines)
    inlet.dress(lines)
    from zones.roadside import plant
    from yard import STOCK
    from talus import OUTCROPS, HERBS, CHIPS
    plant("chalkbank",lines,walk,ground,{
        "goods":("blocking/weighhouse",tuple(STOCK)),
        "spoil":("blocking/talus",tuple(OUTCROPS)),
        "tree":("blocking/downwood",tuple(thorn.THORNS)),
        "log":("blocking/copse",tuple(heath.LOGS)),
        "brush":("decor/thickets",tuple(heath.BRAMBLES)),
        "herbs":("decor/downland",tuple(HERBS)),
        "chips":("decor/downland",tuple(CHIPS)),
    },rows_per_side=4)
    close_band(walk, 24)
    lines.append(wall(1024, 24))
    (P/'zones/chalkbank.zone.toml').write_text(with_waygates('chalkbank', '\n'.join(lines)))
    Image.fromarray(np.uint8(walk)*255).save(ROOT/'src/zones/chalkbank-walk.png')
if __name__=='__main__':build()
