"""Three lamp pools between the reedwright's bind and the leaning lamp house."""
import sys,json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'package'
sys.path.insert(0,str(ROOT/'src/reach'))
from transitions import overlay_cells, png16, rotatable
sys.path.insert(0,str(ROOT/'src/chalkbank'))
from basin import distance
BIND=(34,46);HOUSE=(205,183)
LAMP=[BIND,(57,60),(83,80),(109,100),(135,120),(161,140),(187,160),HOUSE]
DRY=[BIND,(28,79),(41,111),(45,151),(79,175),(110,183),(143,203),(174,204),HOUSE]
ROUTES=(LAMP,DRY)
POOLS=((76,75,27,21),(128,115,29,23),(177,151,25,22))
KINDS=('fen-sward','peat-track','pool-silt','red-sphagnum','reed-litter','silver-sedge')
PALETTE=np.array([(90,111,78),(125,104,78),(79,93,87),(150,99,76),(147,134,88),(116,142,107)])
def pool_edge(x,z):
    return np.minimum.reduce([(np.hypot((x-a)/w,(z-b)/h)-1)*h for a,b,w,h in POOLS])
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zones.boundaries import outer_bank
from zones import hunting
import narrows

def ground(x,z):
    natural = hunting.height("fen", x, z, town_ground)
    return narrows.channel(x,z,natural)


def weights(x,z):
    return narrows.cover(x,z,hunting.weights("fen", x, z, town_cover))


def town_ground(x,z):
    dry=distance(x,z,DRY);lamp=distance(x,z,LAMP);edge=pool_edge(x,z)
    rim=np.clip((17-np.minimum.reduce(np.broadcast_arrays(x,256-x,z,256-z)))/16,0,1)
    island=2.9*np.exp(-((x-53)/23)**2-((z-143)/23)**2)+3.8*np.exp(-((x-198)/24)**2-((z-180)/28)**2)
    land=4.3+.56*np.sin(x/19)*np.cos(z/21)+island+13*rim**2
    bed=1.25+np.clip((edge+5)/7,0,1)*(land-1.25)
    deck=distance(x,z,(LAMP[1],LAMP[-2]))
    for a,b,w,h in ((165,138,8,7),(182,152,8,6),(196,151,7,6)):
        hummock=3.79-.56*(((x-a)/w)**2+((z-b)/h)**2)
        bed=np.maximum(bed,hummock)
    cause=np.clip((4.7-deck)/2.1,0,1)
    base = (bed+np.clip((4.6-lamp)/2,0,1)*np.maximum(0,3.64-bed)) - cause*np.maximum(0,bed-3.64)
    return outer_bank(x, z, base, 256, 18, 29, (16, 57))

def town_cover(x,z):
    track=np.minimum(distance(x,z,LAMP),distance(x,z,DRY))
    edge=pool_edge(x,z)
    def patch(a,b,w,h):return 10*(1-((x-a)/w)**2-((z-b)/h)**2)
    areas=[3-track,np.minimum(-edge+2,track-7)]
    for field in (patch(55,145,18,25),patch(187,82,19,13),patch(122,201,17,16)):
        areas.append(np.minimum.reduce((field,track-8,edge-7)))
    weights=[np.clip(.5+v/3.2,0,1) for v in areas]
    return np.stack([1-np.maximum.reduce(weights),*weights],axis=-1)
def tiles():
    rng=np.random.default_rng(2927);y,x=np.mgrid[:256,:256]
    for i,tint in enumerate(PALETTE):
        variation=.98+.044*np.sin((x+2*y)*np.pi/128)+.028*np.cos(3*x*np.pi/128)+rng.normal(0,.027,x.shape)
        im=Image.fromarray((tint*variation[...,None]).clip(0,255).astype('uint8'));d=ImageDraw.Draw(im)
        for _ in range((1700,550,800,3400,1450,1600)[i]):
            a,b=rng.integers(0,256,2);col=tuple((tint*rng.uniform(.71,1.27)).clip(0,255).astype(int))
            if i==3:d.ellipse((a,b,a+3,b+2),fill=col)
            else:d.line((a,b,a+rng.integers(-4,8),b-rng.integers(2,13 if i in (0,4,5) else 4)),fill=col,width=2)
        yield rotatable(np.asarray(im))
def build():
    root=P/'terrain';base=root/'fen-ground';edges=root/'fen-edges';data=root/'data/fen'
    for d in (base,edges,data):d.mkdir(parents=True,exist_ok=True)
    refs=[];mats=list(tiles())
    for key,mat in zip(KINDS,mats):
        Image.fromarray(mat).save(base/(key+'.png'));refs.append('terrain/fen-ground/'+key+'.ktx2')
    z,x=np.mgrid[:513,:513]*2
    Image.fromarray(np.rint(ground(x,z)/32*65535).astype('uint16')).save(data/'height.png')
    png16(data/'cells.png',overlay_cells(P,edges,KINDS,mats,weights(x,z).argmax(axis=-1),refs))
    from zones import overlays
    from footpath import surface

    def dry(x,z):
        return np.clip((narrows.radius(x,z)-.86)/.33,0,1)
    field = overlays.shade_field("fen",ground,233,21,(25,35,39),dry,
                                  tints=([139,116,80],[54,49,36],[81,115,62]))
    overlays.bake(data/"tow.png",weights,surface,field=field)
    Image.fromarray(overlays.distance_paint(mats,weights,surface,field=field)).save(data/"far.png")
    from reflections import water as lamp_pools
    water = list(lamp_pools())
    y,x=np.mgrid[:256,:256]
    phase=2*np.pi/256
    soft=np.sin(phase*(3*x+2*y)+.56*np.sin(phase*y))+.43*np.cos(phase*(x-4*y))
    glint=np.exp(-((np.cos(phase*4*x+.6*np.sin(phase*3*y))-.83)/.14)**2)
    stain=np.zeros((256,256,3))+[70,91,85]+soft[...,None]*[7,8,8]+glint[...,None]*[13,15,12]
    Image.fromarray(np.uint8(stain.clip(0,255))).save(P/'environment/water/inkfen.png')
    water.append(narrows.water())
    (root/'fen.terrain.toml').write_text('samples_per_side=513\ncell_size=2.0\norigin=[0,0]\nlayer_blend="over"\ntile_image="terrain/data/fen/cells.png"\ntile_textures='+json.dumps(refs)+'\n[height]\nimage="terrain/data/fen/height.png"\nrange=[0,32]\n[colour_map]\nimage="terrain/data/fen/far.png"\npatches_per_record=16\n[light_map]\nimage="terrain/data/fen/tow.png"\ntexels_per_cell=8\nused_texels=6\ndarkness=1.0\n'+'\n'.join(water)+'\n')
if __name__=='__main__':build()
