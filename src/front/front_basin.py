"""The two muster shoulders, three crossings and two arms of the upper Weir."""
from pathlib import Path
import json
import sys
import tomllib

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "package"
sys.path.insert(0, str(ROOT/"src/reach"))
from transitions import overlay_cells, png16, rotatable

COURTS = {"reedcut": (256,132), "crown": (256,256), "kiln": (256,380)}
PADS = {1:(64,256), 2:(448,256)}
HALF = {"reedcut":(31,25), "crown":(40,34), "kiln":(31,25)}
KINDS = ("rush-turf","sill-setts","kiln-spoil","washed-shingle")
# Two paths turn around the same screen, then meet the cross-bank roads.
SHOULDER = [(64,256),(61,224),(65,196),(89,181),(117,184),(141,200)]
CROWN_ROAD = [(141,200),(164,228),(191,244),(211,256),(256,256)]
REED_ROAD = [(117,184),(153,163),(183,145),(211,132),(256,132)]
FLANK = [(184,144),(171,172),(166,205),(164,228)]
PATHS = []
for east in (False,True):
    for south in (False,True):
        for path in (SHOULDER,CROWN_ROAD,REED_ROAD,FLANK):
            PATHS.append([(512-x if east else x,512-z if south else z) for x,z in path])


def smooth(v):
    v=np.clip(v,0,1)
    return v*v*(3-2*v)


def road(x,z):
    d=np.full(np.broadcast_shapes(np.shape(x),np.shape(z)),1e6)
    # Work in one quadrant so all four route families share the same survey.
    x,z=np.minimum(x,512-x),np.minimum(z,512-z)
    for path in (SHOULDER,CROWN_ROAD,REED_ROAD,FLANK):
        for (a,b),(c,e) in zip(path,path[1:]):
            u=np.clip(((x-a)*(c-a)+(z-b)*(e-b))/((c-a)**2+(e-b)**2),0,1)
            d=np.minimum(d,(x-a-(c-a)*u)**2+(z-b-(e-b)*u)**2)
    return np.sqrt(d)


def court_edge(x,z,key):
    cx,cz=COURTS[key]
    w,h=HALF[key]
    return np.maximum(abs(x-cx)-w, abs(z-cz)-h)


def channel(z):
    return 256+11*np.sin(z/30)+5*np.cos(z/16)


def heights(x,z):
    mx=np.minimum(x,512-x)
    edge=np.minimum(mx,np.minimum(z,512-z))
    # A blunt ridge directly in front of each pad hides the full arrival disc.
    # A broad, lobed shoulder screens each arrival. Ease both faces into the
    # bank so the two-metre terrain triangles do not shade as parallel grooves.
    bend=4*np.sin((z-218)/21)+2*np.cos((z-247)/13)
    inner=smooth((mx-66)/(16+.5*bend))
    outer_face=1-smooth((mx-91-bend)/43)
    end=1-smooth((abs(z-256)-46)/34)
    crest=34+3*np.cos((z-230)/16)+2*np.sin((z-252)/30)
    berm=crest*inner*outer_face*end
    outer=15*smooth((61-edge)/47)*(1+.19*np.cos(mx/13)+.17*np.sin(z/18))
    h=8+1.5*np.cos(mx/30)*np.cos(z/44)+1.8*np.sin(z/53)+outer+berm
    for key,level in [('reedcut',13),('crown',9),('kiln',10)]:
        blend=smooth((22-court_edge(x,z,key))/22)
        h=h*(1-blend)+level*blend
    # Banks step down to still water. Each fort stands on a causeway.
    bed=smooth((16-abs(x-channel(z)))/9)
    for key in COURTS:bed*=smooth((court_edge(x,z,key)-1)/11)
    return h*(1-bed)+2.9*bed


def weights(x,z):
    dist=road(x,z)
    court=np.minimum.reduce([court_edge(x,z,k) for k in COURTS])
    paved=np.minimum(dist-6.25,court+1.0)
    shore=20-abs(x-channel(z))
    # Exposed bedding follows the two ridges. Keep the foot of each scree fan irregular.
    mx=np.minimum(x,512-x)
    shoulder=15*(1-((mx-87-2*np.sin(z/15))/24)**2-((z-256)/82)**4)
    shore=np.maximum(shore,shoulder)
    spoil=np.maximum.reduce([width*(1-((x-cx)/rx)**2-((z-cz)/rz)**2)+2.2*np.sin(x/9+z/14)
                             for cx,cz,rx,rz,width in [(215,407,41,23,11),(291,397,38,25,14),
                                                        (325,381,32,16,10),(198,374,23,13,8)]])
    fields=[-paved,np.minimum.reduce((spoil,paved-6,-shore-5)),np.minimum(shore,paved-6)]
    w=np.stack([smooth(.5+v/4) for v in fields],axis=-1)
    return np.concatenate(((1-w.max(axis=-1))[...,None],w),axis=-1)


def tile(name):
    rng=np.random.default_rng(618 if name=="sill-setts" else 619)
    z,x=np.mgrid[:256,:256]
    if name=="sill-setts":
        img=Image.new("RGB",(256,256),(109,108,92));d=ImageDraw.Draw(img)
        for j in range(8):
            for i in range(-1,9):
                a=32*i+16*(j%2);b=j*32
                v=rng.uniform(.91,1.09);col=np.array([164,158,133])
                d.rounded_rectangle((a+1,b+1,a+30,b+30),4,fill=tuple((col*v).astype(int)))
                d.line((a+5,b+3,a+25,b+2),fill=tuple((col*(v+.07)).astype(int)))
                for _ in range(15):
                    xx=a+rng.integers(4,28);yy=b+rng.integers(5,29)
                    d.point((xx,yy),fill=tuple((col*(v-.10)).astype(int)))
    else:
        light=1+.07*np.cos(z*np.pi/32)+.05*np.cos((x+z)*np.pi/64)+rng.normal(0,.05,x.shape)
        img=Image.fromarray(np.uint8(np.clip(light[...,None]*[150,110,83],0,255)))
        d=ImageDraw.Draw(img)
        for _ in range(960):
            a,b=rng.integers(0,256,2);w=rng.integers(2,9)
            d.polygon([(a,b),(a+w,b-2),(a+w-2,b+2),(a+1,b+3)],fill=tuple((np.array([142,103,77])*rng.uniform(.77,1.23)).astype(int)))
    return rotatable(np.asarray(img))


def sample(x,z):
    # All placement heights use the same 2 m triangles and quantisation as TER-003.
    i,j=int(x//2),int(z//2)
    u,v=x/2-i,z/2-j
    grid=np.rint(heights(np.array([i,i+1,i,i+1])*2,np.array([j,j,j+1,j+1])*2)/48*65535)*48/65535
    k=min(u,v) if (i+j)%2==0 else max(0,u+v-1)
    return float(grid@np.array([1-u-v+k,u-k,v-k,k]))


def terrain():
    root=P/'terrain';base=root/'front-ground';edges=root/'front-edges';data=root/'data/weir'
    for dest in (base,edges,data):dest.mkdir(parents=True,exist_ok=True)
    refs=[];mats=[]
    for name in KINDS:
        if name in ('rush-turf','washed-shingle'):
            ref=next(a for a in tomllib.loads((root/'sedge.terrain.toml').read_text())['tile_textures'] if a.endswith('/'+name+'.ktx2'))
            mat=np.asarray(Image.open((P/ref).with_suffix('.png')).convert('RGB'))
        else:
            ref='terrain/front-ground/'+name+'.ktx2';mat=tile(name)
            Image.fromarray(mat).save(base/(name+'.png'))
        mats.append(mat);refs.append(ref)
    z,x=np.mgrid[0:513:2,0:513:2]
    Image.fromarray(np.uint16(np.rint(heights(x,z)/48*65535))).save(data/'height.png')
    cells=overlay_cells(P,edges,KINDS,mats,weights(x,z).argmax(axis=2),refs)
    png16(data/'cells.png',cells)
    axis=(np.arange(1010)-.5)*64/126;x,z=np.meshgrid(axis,axis)
    tint=weights(x,z)@np.array([m.mean(axis=(0,1)) for m in mats])
    tint*=1+.036*(np.cos(x/21)*np.sin(z/14))[...,None]
    gutter=np.arange(1024)//128*126+np.arange(1024)%128
    Image.fromarray(np.uint8(tint[np.ix_(gutter,gutter)])).save(data/'far.png')
    recipe=['samples_per_side=257','cell_size=2','origin=[0,0]','layer_blend="over"',
            'tile_image="terrain/data/weir/cells.png"','tile_textures='+json.dumps(refs),
            '[height]','image="terrain/data/weir/height.png"','range=[0,48]','[colour_map]',
            'image="terrain/data/weir/far.png"','patches_per_record=4']
    for start,end in [(4,110),(153,226),(286,360),(401,508)]:
        coords=np.linspace(end,start,33)
        verts=[f'{{position=[{xx:.3f},5,{zz:.3f}],colour=4294967295,uv=[{xx/8:.3f},{zz/8:.3f}]}}'
               for zz in coords for xx in channel(zz)+np.linspace(-13,13,5)]
        recipe+=['[[water]]','kind="pond"','rows=33','columns=5','texture="environment/water/lake.ktx2"',
                 f'centre=[256,5,{(start+end)/2}]',f'radius={(end-start)/2+32}','ceiling=5.01','ripple_limit=0.0005',
                 'vertices=['+','.join(verts)+']']
    (root/'weir.terrain.toml').write_text('\n'.join(recipe)+'\n')


if __name__=='__main__':terrain()
