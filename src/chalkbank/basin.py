"""The two climbs from the chalk wharf to the high-water bench, in world metres."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'package'
sys.path.insert(0,str(ROOT/'src/reach'))
from transitions import overlay_cells, png16, rotatable

WHARF=(52,43)
FORK=(87,76)
BENCH=(172,183)
ROUTES=([WHARF,(69,54),FORK,(85,100),(103,117),(113,145),(140,157),BENCH],
        [FORK,(114,79),(140,91),(161,116),(184,134),(189,154),BENCH],
        [BENCH,(184,200),(204,212)])
KINDS=('down-grass','cart-chalk','white-cut','flint-shore','kiln-cinder','thyme')
COLOURS=np.array([(110,121,73),(169,148,109),(195,189,164),(123,129,124),(113,102,89),(135,138,95)])
def distance(x,z,route):
    field=np.full(np.broadcast(x,z).shape,np.inf)
    for (a,b),(c,d) in zip(route,route[1:]):
        t=np.clip(((x-a)*(c-a)+(z-b)*(d-b))/((c-a)**2+(d-b)**2),0,1)
        field=np.minimum(field,np.hypot(x-a-t*(c-a),z-b-t*(d-b)))
    return field
def coast(x):
    return 29+3*np.sin(x/18)+2*np.cos(x/31)
def quarry(x,z):
    # Successive benches wrap the worked nose of the cut. Steep risers
    # alternate with four-metre ledges wide enough to catch the afternoon light.
    dx=(x-129)/22;dz=(z-127)/32
    radius=np.maximum(abs(dx),abs(dz))+.26*np.minimum(abs(dx),abs(dz))
    radius+=.035*np.sin(z*.38)+.025*np.cos(x*.46)
    escarpment=sum(lift*np.clip((edge-radius)/.074,0,1) for edge,lift in ((1.05,8),(.84,9),(.62,7.8)))
    spoil=np.zeros(np.broadcast(x,z).shape)
    for cx,cz,w,h in ((115,106,6,4.4),(123,90,8,5),(140,101,6,4),(150,137,7,4.8),(134,160,8,5.2)):
        spoil+=h*np.maximum(0,1-np.hypot((x-cx)/w,(z-cz)/(w*.80)))
    clear=np.minimum.reduce([distance(x,z,r) for r in ROUTES])
    for cx,cz in ((114,134),(121,143),(155,104),(150,109)):
        clear=np.minimum(clear,np.hypot(x-cx,z-cz)+2)
    return (.30*escarpment+spoil)*np.clip((clear-5.5)/4.5,0,1)
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zones.boundaries import outer_bank
from zones import hunting

def ground(x,z):
    return hunting.height("chalkbank", x, z, town_ground)


def cover(x,z):
    return hunting.weights("chalkbank", x, z, town_cover)


def town_ground(x,z):
    bank=z-coast(x)
    rise=.105*np.maximum(z-40,0)+.018*(x-48)
    step=6/(1+np.exp(-np.clip((z-116-9*np.sin(x/20))/4,-40,40)))
    rim=np.maximum(0,18-np.minimum(np.minimum(x,256-x),256-z))*.72
    cut=10*np.exp(-((x-128)/20)**2-((z-129)/37)**2)
    far_bank=np.maximum(0,12+2*np.sin(x/16)-z)*(.9+.17*np.cos(x/23))
    base = quarry(x,z)+far_bank+1.3+np.clip((bank+4)/9,0,1)*3.5+np.maximum(0,rise)+step+rim+cut+.55*np.sin(x/13)*np.sin(z/18)
    return outer_bank(x, z, base, 256, 24, 60, (40, 32))

def town_cover(x,z):
    road=np.minimum.reduce([distance(x,z,r) for r in ROUTES])
    def smooth(v):
        t=np.clip(.5+v/3.6,0,1)
        return t*t*(3-2*t)
    alternate=[3.2-road,
        np.minimum(np.maximum((1-((x-129)/29)**2-((z-126)/43)**2)*14,quarry(x,z)*3),road-6),
        np.minimum(coast(x)+4-z,z-7),
        np.minimum((1-((x-166)/20)**2-((z-97)/14)**2)*10,road-9),
        np.minimum((1-((x-77)/21)**2-((z-157)/23)**2)*11,road-9)]
    weights=[smooth(v) for v in alternate]
    return np.stack([1-np.maximum.reduce(weights),*weights],axis=-1)
def tiles():
    rng=np.random.default_rng(38861)
    yy,xx=np.mgrid[:256,:256];u,v=xx*np.pi/128,yy*np.pi/128
    for k,base in enumerate(COLOURS):
        shade=1+.073*np.cos(2*u+v)+.059*np.sin(3*v-u)+rng.normal(0,.034,u.shape)
        shade+=.041*np.cos(13*v+8*u+2*np.cos(5*u))
        if k==2:
            # A darker iron seam through a thin layer of crushed chalk.
            shade-=.18*np.exp(-((np.sin(3*v+.24*np.cos(6*u)))/.18)**2)
        im=Image.fromarray(np.uint8(np.clip(base*shade[...,None],0,255)));pen=ImageDraw.Draw(im)
        for i in range((1700,1100,650,1450,1100,2000)[k]):
            x,y=map(int,rng.integers(0,256,2));s=int(rng.integers(2,9))
            tint=base*rng.uniform(.63,1.27)
            def colour(f):return tuple(np.clip(tint*f,0,255).astype(int))
            if k in (0,5):
                pen.line((x,y,x+s//2-2,y-s),fill=colour(.87),width=2)
                pen.point((x+s//2-2,y-s),fill=(170,145,156) if k==5 and i%8==0 else colour(1.15))
            else:
                w=s*(2 if k==2 else 1);h=max(2,s//2)
                pen.polygon([(x,y),(x+w//2,y-h),(x+w,y-h//2),(x+w-1,y+1)],fill=colour(.88))
                pen.line((x,y-1,x+w//2,y-h,x+w,y-h//2),fill=colour(1.12))
        yield rotatable(np.asarray(im))
def terrain():
    root=P/'terrain';base=root/'chalkbank-ground';edges=root/'chalkbank-edges';data=root/'data/chalkbank'
    for d in (base,edges,data):d.mkdir(exist_ok=True,parents=True)
    mats=list(tiles());refs=[]
    for name,mat in zip(KINDS,mats):
        Image.fromarray(mat).save(base/(name+'.png'));refs.append('terrain/chalkbank-ground/'+name+'.ktx2')
    z,x=np.mgrid[:513,:513]*2
    h=ground(x,z)
    # Recess the terrain behind the chalk face. Even the coarser distant
    # triangles meet the toe below the scree. Neither the crest nor any
    # sample between the four arrival walls moves.
    depth=np.minimum.reduce((x,z,1024-x,1024-z))
    foot=h[np.clip(z,12,500),np.clip(x,12,500)]
    rise=np.clip((22-depth)/12,0,1)**2
    h=np.where((depth<24)&(depth>10),np.minimum(h,foot+rise*(60-foot)),h)
    Image.fromarray(np.uint16(np.round(h/64*65535))).save(data/'height.png')
    cells=overlay_cells(P,edges,KINDS,mats,cover(x,z).argmax(axis=-1),refs)
    assert len(refs)<=42,len(refs)
    png16(data/'cells.png',cells)
    from cartways import distance_paint, bake
    bake(data)
    Image.fromarray(distance_paint(mats)).save(data/'far.png')
    from inlet import pond, ROWS, WIDTH
    water=list(pond(P/'environment/water'))
    (root/'chalkbank.terrain.toml').write_text(f'samples_per_side=513\ncell_size=2.0\norigin=[0,0]\nlayer_blend="over"\ntile_image="terrain/data/chalkbank/cells.png"\ntile_textures={json.dumps(refs)}\n[height]\nimage="terrain/data/chalkbank/height.png"\nrange=[0,64]\n[colour_map]\nimage="terrain/data/chalkbank/far.png"\npatches_per_record=16\n[light_map]\nimage="terrain/data/chalkbank/cartways.png"\ntexels_per_cell=8\nused_texels=6\ndarkness=1.0\n[[water]]\nkind="pond"\nrows={ROWS}\ncolumns={WIDTH}\ntexture="environment/water/chalkbank.ktx2"\ncentre=[108,2.9,28]\nradius=98\nceiling=2.91\nripple_limit=0.0005\nvertices=[\n'+',\n'.join(water)+'\n]\n')
if __name__=='__main__':terrain()
