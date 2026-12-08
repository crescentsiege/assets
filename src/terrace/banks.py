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
def ground(x,z):
    rim=np.maximum(0,13-np.minimum.reduce(np.broadcast_arrays(x,z,192-x,192-z)))*.88
    dry=distance(x,z,EAST)
    land=5+.035*z+.015*x+3.8*np.exp(-(dry/17)**2)+.81*np.cos(x/19)*np.sin(z/23)+rim
    land+=4.2*np.exp(-((x-156)/19)**2-((z-146)/18)**2)
    for a,b,w,h in POOLS:
        edge=(np.hypot((x-a)/w,(z-b)/h)-1)*h
        level=5+.035*b+.015*a
        blend=np.clip((edge+1.6)/4.2,0,1)
        land=np.where(edge<2.6,level-2.5+(land-level+2.5)*blend,land)
    return land
def weights(x,z):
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
    z,x=np.mgrid[:129,:129]*1.5
    Image.fromarray(np.rint(ground(x,z)/48*65535).astype('uint16')).save(data/'height.png')
    png16(data/'cells.png',overlay_cells(P,edges,KINDS,mats,weights(x,z).argmax(axis=-1),refs))
    axis=(np.arange(506)-.5)*48/126;x,z=np.meshgrid(axis,axis)
    # The distant pass gets the same illumination as the detailed tiles.
    # Match their filtered paint, including its small variation under compression.
    blends=weights(x,z)
    far=np.zeros((*x.shape,3))
    for i,material in enumerate(mats):
        mip=np.asarray(Image.fromarray(material).resize((4,4),Image.Resampling.BOX),float)
        mip=sum(np.rot90(tile,k) for tile in (mip,mip[:,::-1]) for k in range(4))/8
        colour=mip[np.floor(z*4/1.5).astype(int)%4,np.floor(x*4/1.5).astype(int)%4]
        if i==0:
            strokes=material[np.floor(z*71+x*13).astype(int)%256,np.floor(x*67-z*19).astype(int)%256]
            colour=colour+[1,2,1]+.17*(strokes-material.mean(axis=(0,1)))
        far+=blends[...,i,None]*colour
    idx=np.arange(512)//128*126+np.arange(512)%128
    Image.fromarray(np.uint8(np.clip(far+.5,0,255))[np.ix_(idx,idx)]).save(data/'far.png')
    water=[]
    for a,b,w,h in POOLS:
        level=4.7+.035*b+.015*a;verts=[]
        for side in np.linspace(1,-1,7):
            for t in np.linspace(-.999,.999,27):
                xx=a+t*w;zz=b+side*h*np.sqrt(1-t*t)
                verts.append(f'{{position=[{xx:.3f},{level:.3f},{zz:.3f}],colour=4294967295,uv=[{xx/5:.3f},{zz/5:.3f}]}}')
        water.append(f'[[water]]\nkind="pond"\nrows=7\ncolumns=27\ntexture="environment/water/pan-water.ktx2"\ncentre=[{a},{level:.3f},{b}]\nradius={w+2}\nceiling={level+.01:.3f}\nripple_limit=0.0005\nvertices=['+','.join(verts)+']')
    (root/'terrace.terrain.toml').write_text('samples_per_side=129\ncell_size=1.5\norigin=[0,0]\nlayer_blend="over"\ntile_image="terrain/data/terrace/cells.png"\ntile_textures='+json.dumps(refs)+'\n[height]\nimage="terrain/data/terrace/height.png"\nrange=[0,48]\n[colour_map]\nimage="terrain/data/terrace/far.png"\npatches_per_record=4\n'+'\n'.join(water)+'\n')
if __name__=='__main__':build()
