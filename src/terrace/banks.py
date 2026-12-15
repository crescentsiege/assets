"""Pale ash benches and two blue settling pools below the old outlet."""
from pathlib import Path
import json,sys
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'package'
sys.path.insert(0,str(ROOT/'src/reach'));from transitions import overlay_cells,png16,rotatable
sys.path.insert(0,str(ROOT/'src/chalkbank'));from basin import distance
CAMP=(23,34);OUTLET=(158,145)
WEST=[CAMP,(48,44),(63,58),(59,87),(90,113),(120,120),(143,133),OUTLET]
EAST=[CAMP,(40,62),(45,89),(63,111),(86,135),(113,152),(138,159),OUTLET]
POOLS=((79,78,16,12),(114,101,18,13))
KINDS=('ash-sward','survey-track','glassy-silt','slate-scree')
TINT=np.array([(117,138,111),(162,145,118),(85,130,130),(116,117,127)])
def shore(x,z):
    return np.minimum.reduce([(np.hypot((x-a)/w,(z-b)/h)-1)*h for a,b,w,h in POOLS])
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zones.boundaries import outer_bank
from zones import hunting

def ground(x,z):
    y = hunting.height("terrace", x, z, town_ground)
    # At distance the first twelve-metre patch ends part way up
    # the bluff. Set the foot back behind that sample so the coarse
    # slope cannot hide the bases of the fluted columns. Preserve
    # the cliff anchors at 10 m and the walk boundary at 15 m.
    side = hunting.FIELDS["terrace"]["side"]
    d = np.minimum(np.minimum(x,z), np.minimum(side-x,side-z))
    if not np.any((d > 10) & (d < 15)):
        return y
    edge = hunting.height("terrace", np.clip(x,15,side-15), np.clip(z,15,side-15), town_ground)
    f = np.clip((d-10)/2.5,0,1)
    shelf = y + (np.minimum(y,edge+.18)-y)*f*f*(3-2*f)
    return np.where((d > 10) & (d < 15), shelf, y)


def weights(x,z):
    return hunting.weights("terrace", x, z, town_cover)


def town_ground(x,z):
    rim=np.maximum(0,13-np.minimum.reduce(np.broadcast_arrays(x,z,192-x,192-z)))*.88
    dry=distance(x,z,EAST)
    land=5+.035*z+.015*x+3.8*np.exp(-(dry/17)**2)+.81*np.cos(x/19)*np.sin(z/23)+rim
    land+=4.2*np.exp(-((x-156)/19)**2-((z-146)/18)**2)
    for a,b,w,h in POOLS:
        edge=(np.hypot((x-a)/w,(z-b)/h)-1)*h
        level=5+.035*b+.015*a
        blend=np.clip((edge+1.6)/4.2,0,1)
        land=np.where(edge<2.6,level-2.5+(land-level+2.5)*blend,land)
    base = land
    return outer_bank(x, z, base, 192, 15, 44, (12, 48))

def town_cover(x,z):
    track=np.minimum(distance(x,z,WEST),distance(x,z,EAST));edge=shore(x,z)
    scree=np.maximum(11*(1-((x-154)/22)**2-((z-117)/13)**2),8*(1-((x-44)/13)**2-((z-114)/19)**2))
    fields=(2.4-track,np.minimum(3-edge,track-6.8),np.minimum.reduce((scree,track-6.8,edge-8)))
    w=[np.clip(.5+a/3.1,0,1) for a in fields]
    return np.stack([1-np.maximum.reduce(w),*w],axis=-1)
def build():
    root=P/'terrain';base=root/'terrace-ground';edges=root/'terrace-edges';data=root/'data/terrace'
    for d in (base,edges,data):d.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(853);y,x=np.mgrid[:256,:256];refs=[];mats=[]
    for i,(key,tint) in enumerate(zip(KINDS,TINT)):
        v=.99+.060*np.cos(x*np.pi/64+y*np.pi/32)+.028*np.cos(y*np.pi/16)+rng.normal(0,.032,x.shape)
        im=Image.fromarray((tint*v[...,None]).clip(0,255).astype('uint8'));d=ImageDraw.Draw(im)
        for j in range((1300,750,640,975)[i]):
            a,b=rng.integers(0,256,2);q=rng.uniform(.66,1.22);c=tuple(np.uint8(tint*q))
            if i==0:d.line((a,b,a+3,b-7),fill=c,width=2)
            elif i==2:d.arc((a-6,b-2,a+7,b+2),5,160,fill=c)
            else:
                d.polygon([(a-5,b),(a-2,b-3),(a+4,b-3),(a+6,b),(a+2,b+2)],fill=c)
                d.line((a-3,b-2,a+1,b-4),fill=tuple(np.uint8(tint*min(1.4,q+.16))))
        m=rotatable(np.asarray(im));mats.append(m);Image.fromarray(m).save(base/(key+'.png'));refs.append('terrain/terrace-ground/'+key+'.ktx2')
    z,x=np.mgrid[:769,:769]*1.5
    Image.fromarray(np.rint(ground(x,z)/48*65535).astype('uint16')).save(data/'height.png')
    png16(data/'cells.png',overlay_cells(P,edges,KINDS,mats,weights(x,z).argmax(axis=-1),refs))
    from wheelways import colour,bake
    from zones.overlays import distance_paint
    bake(data/"wear.png")
    far = distance_paint(mats,weights,colour,span=288,extent=2042)
    Image.fromarray(far).save(data/"far.png")
    from ripples import pools
    water = list(pools())
    (root/'terrace.terrain.toml').write_text('samples_per_side=769\ncell_size=1.5\norigin=[0,0]\nlayer_blend="over"\ntile_image="terrain/data/terrace/cells.png"\ntile_textures='+json.dumps(refs)+'\n[height]\nimage="terrain/data/terrace/height.png"\nrange=[0,48]\n[colour_map]\nimage="terrain/data/terrace/far.png"\npatches_per_record=24\n[light_map]\nimage="terrain/data/terrace/wear.png"\ntexels_per_cell=5\nused_texels=3\ndarkness=1.0\n'+'\n'.join(water)+'\n')
if __name__=='__main__':build()
