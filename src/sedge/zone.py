"""Assemble the ferry's shared placements and its staged server navigation."""
from pathlib import Path
import json,math,sys,tomllib
import numpy as np
from PIL import Image
from land import BOARS,SHEDS,bank,south,rim,ford,tow,ground
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from check_reach import collision_mesh
sys.path.insert(0, str(ROOT/'src'))
from zones import hunting
from zones.boundaries import close_band, wall
from zones.waygates import with_waygates
from strand import dress

def placements():
    from rigging import moorings
    yield from moorings()
    rng=np.random.default_rng(718)
    def place(shape,x,z,scale=1,angle=None,sink=0):
        return ('obj/'+shape+'.glb',x,z,ground(x,z)-sink,
                rng.uniform(-180,180) if angle is None else angle,scale)
    def grove(x,z,s,sink=.05):
        # The distant terrain drops its intermediate crest samples. Sink
        # trees on the two outer banks far enough to meet the coarse slope.
        if min(x,z)<9:
            foot=ground(max(8,x),max(8,z))
            sink=max(sink,ground(x,z)-foot-1.4)
        tree=rng.choice(('forked-beech','silver-fir','low-coppice'),p=(.45,.31,.24))
        return place('blocking/forest/'+tree,x,z,s,sink=sink)
    # The skyline follows the crest instead of tracing a straight row of trunks.
    for side in range(4):
        for along in np.arange(1.7,127,2.6):
            deep=rng.uniform(1.8,5.5)
            x,z=((along,deep),(128-deep,along),(along,128-deep),(deep,along))[side]
            yield grove(x,z,rng.uniform(.83,1.28),sink=.38)
    # Pocket woods define the north headlands, the coppiced boar cover and the
    # south-bank marsh hummocks. Keep the pens and the shed doors clear.
    for cx,cz,rx,rz,count in ((18,86,14,17,35),(41,82,11,14,25),(64,109,20,12,42),
                              (94,90,15,9,30),(112,77,8,18,24),(35,111,19,8,26),
                              (74,81,6,6,10),(28,10,17,3,16),(66,14,13,4,19),(94,13,9,4,12)):
        for _ in range(count):
            a=rng.uniform(0,2*np.pi);r=rng.uniform(.1,1)**.5
            x,z=cx+rx*r*np.cos(a),cz+rz*r*np.sin(a)
            if any(abs(x-bx)<5 and abs(z-bz)<5 for bx,bz in BOARS):continue
            if any(abs(x-sx)<4.4 and abs(z-sz)<4.4 for sx,sz,_,_ in SHEDS):continue
            if 34<x<40 and 10<z<16:continue
            yield grove(x,z,rng.uniform(.71,1.18))
    for cx,cz in ((18,90),(53,96),(95,92),(112,71),(45,21),(76,19)):
        # Rubble on each outcrop follows a fracture, with tall, embedded slabs
        # on the crest and small weathered fragments at the foot.
        angle=.77*cx+.18*cz
        for i in range(13):
            t=rng.uniform(-5,5);across=rng.normal(0,1.15)
            x=cx+t*np.cos(angle)-across*np.sin(angle)
            z=cz+t*np.sin(angle)+across*np.cos(angle)
            size=(2.8-.38*abs(t))*rng.uniform(.74,1.23)
            yield place('blocking/tower/fallen-ashlar',x,z,size,angle*180/np.pi+i*23,sink=.16*size)
    # Broken colonies follow the actual shallow shelf. Open leads show the water
    # between the seed heads and give the cutter a route to the dry bank.
    for cx,width in ((14,5),(25,8),(38,5),(51,3),(82,5)):
        for _ in range(int(width*7)):
            x=cx+rng.uniform(-width,width)
            z=south(x)+rng.uniform(-3.2,2.8)+1.05*np.sin(.67*x)
            if not 1.96<ground(x,z)<3.65:continue
            yield place('decor/sedge/reed-bed',x,z,rng.uniform(.76,1.30))
    for bx,bz in BOARS:
        for a in (-2.8,-1.9,.2,.8,2.4):
            x,z=bx+6.3*np.cos(a),bz+5.4*np.sin(a)
            if any(abs(x-px)<4.8 and abs(z-pz)<4.8 for px,pz in BOARS):continue
            yield place('blocking/forest/low-coppice',x,z,rng.uniform(.75,1.08))
    for x,z,a,size in SHEDS:
        yield place('blocking/lockyard/net-shed',x,z,size,a)
    for shape,x,z,s,a in (('blocking/ferry/sample-rack',87,53,1,8),
                          ('blocking/supply-chest',99,56,.85,-27),
                          ('blocking/ferry/quench-trough',101,61,.9,58),
                          ('decor/accord-road-banner',86,49,.75,10),
                          ('blocking/sedge/mooring-bitts',82,54,.85,8)):
        yield place(shape,x,z,s,a)
    for centre in range(4, 126, 5):
        for i in range(5):
            x = float(np.clip(centre + rng.uniform(-2, 2), 1, 127))
            z = float(bank(x) + rng.choice([rng.uniform(1.6,3.2), rng.uniform(9.8,13.5)]))
            if 18 < x < 33 or 87 < x < 95:
                continue
            flower = 'oxeye-drift' if centre % 3 == 0 else 'white-clover'
            yield f'obj/decor/meadow/{flower}.glb', x, z, ground(x,z), rng.uniform(-180,180), rng.uniform(.75,1.16)
    if (HERE/'fittings.toml').exists():
        for row in tomllib.loads((HERE/'fittings.toml').read_text())['place']:
            for x,z,y,angle,scale in row['instances']:
                yield 'obj/blocking/sedge/'+row['name']+'.glb',x,z,(ground(x,z) if y=='ground' else float(y)),angle,scale

    for manifest in sorted(HERE.glob('extension-*.toml')):
        for rec in tomllib.loads(manifest.read_text())['object']:
            x,z=rec['xz']
            yield (rec['shape'],x,z,ground(*rec.get('base',[x,z]))+rec.get('lift',0),rec.get('angle',0),1)

def build():
    z,x=np.mgrid[.5:128,.5:128];dry=z-bank(x)
    walk=((dry>1)|(z<south(x)-1)|((ford(x,z)>.65)&(ground(x,z)>2.60))) & (rim(x,z)<5.5)
    walk &= (x>4)&(x<124)&(z>4)&(z<124)
    zone=['terrain = "terrain/sedge.csterrain"','ray_top = 64','[grid]','sub_cell_size = 2','sub_cells_per_cell = 8']
    cache={}
    for asset,cx,cz,y,angle,scale in placements():
        a=math.radians(angle);c,s=math.cos(a),math.sin(a)
        zone+=['','[[objects]]',f'shape = "{asset}"',f'position = [{cx:.4f},{y:.4f},{cz:.4f}]',f'rotation = [0,{math.sin(a/2):.8f},0,{math.cos(a/2):.8f}]',f'scale = [{scale:.5f},{scale:.5f},{scale:.5f}]']
        if not asset.startswith('obj/blocking/'):
            continue
        if y-ground(cx,cz)>2.1:continue  # overhead signage clears a walking character
        if asset not in cache:cache[asset]=collision_mesh(ROOT/'package'/asset).reshape(-1,3)
        vertices=cache[asset]*scale
        # Conservative footprint in the shape's own horizontal axes, expanded by half a cell.
        u=(x-cx)*c-(z-cz)*s;v=(x-cx)*s+(z-cz)*c
        if asset == 'obj/blocking/charter/lockkeepers-hall.glb':
            # Five disjoint box hulls leave two aisles and the entrance navigable.
            for box in vertices.reshape(-1,36,3):
                lo,hi=box.min(axis=0)-.35,box.max(axis=0)+.35
                walk &= ~((lo[0]<=u)&(u<=hi[0])&(lo[2]<=v)&(v<=hi[2]))
            continue
        lo=vertices.min(axis=0)-.5;hi=vertices.max(axis=0)+.5
        walk &= ~((lo[0]<=u)&(u<=hi[0])&(lo[2]<=v)&(v<=hi[2]))
    if (HERE/'sound-areas.toml').exists():zone.append((HERE/'sound-areas.toml').read_text().rstrip())
    walk = hunting.district("sedge", walk, ground, zone)
    dress(zone)
    import backwaters
    backwaters.dress(zone,walk)
    import marl
    marl.dress(zone)
    import towpath
    towpath.dress(zone)
    import soundings
    soundings.dress(zone)
    close_band(walk, 7)
    zone.append(wall(1024, 7))
    (ROOT/'package/zones/sedge.zone.toml').write_text(with_waygates('sedge', '\n'.join(zone)))
    Image.fromarray(walk.astype('uint8')*255).save(ROOT/'src/zones/sedge-walk.png')
if __name__=='__main__':build()
