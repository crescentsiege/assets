"""Build one home town's architecture, landscape, placed zone and server walk grid."""
import math
import sys
import tomllib
import numpy as np
from PIL import Image
import land
import masonry
from itertools import chain
from layout import outstations, street_scene, bind_marker, BRIDGE
import country
from land import ROOT, P, ground, shore
sys.path.insert(0, str(ROOT/'src'))
from zones.boundaries import close_band, wall
from zones.waygates import with_waygates

# Coordinates are horizontal world metres. Bind monuments stand beside the activation circles.
PADS={'stillmere': [(30,84),(145,119)], 'embercut': [(38,51),(147,123)]}
BINDS={'stillmere': [(83,91),(144,115)], 'embercut': [(96,87),(144,121)]}
SERVICE={'stillmere':[(71,90),(114,109),(125,106)], 'embercut':[(92,92),(107,94),(129,114)]}

def build(t):
    from check_reach import collision_mesh
    masonry.build(t)
    road_inputs = land.build(t)
    width = country.width(t)
    z,x=np.mgrid[.5:width,.5:width];h=ground(t,x,z)
    dz,dx=np.gradient(h);walk=(np.hypot(dx,dz)<.72)&(x>2)&(x<width-2)&(z>2)&(z<width-2)
    if t=='stillmere':
        walk &= (shore(x,z)>1.4) & (country.lake_distance(x,z)>2.5)
        co,si=math.cos(math.radians(BRIDGE.yaw)),math.sin(math.radians(BRIDGE.yaw))
        u=(x-BRIDGE.x)*co-(z-BRIDGE.z)*si
        v=(x-BRIDGE.x)*si+(z-BRIDGE.z)*co
        walk &= h>4.70
        walk |= (abs(u)<8.35)&(abs(v)<2.02)
    zone=[f'terrain="terrain/{t}.csterrain"','ray_top=80','[grid]','sub_cell_size=2','sub_cells_per_cell=8']
    props=list(chain(street_scene(t,BINDS[t]), outstations(t)))
    for prop in props:
        key,cx,cz,yaw,scale=prop.key,prop.x,prop.z,prop.yaw,prop.scale
        shape=key if '/' in key else f'obj/blocking/{t}/{key}'
        a=math.radians(yaw)
        y=ground(t,cx,cz) if prop.level is None else prop.level
        zone+=['','[[objects]]',f'shape="{shape}.glb"',f'position={[round(float(v),4) for v in (cx,y,cz)]}',
               f'rotation={[0,round(math.sin(a/2),7),0,round(math.cos(a/2),7)]}',f'scale={[round(float(scale*prop.length),4), round(float(scale),4), round(float(scale),4)]}']
        if key==bind_marker(t):
            zone.append('event_id='+str(901+BINDS[t].index((cx+2,cz))))
    if t=="stillmere":
        from streetwork import stillmere
        stillmere(zone)
    else:
        from bazaar import dress
        dress(zone)
    # Resolve the selected mesh before reserving cells. Some of the new
    # trees lean, so their collision extends to one side of the trunk.
    objects=tomllib.loads('\n'.join(zone))['objects']
    for prop, obj in zip(props, objects):
        key,cx,cz,scale=prop.key,prop.x,prop.z,prop.scale
        shape=obj["shape"]
        a=math.radians(prop.yaw);co=math.cos(a);si=math.sin(a)
        if '/blocking/' in shape:
            if prop == BRIDGE:
                boxes=[(-8,b,8,b+.40) for b in (-2.42,2.02)]
            elif key in ('gate','herald'):
                sep=3.72 if key=='gate' else 2.95;half=masonry.SIZES[key][1]/2
                boxes=[(s*sep-1,-half,s*sep+1,half) for s in (-1,1)]
            else:
                vertices=collision_mesh(P/shape).reshape(-1,3)
                lo,hi=vertices.min(0),vertices.max(0)
                boxes=[(lo[0],lo[2],hi[0],hi[2])]
            u=(x-cx)*co-(z-cz)*si;v=(x-cx)*si+(z-cz)*co
            for l,b,r,top in boxes:walk &= ~((u>=l*prop.length*scale-.25)&(u<=r*prop.length*scale+.25)&(v>=b*scale-.25)&(v<=top*scale+.25))
    bed='reach/lake-margin' if t=='stillmere' else 'sedge/sedge-wind'
    for tracks in ([bed],[bed,'chalkbank/kiln-draught']):
        slots=[f'{{sound="sound/ambience/{track}.opus"}}' for track in tracks]
        zone+=['','[[sound_sets]]','loops=['+','.join(slots+['{}']*(4-len(slots)))+']']
    sx,sz=SERVICE[t][1]
    left,right,near,far=sx-9,sx+9,sz-8,sz+8
    for x0,z0,x1,z1,index in [(0,0,width,near,0),(0,far,width,width,0),(0,near,left,far,0),
                              (right,near,width,far,0),(left,near,right,far,1)]:
        zone+=['','[[sound_areas]]',f'min=[{x0},{z0}]',f'max=[{x1},{z1}]',f'set={index}']
    if t=="stillmere":
        from lakeroad import dress
        dress(zone,walk)
        import limescar
        limescar.dress(zone,walk)
        from paving import verges
        verges(zone)
        from lakeside import margin
        margin(zone)
    else:
        from badlands import dress
        dress(zone,walk)
        import sunscarp
        sunscarp.dress(zone,walk)
        from drytrack import sweep
        sweep(zone)
        from drywood import shade
        shade(zone,walk)
        from badlands import thickets
        thickets(zone,walk)
    close_band(walk, 18)
    if t in country.ROADS:
        # Close pockets between neighbouring trunks, walls and steep banks
        # that cannot be entered from the arrival road.
        from check_sedge import reachable
        seen=reachable(walk,(38,83) if t=="stillmere" else (41,52))
        assert len(seen)>walk.sum()*.99
        walk.fill(False)
        cols, rows = np.asarray(list(seen)).T
        walk[rows,cols]=True
    zone.append(wall(width, 18))
    (P/f'zones/{t}.zone.toml').write_text(with_waygates(t, '\n'.join(zone)))
    land.paint_streets(t,*road_inputs)
    Image.fromarray(np.uint8(walk)*255).save(ROOT/f'src/zones/{t}-walk.png')
    env=(P/'environment/reach.csenv').read_text()
    if t=='embercut':
        for before,after in (('#81AFCCFF','#96B5C9FF'),('#BECBC9FF','#D4B49CFF'),('#CCD4C8FF','#DCC5B4FF'),('#82ABC9FF','#A3BCCAFF'),('#414352FF','#756254FF'),('#51495BFF','#776354FF')):
            env=env.replace(before,after)
    (P/f'environment/{t}.csenv').write_text(env)

if __name__=='__main__':
    sys.path.insert(0,str(ROOT/'tools'))
    build(sys.argv[1])
