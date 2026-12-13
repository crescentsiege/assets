"""Place the upper Weir courts and rasterise their static walk obstacles at one metre."""
import math
from dataclasses import dataclass
from functools import cache
import json
import sys
from front_basin import ROOT,P,PADS,COURTS,HALF,heights,sample,road,court_edge,channel,np,Image
from forts import SIZES
from bays import dress
import stores
import basalt
from front import paving
import carr
import pools
sys.path.insert(0,str(ROOT/'tools'))
from check_reach import collision_mesh
sys.path.insert(0, str(ROOT/'src'))
from zones.boundaries import close_band, wall
from zones.waygates import with_waygates

@dataclass
class Prop:
    asset:str
    x:float
    z:float
    yaw:float=0
    scale:tuple=(1,1,1)
    event:int=0
    kind:int=0
    lift:float=0

# x, z of the hinge; gate leaf runs into positive local X.
GATES={312:(216,261,90),314:(296,251,-90),316:(225,137,90),318:(287,375,-90)}


def span(key,a,b):
    dx,dz=b[0]-a[0],b[1]-a[1]
    n=math.ceil(math.hypot(dx,dz)/12)
    for i in range(n):
        t=(i+.5)/n
        yield Prop(key,a[0]+dx*t,a[1]+dz*t,math.degrees(math.atan2(-dz,dx)),
                   (math.hypot(dx,dz)/(12*n),1,1))


def buildings():
    for key,(x,z) in COURTS.items():
        w,h=HALF[key]
        wall='levee-wall' if key=='reedcut' else 'curtain'
        for side in (-1,1):
            xx=x+side*w
            for a,b in [(-h,-5.1),(5.1,h)]:yield from span(wall,(xx,z+a),(xx,z+b))
            for end in (-1,1):yield Prop('bastion',xx,z+end*h,22.5)
            # Entrances at either end of the cross street; a third opening
            # in each long wall leads to the bridge or to a permanent bypass.
            zz=z+side*h
            for a,b in [(-w,-6.5),(6.5,w)]:yield from span(wall,(x+a,zz),(x+b,zz))
        landmark={'crown':('gauge-head',-11,-19),'reedcut':('skiff-cradle',-4,4),'kiln':('brick-stack',-2,6)}[key]
        yield Prop(landmark[0],x+landmark[1],z+landmark[2],event={'reedcut':319,'kiln':320}.get(key,0))
        # Outworks flank the open road. The yard stays clear for the assembly.
        if key=='reedcut':
            for side in (-1,1):
                for u in (-17,16):
                    yield Prop('obj/blocking/sedge/mooring-bitts',x+side*(w+5),z+u,84,(1.7,)*3)
                yield Prop('obj/blocking/lockyard/net-shed',x+side*(w+12),z+14,side*25,(1.10,)*3)
                yield Prop('obj/blocking/sedge/rope-punt',x+side*(w+17),z+10,side*47,(1.25,)*3)
            for xx in (-13,8):
                yield Prop('obj/blocking/sedge/rope-punt',x+xx,z+10,83,(1.25,)*3)
                yield Prop('obj/blocking/sedge/mooring-bitts',x+xx,z+16)
            yield Prop('obj/blocking/lockyard/net-shed',x+17,z-13,30)
        if key=='kiln':
            for side in (-1,1):
                yield Prop('obj/blocking/chalkbank/spoil-sledge',x+side*38,z-10,side*23,(1.5,)*3)
                yield Prop('obj/blocking/embercut/wash-stones',x+side*43,z-15,side*55,(1.55,)*3)
                yield Prop('obj/blocking/chalkbank/rake-rack',x+side*40,z+9,side*65,(1.3,)*3)
            yield Prop('obj/blocking/chalkbank/lime-kiln',x+18,z-10,-24,(1.45,)*3)
            for xx in (-8,8):yield Prop('ramp-cheek',x+xx,z-31,90)
        if key=='crown':
            for side in (-1,1):
                xx=x+side*w
                for offset in (-8,8):
                    yield Prop('bastion',xx,z+offset,22.5,(.72,1.18,.72))
                yield Prop('obj/blocking/fen/lamp-post',xx+side*6,z-8,side*35,(1.45,)*3)
                yield Prop('obj/blocking/lockyard/net-shed',xx+side*13,z+13,side*65)
            # Salvaged wall feet, stores and a grounded haul sledge flank the
            # central instrument. Leave the crossing and both axial aisles open.
            # A pair of solid breastworks in front of the assembly. A five-metre
            # centre aisle leads to the instrument, with room around either end.
            for side in (-1, 1):
                yield Prop('levee-wall',x+7.6*side,z-6,side*11,(.83,.44,.83))
            for dx,dz,yaw in [(-13,-7,18),(14,7,-22),(-12,14,-68),(15,-13,64)]:
                yield Prop('levee-wall',x+dx,z+dz,yaw,(.53,.34,.81))
            for dx,dz,yaw in [(-10.5,-9.5,22),(-12.5,-10.5,14),(12.5,10.5,-18)]:
                yield Prop('obj/blocking/supply-chest',x+dx,z+dz,yaw,(1.13,)*3)
            yield Prop('obj/blocking/chalkbank/spoil-sledge',x+12,z-8,-49,(1.30,1.05,1.30))
            # A load lodged against the rear parapet is visible behind the assembly.
            yield Prop('obj/blocking/chalkbank/spoil-sledge',x+7,z+19,71,(1.58,1.2,1.58))
            for dx,dz,lift in [(9.5,18.5,0),(9.5,19.5,0),(9.5,19.0,.84),(-13.5,13.5,0)]:
                yield Prop('obj/blocking/supply-chest',x+dx,z+dz,20,(1.4,1.3,1.4),lift=lift)
            yield Prop('obj/blocking/tower/fallen-ashlar',x-16,z+15,29,(1.18,.8,1))
            yield Prop('obj/blocking/weir/gauge-tower',x+29,z-23,25)
            yield Prop('obj/blocking/weir/wheelhouse',x+29,z+24,-40)
            # The lower standard gets its own clamp where the top of its
            # cloth meets the pole. Leave the gauge interaction clear.
            yield Prop('seal-socket',245,237,180,lift=14.65)
            yield Prop('charter-seat',239,240,56)
            yield Prop('siege-stone',256,257.75,0)
            yield Prop('obj/blocking/weir/central-gauge',x,z,0,(1.3,)*3,310)
            for xx in (-6,6):yield Prop('obj/blocking/sedge/mooring-bitts',x+xx,z+29)
    for gate,(x,z,yaw) in GATES.items():
        sign=1 if yaw==90 else -1
        yield Prop('gate-leaf',x,z,yaw,event=gate,kind=61)
        # A short stone spindle carries the separate rocking lever part.
        lx,lz=x-3.2*sign,z+1.7*sign
        yield Prop('obj/blocking/chalkbank/datum-stone',lx,lz,0,(.82,.40,.82))
        yield Prop('lift-arm',lx,lz,yaw,event=gate-1,kind=62,lift=.93)
    for nation,(x,z) in PADS.items():
        town='stillmere' if nation==1 else 'embercut'
        yield Prop('obj/blocking/bays/'+town+'-gate',x-6 if nation==1 else x+6,z,90)
        yield Prop('obj/blocking/bays/'+town+'-awning',x,z-12,174)
    for key,x,z in [('weir/ruler-board',56,237),('weir/cloak-counter',64,236),('lockyard/net-shed',62,230)]:
        yield Prop('obj/blocking/'+key,x,z)


def landscape_props():
    rng=np.random.default_rng(8405)
    for i,(x,z) in enumerate(rng.uniform(6,506,(3600,2))):
        if road(x,z)<10 or any(court_edge(x,z,k)<5 for k in COURTS):continue
        edge=min(x,z,512-x,512-z)
        bank=abs(x-channel(z))
        if edge<41 and i%3:
            key='obj/blocking/forest/'+('silver-fir','forked-beech','low-coppice')[(i//3)%3]
            scale=rng.uniform(1.5,2.65)
        elif bank<15 and heights(x,z)<6.8:
            key='obj/decor/sedge/reed-bed' if z<320 else 'obj/decor/spillway/river-stones'
            scale=rng.uniform(1.75,3.7)
        elif 16<bank<46 and i%4==0:
            key='obj/blocking/forest/low-coppice' if z<300 else 'obj/blocking/tower/fallen-ashlar'
            scale=rng.uniform(1,1.8)
        elif 10<road(x,z)<24 and i%3==0:
            key='obj/decor/meadow/white-clover' if z<305 else 'obj/decor/spillway/river-stones'
            scale=rng.uniform(.9,1.8)
        else:continue
        yield Prop(key,x,z,rng.uniform(0,360),(scale,)*3,lift=-.13)
    # Loose field boundaries and abandoned stonework on the islands between
    # the routes. Keep breaks in each hedgerow and the paved road shoulders clear.
    field_rng=np.random.default_rng(19218)
    for rx,rz in ((122,228),(133,254),(146,276),(171,253),(184,197),
                  (197,177),(202,221),(188,306),(201,334),(168,354),
                  (151,147),(117,158),(144,378),(119,347),(193,112)):
        for east in (False,True):
            cx=512-rx if east else rx
            cz=rz+field_rng.uniform(-4,4)
            angle=field_rng.uniform(0,math.pi)
            for i in range(field_rng.integers(4,8)):
                step=(i-2)*field_rng.uniform(2.7,4.1)
                x=cx+math.cos(angle)*step+field_rng.uniform(-1.8,1.8)
                z=cz+math.sin(angle)*step+field_rng.uniform(-2.4,2.4)
                if road(x,z)<11 or any(court_edge(x,z,k)<9 for k in COURTS):continue
                shrub=i%3!=1 and rz<350
                asset='forest/low-coppice' if shrub else 'tower/fallen-ashlar'
                scale=field_rng.uniform(1.25,2.1)
                yield Prop('obj/blocking/'+asset,x,z,field_rng.uniform(0,360),
                           (scale*1.15,scale*(.72 if shrub else .86),scale),lift=-.20)
    for i in range(145):
        x=float(rng.uniform(68,111));z=float(rng.uniform(180,333))
        if road(x,z)<9 or heights(x,z)<13:continue
        grade=math.hypot((heights(x+1,z)-heights(x-1,z))/2,(heights(x,z+1)-heights(x,z-1))/2)
        if grade>.72:continue
        asset='obj/blocking/tower/fallen-ashlar' if i%3 else 'obj/blocking/forest/low-coppice'
        for xx in (x,512-x):
            scale=rng.uniform(1.06,2.55)
            yield Prop(asset,xx,z,17*i,(scale,scale*.85,scale),lift=-.29)
    for x,z in [(150,167),(184,145),(173,221),(186,235),(143,338),(191,363)]:
        for xx in (x,512-x):
            yield Prop('obj/blocking/sedge/mooring-bitts',xx,z+8,15,(1.3,)*3)
            yield Prop('obj/blocking/fen/lamp-post',xx+1,z+9,0,(.93,)*3)


FLAGS=[(41,245,237,15.2,5.5,3.5,48),(42,249.25,136,7.4,3.7,3.6,-36),
       (43,254,386,9.8,6,4.3,36),(44,245,237,11.8,3.9,3,180)]


@cache
def bounds(asset):
    pts=collision_mesh(P/(asset+'.glb')).reshape(-1,3)
    return pts.min(axis=0),pts.max(axis=0)


def build():
    coords=np.arange(512)+.5;x,z=np.meshgrid(coords,coords)
    h=heights(x,z);dz,dx=np.gradient(h)
    walk=(np.hypot(dx,dz)<.75)&(h>5.15)&(x>4)&(x<508)&(z>4)&(z<508)
    lines=['terrain="terrain/weir.csterrain"','ray_top=88','[grid]','sub_cell_size=2','sub_cells_per_cell=8']
    for o in [*buildings(),*carr.skyline(landscape_props())]:
        if (o.asset.startswith(("obj/blocking/forest/","obj/blocking/woodlot/","obj/blocking/aspen/"))
                and abs(o.x-channel(o.z))<16 and sample(o.x,o.z)<5.02):
            continue
        asset=o.asset if '/' in o.asset else 'obj/blocking/front/'+o.asset
        a=math.radians(o.yaw);sn,cs=math.sin(a),math.cos(a)
        loc=[round(float(o.x),4),round(sample(o.x,o.z)+o.lift,4),round(float(o.z),4)]
        lines+=['','[[objects]]','shape='+json.dumps(asset+'.glb'),'position='+str(loc),
                f'rotation=[0,{math.sin(a/2):.8f},0,{math.cos(a/2):.8f}]','scale='+str([round(float(v),5) for v in o.scale])]
        if o.event:lines.append('event_id='+str(o.event))
        if o.kind:lines.extend(['event_kind='+str(o.kind),'flags={movable=true,part_collision=true}'])
        if '/blocking/' not in asset or o.asset=='gate-leaf':continue
        lo,hi=bounds(asset);lo,hi=lo*o.scale,hi*o.scale
        radius=int(np.ceil(max(np.hypot(a,b) for a in (lo[0],hi[0]) for b in (lo[2],hi[2]))))+2
        j,i=int(o.z),int(o.x)
        window=np.s_[max(0,j-radius):j+radius+1,max(0,i-radius):i+radius+1]
        rx,rz=x[window]-o.x,z[window]-o.z
        u,v=rx*cs-rz*sn,rx*sn+rz*cs
        walk[window]&=~((u>=lo[0]-.23)&(u<=hi[0]+.23)&(v>=lo[2]-.23)&(v<=hi[2]+.23))
    def same_hull(original,variant):
        if not np.array_equal(collision_mesh(P/original),collision_mesh(P/variant)):
            raise ValueError(f"Walk obstacle changed: {original} to {variant}")
    dress(lines,same_hull)
    stores.dress(lines,walk)
    basalt.dress(lines)
    paving.dress(lines)
    carr.groves(lines,walk)
    pools.dress(lines)
    for slot,x,z,elev,w,h,yaw in FLAGS:
        a=math.radians(yaw)/2
        lines+=['','[[flags]]',f'position=[{x},{sample(x,z)+elev:.4f},{z}]',
                f'rotation=[0,{math.sin(a)},0,{math.cos(a)}]',f'emblem_slot={slot}',
                'divisions=8',f'width={w}',f'height={h}','speed=1.25','amplitude=0.24']
        if slot!=44:lines.append('texture="environment/standards/neutral.ktx2"')
    for tracks in (['front/across-the-muster'], ['front/across-the-muster','weir/underflow'],
                   ['front/chain-in-the-cut']):
        slots=[f'{{sound="sound/ambience/{track}.opus"}}' for track in tracks]
        slots+=['{}']*(4-len(slots))
        lines+=['','[[sound_sets]]','loops=['+','.join(slots)+']',
                'music="music/weir/weight-of-the-gates.opus"']
    # Disjoint rectangles also switch correctly under AUD-061's current-area fast path.
    for index,(near,far) in enumerate(((0,218),(218,318),(318,512))):
        lines+=['','[[sound_areas]]',f'min=[0,{near}]',f'max=[512,{far}]',f'set={index}']
    close_band(walk, 32)
    lines.append(wall(512, 32))
    (P/'zones/weir.zone.toml').write_text(with_waygates('weir', '\n'.join(lines)))
    Image.fromarray(np.uint8(walk)*255).save(ROOT/'src/zones/weir-walk.png')


if __name__=='__main__':build()
