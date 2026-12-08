"""The public sounding camp and old outlet, with independent side roads to the war sites."""
import sys,math,json
import numpy as np
from PIL import Image
from banks import ROOT,P,CAMP,OUTLET,WEST,EAST,POOLS,shore,distance,ground
sys.path.insert(0, str(ROOT/'src'))
from zones.waygates import with_waygates
STATIONS=[('sounding-tent',19,39,135),('proof-anvil',31,39,10),('datum-pair',48,50,22),
          ('float-cradle',63,80,-20),('wire-mast',111,119,18),('warning-frame',158,139,5)]
def places():
    for k,x,z,angle in STATIONS:yield k,x,z,angle,1
    for k,x,z,yaw,scale in [('gauge-tower',147,150,44,.85),('sluice-gate',164,135,42,1.35),('central-gauge',98,94,23,1),('wheelhouse',128,80,90,.85)]:
        yield 'obj/blocking/weir/'+k,x,z,yaw,scale
    for x,z in [(52,71),(74,107),(102,134),(134,147),(174,146)]:yield 'wire-mast',x,z,25,.84
    for x,z in [(150,127),(153,124),(157,122),(161,120),(165,118)]:
        yield 'obj/blocking/weir/sluice-gate',x,z,58,.9
    rng=np.random.default_rng(8842)
    for i,(x,z) in enumerate(rng.uniform(2,190,(1250,2))):
        if min(distance(x,z,r) for r in (WEST,EAST))<4 or any(math.hypot(x-a,z-b)<6 for _,a,b,_ in STATIONS):continue
        sh=shore(x,z)
        if -1<sh<4 and i%2==0:yield 'obj/decor/sedge/reed-bed',x,z,i*53,rng.uniform(.53,.95)
        elif sh>4 and min(x,z,192-x,192-z)<10:yield 'obj/blocking/forest/'+('silver-fir','forked-beech','low-coppice')[i%3],x,z,i*34,rng.uniform(.72,1.20)
        elif sh>2 and i%8==0:yield ('obj/decor/spillway/river-stones' if i%3 else 'obj/decor/meadow/white-clover'),x,z,i*27,rng.uniform(.7,1.55)
def build():
    sys.path.insert(0,str(ROOT/'tools'));from check_reach import collision_mesh
    z,x=np.mgrid[.5:192,.5:192];walk=(shore(x,z)>.6)&(x>3)&(z>3)&(x<189)&(z<189)
    out=['terrain="terrain/terrace.csterrain"','ray_top=70','[grid]','sub_cell_size=2','sub_cells_per_cell=8'];boxes={}
    for key,cx,cz,yaw,scale in places():
        shape=key if '/' in key else 'obj/blocking/terrace/'+key
        a=math.radians(yaw);co=math.cos(a);si=math.sin(a)
        out+=['','[[objects]]',f'shape="{shape}.glb"',f'position={[round(float(k),4) for k in (cx,ground(cx,cz),cz)]}',
              f'rotation={[0,round(math.sin(a/2),7),0,round(math.cos(a/2),7)]}',f'scale={[round(float(scale),4)]*3}']
        event={(48,50):801,(63,80):802,(111,119):803,(158,139):804}.get((cx,cz))
        if event:out.append(f'event_id={event}')
        if '/blocking/' in shape:
            if shape not in boxes:
                vertices=collision_mesh(P/(shape+'.glb')).reshape(-1,3);boxes[shape]=(vertices.min(0),vertices.max(0))
            lo,hi=boxes[shape];u=(x-cx)*co-(z-cz)*si;v=(x-cx)*si+(z-cz)*co
            walk &= ~((u>=lo[0]*scale-.25)&(u<=hi[0]*scale+.25)&(v>=lo[2]*scale-.25)&(v<=hi[2]*scale+.25))
    # The dry shelf east of the sounding tent lies clear of the levelling encounters.
    for code, center in ((0, [90, 35]), (1, [114, 35]), (2, [102, 49]), (821, [90, 35]), (822, [114, 35]), (823, [102, 49])):
        out += ['', '[[areas]]', f'code={code}',
                f'geometry={{ shape="circle", center={center}, radius=2 }}']
    beds=ROOT/'src/terrace/beds.toml'
    if beds.exists():out.append(beds.read_text().rstrip())
    (P/'zones/match-court.zone.toml').write_text('\n'.join(out)+'\n')
    (P/'zones/terrace.zone.toml').write_text(with_waygates('terrace', '\n'.join(out)));Image.fromarray(np.uint8(walk)*255).save(ROOT/'src/zones/terrace-walk.png')
    env=(P/'environment/reach.csenv').read_text().replace('#CCD4C8FF','#C8D1C8FF').replace('#82ABC9FF','#96B6BCFF')
    (P/'environment/terrace.csenv').write_text(env)
if __name__=='__main__':build()
