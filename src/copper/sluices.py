"""Terraced settling works above the ore quay, cut into iron-rich ground."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'package'
sys.path.insert(0,str(ROOT/'src/chalkbank'))
from basin import distance
sys.path.insert(0,str(ROOT/'src/reach'))
from transitions import overlay_cells,png16,rotatable
import json
QUAY=(33,45);GATE=(208,181)
LOW=[QUAY,(58,60),(85,69),(111,88),(135,107),(153,130),(180,149),GATE]
HAUL=[QUAY,(30,78),(45,108),(67,139),(100,160),(138,176),(170,194),GATE]
ROUTES=(LOW,HAUL)
PANS=((84,91,14,8),(117,117,16,9),(153,152,13,7))
KINDS=('oxidised-earth','cart-gravel','copper-sludge','slag-rock','tufted-verge')
TINT=np.array([(144,117,91),(155,148,130),(82,134,125),(105,104,98),(105,130,80)])
def pan_edge(x,z):
    return np.minimum.reduce([np.maximum(abs(x-a)-w,abs(z-b)-h) for a,b,w,h in PANS])
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zones.boundaries import outer_bank
from zones import hunting

# The register identifies three remaining vents. Each has a thin water table
# and a salt rim wide enough to survive sampling on the two-metre height grid.
SEEPS = ((562, 918, 9.5, 6.8, 17.32),
         (554, 969, 7.4, 5.2, 23.16),
         (680, 969, 8.8, 5.8, 25.28))


def seep_radius(x, z, cx, cz, w, h):
    v = (z-cz)/h
    u = (x-cx)/w - .10*np.sin(2.5*v)
    return np.hypot(u, v)


def ground(x,z):
    height = hunting.height("copper", x, z, town_ground)
    for cx,cz,w,h,water in SEEPS:
        radius = seep_radius(x,z,cx,cz,w,h)
        rim = np.clip((radius-.55)/.65,0,1)
        bench = water - .22 + .46*rim
        fade = np.clip((radius-1.22)/1.37,0,1)
        fade *= fade*(3-2*fade)
        height = bench + fade*(height-bench)
    return height


def weights(x,z):
    cover = hunting.weights("copper", x, z, town_cover)
    for cx,cz,w,h,_ in SEEPS:
        radius = seep_radius(x,z,cx,cz,w,h)
        stain = np.clip((1.65-radius)/.34,0,1)
        wet = np.clip((1.09-radius)/.29,0,1)
        # Grey gravel at the drying edge and oxidised green beneath the film.
        crust = np.zeros_like(cover)
        crust[...,1] = 1-wet
        crust[...,2] = wet
        cover = cover*(1-stain[...,None]) + crust*stain[...,None]
    return cover


def town_ground(x,z):
    dist=distance(x,z,HAUL);edge=pan_edge(x,z)
    base=3+.059*z+.018*x
    rim=np.maximum(0,17-np.minimum.reduce(np.broadcast_arrays(x,z,256-x,256-z)))*.73
    bench=8.1*np.exp(-(dist/22)**2)*np.clip((z-45)/65,0,1)
    outcrop=7.2*np.exp(-((x-175)/20)**2-((z-131)/17)**2)
    surface=base+bench+outcrop+rim+.41*np.cos(x/14)*np.sin(z/16)
    for a,b,w,h in PANS:
        edge=np.maximum(abs(x-a)-w,abs(z-b)-h)
        bed=3+.059*b+.018*a-2.8
        blend=np.clip((edge+1)/3,0,1)
        surface=np.where(edge<2,bed*(1-blend)+surface*blend,surface)
    base = surface
    return outer_bank(x, z, base, 256, 18, 43, (15, 51))

def town_cover(x,z):
    road=np.minimum(distance(x,z,LOW),distance(x,z,HAUL));edge=pan_edge(x,z)
    def area(a,b,w,h):return (1-((x-a)/w)**2-((z-b)/h)**2)*10
    low=distance(x,z,LOW);haul=distance(x,z,HAUL)
    drain=distance(x,z,[(54,47),(90,62),(115,80),(153,105),(171,132),(211,161)])
    # Preserve an earth shoulder between contrasting overlays.
    wet=np.maximum.reduce((6.4-edge,2.5-drain,2.8-abs(low-10.1)))
    slag=np.maximum(area(179,128,20,15),2.3-abs(haul-10.8)+.9*np.sin(z*.16))
    growth=np.maximum.reduce((area(48,171,31,28),area(193,211,31,19),area(74,107,28,18),
                              area(129,133,27,19),area(164,167,22,23),area(107,61,24,12)))
    fields=(3.1-road,np.minimum(wet,road-7.6),np.minimum.reduce((slag,road-7.6,-wet-4)),
            np.minimum.reduce((growth,road-7.6,-wet-4,-slag-4)))
    w=[np.clip(.5+v/3.4,0,1) for v in fields]
    return np.stack([1-np.maximum.reduce(w),*w],axis=-1)
def build():
    root=P/'terrain';base=root/'copper-ground';edges=root/'copper-edges';data=root/'data/copper'
    for d in (base,edges,data):d.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(621);y,x=np.mgrid[:256,:256];refs=[];mats=[]
    for i,(key,tint) in enumerate(zip(KINDS,TINT)):
        grain=.98+.082*np.sin((x+y)*np.pi/64)+.045*np.cos(y*np.pi/32)+rng.normal(0,.037,x.shape)
        im=Image.fromarray((tint*grain[...,None]).clip(0,255).astype('uint8'));d=ImageDraw.Draw(im)
        for j in range((520,1420,740,890,1360)[i]):
            a,b=rng.integers(0,256,2);v=rng.uniform(.67,1.25);c=tuple(np.uint8(tint*v))
            if i==1 or i==3:
                r=int(rng.integers(2,9));d.polygon([(a-r,b),(a-r//2,b-r//2),(a+2,b-r),(a+r,b-1),(a+r//2,b+2)],fill=c)
                d.line((a-r,b-1,a,b-r+1),fill=tuple(np.uint8(np.clip(tint*(v+.20),0,255))))
            elif i==4:d.line((a,b,a+3,b-8),fill=c,width=2)
            elif i==2:d.arc((a-8,b-1,a+7,b+2),0,169,fill=c)
            else:d.polygon([(a,b),(a+2,b-2),(a+5,b-1),(a+4,b+2)],fill=c)
        m=rotatable(np.asarray(im));mats.append(m);Image.fromarray(m).save(base/(key+'.png'));refs.append('terrain/copper-ground/'+key+'.ktx2')
    z,x=np.mgrid[:513,:513]*2
    Image.fromarray(np.rint(ground(x,z)/48*65535).astype('uint16')).save(data/'height.png')
    png16(data/'cells.png',overlay_cells(P,edges,KINDS,mats,weights(x,z).argmax(axis=-1),refs))
    used_edges = {(P / ref).with_suffix('.png') for ref in refs}
    for tile in edges.glob('*.png'):
        if tile not in used_edges:
            tile.unlink()
    from zones import overlays
    from cartmarks import surface

    def dry(x,z):
        edge = np.minimum.reduce([seep_radius(x,z,*site[:4]) for site in SEEPS])
        return np.clip((edge-.91)/.36,0,1)
    field = overlays.shade_field("copper",ground,234,23,(32,35,42),dry,
                                  tints=([180,122,78],[90,57,44],[103,110,59]))
    overlays.bake(data/"cartmarks.png",weights,surface,field=field)
    Image.fromarray(overlays.distance_paint(mats,weights,surface,field=field)).save(data/'far.png')
    y,x=np.mgrid[:256,:256]
    ripple=np.sin(y*np.pi/16+1.4*np.sin(x*np.pi/64))+.47*np.cos(y*np.pi/8-x*np.pi/64)
    rgb=np.array([80,148,150])*(.96+.035*ripple[...,None])+np.maximum(ripple-1.16,0)[...,None]*np.array([44,48,47])
    Image.fromarray(np.uint8(rgb.clip(0,255))).save(P/'environment/water/pan-water.png')
    # Slow vents make broken oval rings; periodic coordinates keep the tile seamless.
    # Pale mineral sediment softens the blue cast of the much deeper settling pans.
    phase = 2*np.pi/256
    swell = .45*np.sin(phase*(3*x+4*y)+.75*np.cos(phase*2*x)) + .26*np.sin(phase*(2*x-3*y))
    ring = np.cos(phase*6*x) + .78*np.cos(phase*5*y + .30*np.sin(phase*2*x))
    line = np.exp(-((ring-.91)/.10)**2)
    brine = np.zeros((256,256,3)) + [119,142,135]
    brine += swell[...,None]*[7,8,8] + line[...,None]*[19,18,14]
    Image.fromarray(np.uint8(brine.clip(0,255))).save(P/'environment/water/seep-film.png')
    from liners import pond
    water = list(pond())
    for cx,cz,w,h,level in SEEPS:
        vertices = []
        # Rows follow the winding shoreline. The last strip tucks into the
        # rising bank so neither the water mesh nor the bank shows a square end.
        for v in np.linspace(1.03,-1.03,13):
            width = np.sqrt(1.09**2-v*v)
            for u in np.linspace(-width,width,17):
                xx, zz = cx+w*(u+.10*np.sin(2.5*v)), cz+h*v
                vertices.append(f'{{position=[{xx:.4f},{level:.4f},{zz:.4f}],colour=4294967295,uv=[{xx/7:.4f},{zz/7:.4f}]}}')
        water.append(f'[[water]]\nkind="pond"\nrows=13\ncolumns=17\ntexture="environment/water/seep-film.ktx2"\ncentre=[{cx},{level},{cz}]\nradius={max(w,h)*1.3}\nceiling={level+.01:.4f}\nripple_limit=0.0002\nvertices=['+','.join(vertices)+']')
    (root/'copper.terrain.toml').write_text('samples_per_side=513\ncell_size=2.0\norigin=[0,0]\nlayer_blend="over"\ntile_image="terrain/data/copper/cells.png"\ntile_textures='+json.dumps(refs)+'\n[height]\nimage="terrain/data/copper/height.png"\nrange=[0,48]\n[colour_map]\nimage="terrain/data/copper/far.png"\npatches_per_record=16\n[light_map]\nimage="terrain/data/copper/cartmarks.png"\ntexels_per_cell=8\nused_texels=6\ndarkness=1.0\n'+'\n'.join(water)+'\n')
if __name__=='__main__':build()
