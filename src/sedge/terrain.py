"""Paint the Sedge Ferry ground materials, blending records, relief and water channel."""
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image,ImageDraw
from land import bank,south,ground,weights
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reach'))
from transitions import rotatable,overlay_cells,png16
from shapes import PACKAGE

KINDS=('rush-turf','washed-shingle','tide-silt','wheel-track','oak-landing')
def paintings():
    rng=np.random.default_rng(7402)
    yy,xx=np.mgrid[:256,:256];u,v=xx*2*np.pi/256,yy*2*np.pi/256
    ripple=.55*np.sin(4*v+np.sin(3*u))+.3*np.cos(6*u+2*v)
    for i,base in enumerate(((102,109,66),(141,129,100),(103,98,77),(155,132,92),(131,105,72))):
        shade=1+.066*ripple+.035*np.sin(9*u+7*v)+rng.normal(0,.025,xx.shape)
        if i==4:
            board=(yy%47)/47
            shade=.92+.035*(np.floor(yy/47)%3)+.08*np.sin(22*v+2*np.sin(2*u))-.39*np.exp(-(board/.06)**2)+.14*np.exp(-((board-.095)/.045)**2)
        if i==2:shade+=.08*np.cos(13*v+1.2*np.sin(3*u))
        im=Image.fromarray(np.uint8(np.clip(np.array(base)*shade[...,None],0,255)));draw=ImageDraw.Draw(im)
        for k in range((1650,1600,280,750,105)[i]):
            x,y=map(int,rng.integers(0,256,2));c=np.array(base)*rng.uniform(.65,1.27)
            rgb=lambda f:tuple(np.clip(c*f,0,255).astype(int))
            if i==0:
                dx,dy=rng.integers(-4,4),rng.integers(4,11)
                draw.line((x,y,x+dx,y-dy),fill=rgb(.8),width=2);draw.line((x+1,y-1,x+dx,y-dy),fill=rgb(1.14))
            elif i in (1,3):
                w=int(rng.integers(2,9 if i==1 else 5));h=max(1,w//2)
                draw.ellipse((x,y,x+w,y+h),fill=rgb(.78));draw.line((x+1,y,x+w-1,y),fill=rgb(1.26))
            else:draw.line((x,y,x+int(rng.integers(3,24)),y-1),fill=rgb(.91))
        yield rotatable(np.asarray(im))

def build():
    base=PACKAGE/'terrain/sedge-ground';tiles=PACKAGE/'terrain/sedge-transitions';data=PACKAGE/'terrain/data/sedge'
    for p in (base,tiles,data):p.mkdir(parents=True,exist_ok=True)
    materials=list(paintings());textures=[]
    for name,pixels in zip(KINDS,materials):
        Image.fromarray(pixels).save(base/(name+'.png'));textures.append('terrain/sedge-ground/'+name+'.ktx2')
    z,x=np.mgrid[:1025,:1025];h=ground(x,z)
    # Leave the crest and the playable grid intact. Coarse terrain triangles
    # would otherwise poke out in front of the projecting marl shelves.
    depth=np.minimum(np.minimum(x,z),np.minimum(1024-x,1024-z))
    foot=h[np.clip(z,7,1017),np.clip(x,7,1017)]
    h=np.where((depth>3)&(depth<7),np.minimum(h,foot+.12),h)
    # In a distant patch the last terrain row can meet the
    # first walkable cell directly. Tuck that row behind the
    # marl as well. Retain the full crest at depths 1 to 3.
    h=np.where(depth==0,np.minimum(h,foot+1.35),h)
    Image.fromarray(np.rint(h/48*65535).astype(np.uint16)).save(data/'height.png')
    cells=overlay_cells(PACKAGE,tiles,KINDS,materials,weights(x,z).argmax(axis=-1),textures)
    used_edges = {(PACKAGE / ref).with_suffix('.png') for ref in textures}
    for tile in tiles.glob('*.png'):
        if tile not in used_edges:
            tile.unlink()
    # Planks stay aligned along the quay. Rotatable borders match every neighbouring orientation.
    cells[:,:,2][cells[:,:,0]==4]=0
    png16(data/'cells.png',cells)
    coord=(np.arange(506)-.5)*256/126;x,z=np.meshgrid(coord,coord);w=weights(x,z)
    # Filter each painted material to the colour map's four texels per metre.
    # The same sun and terrain normals light both passes in the viewer. Baking a
    # second slope shadow into the far map made the full-detail patch stand out.
    rgb=np.zeros((*x.shape,3))
    for i,m in enumerate(materials):
        low=np.asarray(Image.fromarray(m).resize((4,4),Image.Resampling.BOX),float)
        # Average the eight allowed tile turns to remove directional undersampling.
        if i != 4:
            low=sum(np.rot90(tile,k) for tile in (low,low[:,::-1]) for k in range(4))/8
        distant=low[np.floor(z*4).astype(int)%4,np.floor(x*4).astype(int)%4]
        if i==0:
            # Preserve the blade-value distribution after the distant texture
            # is quantized. This matches the tile mip over open, level turf.
            brush=m[np.floor(z*93+x*17).astype(int)%256,np.floor(x*89-z*23).astype(int)%256]
            distant=distant+[1,2,1]+.15*(brush-m.mean(axis=(0,1)))
        rgb+=w[...,i,None]*distant
    from towpath import patina,bake
    colour,opacity=patina(x,z,w)
    rgb=rgb*(1-opacity[...,None])+colour*opacity[...,None]
    bake(data)
    indices=np.arange(512)//128*126+np.arange(512)%128
    Image.fromarray(np.uint8(np.clip(rgb+.5,0,255))[np.ix_(indices,indices)]).save(data/'far.png')
    from soundings import channel, WIDTH, ROWS
    records = list(channel(PACKAGE/'environment/water'))
    (PACKAGE/'terrain/sedge.terrain.toml').write_text(f'''samples_per_side = 1025
cell_size = 1.0
origin = [0,0]
layer_blend = "over"
tile_image = "terrain/data/sedge/cells.png"
tile_textures = {json.dumps(textures)}
[height]
image = "terrain/data/sedge/height.png"
range = [0,48]
[colour_map]
image = "terrain/data/sedge/far.png"
patches_per_record = 32
[light_map]
image = "terrain/data/sedge/towpath.png"
texels_per_cell = 4
used_texels = 2
darkness = 1.0
[[water]]
kind = "pond"
rows = {ROWS}
columns = {WIDTH}
texture = "environment/water/sedge.ktx2"
centre = [64,2.55,29]
radius = 78
ceiling = 2.56
ripple_limit = 0.0005
vertices = [
'''+',\n'.join(records)+'\n]\n')
if __name__=='__main__':build()
