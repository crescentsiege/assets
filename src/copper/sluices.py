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
def ground(x,z):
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
    return surface
def weights(x,z):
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
    z,x=np.mgrid[:129,:129]*2
    Image.fromarray(np.rint(ground(x,z)/48*65535).astype('uint16')).save(data/'height.png')
    png16(data/'cells.png',overlay_cells(P,edges,KINDS,mats,weights(x,z).argmax(axis=-1),refs))
    axis=(np.arange(506)-.5)*64/126;x,z=np.meshgrid(axis,axis)
    far=weights(x,z)@np.array([m.mean(axis=(0,1)) for m in mats]);far*= (1+.075*np.cos(x/24)*np.sin(z/21))[...,None]
    idx=np.arange(512)//128*126+np.arange(512)%128
    Image.fromarray(far.clip(0,255).astype('uint8')[np.ix_(idx,idx)]).save(data/'far.png')
    y,x=np.mgrid[:256,:256]
    ripple=np.sin(y*np.pi/16+1.4*np.sin(x*np.pi/64))+.47*np.cos(y*np.pi/8-x*np.pi/64)
    rgb=np.array([80,148,150])*(.96+.035*ripple[...,None])+np.maximum(ripple-1.16,0)[...,None]*np.array([44,48,47])
    Image.fromarray(np.uint8(rgb.clip(0,255))).save(P/'environment/water/pan-water.png')
    water=[]
    for a,b,w,h in PANS:
        level=3+.059*b+.018*a-.20
        vertices=[f'{{position=[{xx},{level:.4f},{zz}],colour=4294967295,uv=[{xx/5},{zz/5}]}}' for zz in np.linspace(b+h,b-h,7) for xx in np.linspace(a-w,a+w,17)]
        water.append(f'[[water]]\nkind="pond"\nrows=7\ncolumns=17\ntexture="environment/water/pan-water.ktx2"\ncentre=[{a},{level:.4f},{b}]\nradius={w+h}\nceiling={level+.01:.4f}\nripple_limit=0.0004\nvertices=['+','.join(vertices)+']')
    (root/'copper.terrain.toml').write_text('samples_per_side=129\ncell_size=2.0\norigin=[0,0]\nlayer_blend="over"\ntile_image="terrain/data/copper/cells.png"\ntile_textures='+json.dumps(refs)+'\n[height]\nimage="terrain/data/copper/height.png"\nrange=[0,48]\n[colour_map]\nimage="terrain/data/copper/far.png"\npatches_per_record=4\n'+'\n'.join(water)+'\n')
if __name__=='__main__':build()
