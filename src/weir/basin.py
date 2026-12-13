"""Twin basin landscapes. Shared shore tiles, separate channels, paths and traversable crossings."""
import json,sys,tomllib
from pathlib import Path
from kit import *
sys.path.insert(0,str(ROOT/'tools'))
from transitions import MOTIFS,orientations,png16
from functools import lru_cache
from audio import write,note,put
sys.path.insert(0, str(ROOT/'src'))
from zones.boundaries import close_band, outer_bank, wall
from zones.waygates import with_waygates
def course(x,lower):
    return 64+(6*np.sin(x/18)+2*np.cos(x/11) if lower else 2*np.sin((x-64)/20))
def muster_berms(x,z):
    # Flared ends leave a route around either side of each national landing.
    result=0
    for cx,cz,sign in ((18,19,1),(110,109,-1)):
        along=((x-cx)+(z-cz))*sign/np.sqrt(2)
        across=((x-cx)-(z-cz))/np.sqrt(2)
        result+=10*np.exp(-((along-7)/3.8)**4-(across/14)**4)
    return result

def ground(x,z,lower):
    edge=np.minimum(np.minimum(x,128-x),np.minimum(z,128-z))
    # The upper gauge occupies a raised masonry island in the split channel.
    dz=abs(z-course(x,lower)); island=0 if lower else np.exp(-((x-64)/6)**4)
    slope=np.clip((dz-1.85)/3.1+island,0,1);slope=slope*slope*(3-2*slope)
    ripple=(.40*np.sin(x/12+.4*np.cos(z/17))+.27*np.cos(z/7+x/28))
    upland=np.clip((dz-9)/16,0,1)
    ridge=2.3*np.exp(-((z-(95+6*np.sin(x/14)))/9)**2)+1.7*np.exp(-((z-(25+5*np.cos(x/18)))/8)**2)
    base = (0 if lower else muster_berms(x,z))+(ripple+ridge)*upland+1.12+3*slope+np.maximum(0,12-edge)*.64+(.22*np.sin(x/13)*np.sin(z/15))*slope
    # The distance mesh interpolates coarse triangles across the foot.
    # Tuck its slope behind the stone, retaining the full 10 m closed rim.
    return outer_bank(x, z, base, 128, 7.38, 33, (8, 45)) if lower else base
def layout(lower):
    if lower:
        return [('catwalk',28,course(28,True),0,0),('catwalk',96,course(96,True),0,0),('central-gauge',22,43,0,0),('sluice-gate',74,82,25,0),('gauge-tower',94,84,-18,0),('ruler-board',33,47,-24,0),('wheelhouse',27,86,18,0)]
    return [('gauge-tower',34,51,12,0),('wheelhouse',94,77,-12,0),('central-gauge',64,64,0,310),
            ('catwalk',44,course(44,False),0,0),('catwalk',83,course(83,False),0,0),
            ('sluice-gate',44,course(44,False)+4.6,0,312),('sluice-gate',83,course(83,False)-4.6,0,314),
            ('gate-lever',47,course(44,False)+6.8,0,311),('gate-lever',80,course(83,False)-6.8,180,313),
            ('ruler-board',30,43,16,0),('cloak-counter',37,41,-16,0)]
def road(x,z,lower):
    # Surveyed paths stop at landings, machinery or the mouth of a pass.
    routes=([
        [(19,44),(26,44),(36,46),(47,46),(59,48),(69,50),(78,47),(89,48),(96,51),(96,65),(96,79),(92,84)],
        [(28,45),(30,51),(28,60),(28,71),(32,78),(46,82),(60,79),(72,80),(84,84),(92,84)],
    ] if lower else [
        [(19,44),(26,43),(33,42),(38,45),(41,50),(44,56),(44,68),(47,73),(59,76),(73,74),(83,76),(94,77),(103,84)],
        [(38,46),(49,49),(59,53),(64,58),(64,66),(64,75)],
        [(59,53),(69,53),(79,56),(83,59),(83,69),(83,76)],
    ])
    field=np.full(np.broadcast(x,z).shape,1e3)
    for route in routes:
        for (x0,z0),(x1,z1) in zip(route,route[1:]):
            dx,dz=x1-x0,z1-z0
            along=np.clip(((x-x0)*dx+(z-z0)*dz)/(dx*dx+dz*dz),0,1)
            field=np.minimum(field,np.hypot(x-x0-along*dx,z-z0-along*dz))
    return field
def cover(x,z,lower):
    path=road(x,z,lower)
    shore=6.8+1.6*np.sin(x/7.8)+.7*np.cos(x/4.1)-abs(z-course(x,lower))
    # A short turf margin keeps the shingle-to-track junctions two-material.
    shingle=np.clip(np.minimum(shore,path-3.95)+.5,0,1)
    track=np.clip(2.05-path+.5,0,1)
    return shingle*shingle*(3-2*shingle),track*track*(3-2*track)

def transition(vertices,textures):
    cells=np.zeros((128,128,4),np.uint16);cells[:,:,1]=65535
    @lru_cache(None)
    def edge(p,material,var,turn):
        for motif,bits in MOTIFS.items():
            options=orientations(bits,p)
            if options:
                key='terrain/sedge-transitions/rush-turf--'+('washed-shingle' if material==1 else 'wheel-track')+'-'+motif+'-'+str(var+1)+'.ktx2'
                return textures.index(key),options[turn%len(options)]
        raise ValueError(p)
    for z,x in np.ndindex(128,128):
        p=tuple(vertices[z:z+2,x:x+2].flat);t=(x*91+z*67+x*z)%8
        cells[z,x,0]=min(p);cells[z,x,2]=t
        if min(p)!=max(p):
            assert min(p)==0 and len(set(p))==2
            cells[z,x,1],cells[z,x,3]=edge(tuple(int(v!=0) for v in p),max(p),(x+z)%2,t)
    return cells
def build_zone(name,lower):
    data=folder('terrain/data/'+name);z,x=np.mgrid[:129,:129];h=ground(x,z,lower)
    Image.fromarray(np.rint(h/48*65535).astype(np.uint16)).save(data/'height.png')
    previous=tomllib.loads((PACKAGE/'terrain/sedge.terrain.toml').read_text());textures=previous['tile_textures']
    stone,path=cover(x,z,lower);png16(data/'cells.png',transition(np.where(path>.5,3,np.where(stone>.5,1,0)),textures))
    zz,xx=np.meshgrid((np.arange(506)-.5)*32/126,(np.arange(506)-.5)*32/126,indexing='ij')
    stone,track=cover(xx,zz,lower)
    far=np.zeros((*xx.shape,3))
    for i,weight in ((0,1-stone-track),(1,stone),(3,track)):
        im=Image.open(PACKAGE/textures[i].replace('.ktx2','.png'))
        low=np.asarray(im.resize((4,4),Image.Resampling.BOX),float)
        mip=sum(np.rot90(t,k) for t in (low,low[:,::-1]) for k in range(4))/8
        colour=mip[np.floor(zz*4).astype(int)%4,np.floor(xx*4).astype(int)%4]
        if i==0:
            pix=np.asarray(im);strokes=pix[np.floor(zz*93+xx*17).astype(int)%256,np.floor(xx*89-zz*23).astype(int)%256]
            colour=colour+[1,2,1]+.15*(strokes-pix.mean(axis=(0,1)))
        far+=weight[...,None]*colour
    if lower:
        from weir import haul
        haul.bake(data)
        pigment,opacity=haul.patina(xx,zz)
        far=far*(1-opacity[...,None])+pigment*opacity[...,None]
    gutter=np.arange(512)//128*126+np.arange(512)%128
    Image.fromarray(np.uint8(far)[np.ix_(gutter,gutter)]).save(data/'far.png')
    terrain=f'samples_per_side=129\ncell_size=1.0\norigin=[0,0]\nlayer_blend="over"\ntile_image="terrain/data/{name}/cells.png"\ntile_textures={json.dumps(textures)}\n[height]\nimage="terrain/data/{name}/height.png"\nrange=[0,48]\n[colour_map]\nimage="terrain/data/{name}/far.png"\npatches_per_record=4\n'
    if lower:
        terrain+='[light_map]\nimage="terrain/data/spillway/ruts.png"\ntexels_per_cell=8\nused_texels=6\ndarkness=1.0\n'
    if lower:
        from weir import drawdown
        pool=drawdown.channel()
    else:
        water=[]
        for side in (1,.5,0,-.5,-1):
            for x0 in range(0,129,4):
                z0=course(x0,lower)+side*4.5
                water.append(f'{{position=[{x0},2.7,{z0:.3f}],colour=4294967295,uv=[{x0*.18:.3f},{1-side:.3f}]}}')
        pool='[[water]]\nkind="pond"\nrows=5\ncolumns=33\ntexture="environment/water/lake.ktx2"\ncentre=[64,2.7,64]\nradius=69\nceiling=2.71\nripple_limit=0.0005\nvertices=[\n'+',\n'.join(water)+'\n]\n'
    (PACKAGE/f'terrain/{name}.terrain.toml').write_text(terrain+pool)
    zone=[f'terrain="terrain/{name}.csterrain"','ray_top=64','[grid]','sub_cell_size=2','sub_cells_per_cell=8']
    zz,xx=np.mgrid[.5:128,.5:128];walk=(ground(xx,zz,lower)>3.45)&(xx>6)&(zz>6)&(xx<122)&(zz<122)
    if not lower:
        dz,dx=np.gradient(muster_berms(xx,zz));walk &= np.hypot(dx,dz)<.72
    def place(asset,x,z,y,a,scale=1,event=0):
        a=np.deg2rad(a)/2;zone.extend(['','[[objects]]',f'shape="{asset}.glb"',f'position=[{x:.4f},{y:.4f},{z:.4f}]',f'rotation=[0,{np.sin(a):.8f},0,{np.cos(a):.8f}]',f'scale=[{scale:.3f},{scale:.3f},{scale:.3f}]'])
        if event:zone.append(f'event_id={event}')
    for module,cx,cz,a,event in layout(lower):
        bridge=module=='catwalk';height=4.13 if bridge else float(ground(cx,cz,lower))
        if module=='gauge-tower':
            height-=.18
        place(KIT+'/'+module,cx,cz,height,a,event=event)
        if bridge:walk|=(abs(xx-cx)<1.3)&(abs(zz-cz)<5)
        elif module!='sluice-gate':
            w,_,d=next(r[2:] for r in MODULES if r[0]==module);angle=np.deg2rad(a)
            u=(xx-cx)*np.cos(angle)-(zz-cz)*np.sin(angle);v=(xx-cx)*np.sin(angle)+(zz-cz)*np.cos(angle)
            walk&=~((abs(u)<w/2+.3)&(abs(v)<d/2+.3))
    rng=np.random.default_rng(481+int(lower))
    for side in range(4):
        for along in np.arange(1,128,2.8):
            edge=rng.uniform(1.6,5.3);cx,cz=((along,edge),(128-edge,along),(along,128-edge),(edge,along))[side]
            shape='forest/'+rng.choice(['silver-fir','forked-beech','low-coppice']) if 7<cz<120 else 'tower/fallen-ashlar'
            place('obj/blocking/'+shape,cx,cz,ground(cx,cz,lower)-.35,rng.uniform(0,360),rng.uniform(.8,1.8))
    # The double sill is built of dressed river blocks. Rubble and trees on
    # the two outer terraces frame the open approaches, not the wave circles.
    from check_reach import collision_mesh
    cache={}
    def barrier(shape,cx,cz,scale,angle,sink):
        asset='obj/blocking/'+shape
        place(asset,cx,cz,ground(cx,cz,lower)-sink,angle,scale)
        if asset not in cache:cache[asset]=collision_mesh(PACKAGE/(asset+'.glb')).reshape(-1,3)
        points=cache[asset]*scale
        theta=np.deg2rad(angle);u=(xx-cx)*np.cos(theta)-(zz-cz)*np.sin(theta);v=(xx-cx)*np.sin(theta)+(zz-cz)*np.cos(theta)
        lo=points.min(axis=0)-.35;hi=points.max(axis=0)+.35
        walk[:]&=~((u>=lo[0])&(u<=hi[0])&(v>=lo[2])&(v<=hi[2]))
    for bank in (-1,1):
        for x0 in np.arange(13,116,2.45):
            z0=course(x0,lower)+bank*(4.6+.32*np.sin(x0*.31))
            if road(x0,z0,lower)<4.3 or (not lower and abs(x0-64)<5):continue
            if lower and (int(x0)//9)%4==0:continue
            barrier('tower/fallen-ashlar',x0,z0,rng.uniform(.89,1.25),rng.uniform(-14,16),.13)
        for i in range(84):
            x0=rng.uniform(9,119);z0=(29 if bank<0 else 96)+5*np.sin(x0/12)+rng.uniform(-5,6)
            if road(x0,z0,lower)<5.8 or (not lower and x0>90 and 77<z0<90):continue
            shape=rng.choice(['forest/low-coppice','forest/forked-beech','forest/silver-fir','tower/fallen-ashlar'],p=[.28,.28,.22,.22])
            barrier(shape,x0,z0,rng.uniform(.8,1.36),rng.uniform(0,360),.15)
    for cx,cz,angle in ([(19,78,41),(76,90,-9)] if lower else [(25,49,14),(99,71,-42),(52,82,12)]):
        barrier('lockyard/net-shed',cx,cz,.81,angle,.08)
    for i in range(112):
        cx=rng.uniform(12,118);cz=rng.uniform(26,94)
        if 2.7<road(cx,cz,lower)<7 and abs(cz-course(cx,lower))>5:
            place('obj/decor/meadow/'+('white-clover' if i%3 else 'oxeye-drift'),cx,cz,ground(cx,cz,lower),rng.uniform(0,360),rng.uniform(.8,1.25))
    if lower:
        # Patches widen between the towpath and the trench. Leave gaps at both
        # bridges, and stop the markings short of the three playable wave circles.
        shore_rng=np.random.default_rng(918)
        for side,centres in [(-1,(18,36,44,55,65,78,88,106)),(1,(21,39,52,67,82,108))]:
            for centre in centres:
                for j in range(11):
                    x=centre+shore_rng.uniform(-3.8,3.8)
                    offset=shore_rng.uniform(3.4,8.5)
                    z=course(x,True)+side*offset
                    if road(x,z,True)<3.1 or min(abs(x-28),abs(x-96))<2.5:continue
                    reed=j%3!=0
                    asset='obj/decor/sedge/reed-bed' if reed else 'obj/decor/spillway/river-stones'
                    scale=shore_rng.uniform(.86,1.38) if reed else shore_rng.uniform(.80,1.35)
                    place(asset,x,z,ground(x,z,True)-.13,shore_rng.uniform(0,360),scale)
        for x,z in [(37,49.7),(54,52.7),(69,55.5),(87,53.3)]:
            barrier('sedge/mooring-bitts',x,z,1.18,13,.14)
            for dx,dz in [(-1.3,.5),(.83,.73)]:
                px,pz=x+dx,z+dz
                place('obj/decor/spillway/river-stones',px,pz,ground(px,pz,True)-.09,31*x,1.09)
            for dx,dz in [(-.9,1.75),(.29,2.4),(1.42,1.6)]:
                px,pz=x+dx,z+dz
                place('obj/decor/sedge/reed-bed',px,pz,ground(px,pz,True)-.09,17*px,1.03)
    zone+=['','[[sound_sets]]','loops=[{sound="sound/ambience/weir/underflow.opus"},{},{},{}]',
           'music="music/weir/weight-of-the-gates.opus"','[[sound_areas]]','min=[0,0]','max=[128,128]','set=0']
    if lower:
        import landings
        landings.dress(zone,lambda x,z:ground(x,z,True))
        close_band(walk, 10)
        from weir import lower_yards
        from weir import windward
        windward.dress(zone,walk,lambda x,z:ground(x,z,True))
        lower_yards.dress(zone,walk,lambda x,z:ground(x,z,True),road,course)
        from weir import sillstone
        sillstone.dress(zone)
        haul.dress(zone)
        drawdown.edge(zone)
        zone.append(wall(128, 10))
    (PACKAGE/f'zones/{name}.zone.toml').write_text(with_waygates(name, '\n'.join(zone)))
    dest=ROOT/'src/zones';Image.fromarray(walk.astype('uint8')*255).save(dest/(name+'-walk.png'))
    (dest/(name+'.walk.toml')).write_text(f'origin=[0,0]\ncell=1.0\nz_high_closed=false\nimage="zones/{name}-walk.png"\n')
def audio():
    for n,notes,dur,grain,dec in [('gauge-captured',[(0,245,1),(.2,368,.8),(.39,490,.9)],1.63,.12,4),('lift-pawl',[(0,108,1),(.12,164,.61),(.28,86,.87)],.88,.92,12),('first-surge',[(0,76,1),(.42,115,.8)],1.82,.62,4.4),('water-cleared',[(0,329,.78),(.17,440,.8),(.52,659,1)],2.18,.13,4.1)]:cue('weir',n,notes,dur,grain,dec)
    n=RATE*24;t=np.arange(n)/RATE;bus=np.zeros((n,2))
    for c in range(2):
        bus[:,c]=band_noise(n,55,540,356+c)*(.24+.09*np.sin(TAU*t/8+c)) + band_noise(n,800,5200,573+c)*(.08+.055*np.cos(TAU*t/6-.7*c))
    write('sound/ambience/weir','underflow',bus,.49)
    beat=.75;bus=np.zeros((72*RATE,2))
    for bar in range(24):
        root=(43,46,41,38,43,48)[bar%6]
        for at,pitch,voice,gain in [(0,root,'viol',.18),(0,root-12,'drum',.22),(2,root+7,'drum',.13),(.5,root+12,'reed',.09),(1.75,root+(15 if bar%3 else 17),'lute',.15),(3,root+19,'lute',.12)]:
            put(bus,note(pitch,2.75 if voice=='viol' else .68,beat,voice),(bar*4+at)*beat,{'viol':-.38,'drum':0,'reed':.40,'lute':.24}[voice],gain)
    write('music/weir','weight-of-the-gates',bus,.64)
if __name__=='__main__':
    build_zone('spillway',True)
    audio()
