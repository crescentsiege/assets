"""Cut inventory cameos directly from the fitted garments and hand tools."""
from pathlib import Path
import json,struct,tomllib
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'package'

def geometry(path):
    data=path.read_bytes()
    size=struct.unpack_from('<I',data,12)[0]
    doc=json.loads(data[20:20+size]); base=28+size
    def load(index):
        a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']]
        width={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
        dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        return np.frombuffer(data,dtype,count=a['count']*width,offset=base+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,width)
    p=doc['meshes'][0]['primitives'][0];attr=p['attributes']
    return load(attr['POSITION']),load(attr['TEXCOORD_0']),load(p['indices']).reshape(-1,3)

def icon(path,tex,solar,garment,left):
    xyz,uv,tris=geometry(path);x,y,z=xyz.T
    xx=.88*x+.47*z;zz=-.47*x+.88*z
    yy=-y+.12*zz
    if not garment:
        xx,yy=.87*xx-.49*yy,.49*xx+.87*yy
    if left:xx=-xx
    points=np.column_stack((xx,yy));points-=points.min(axis=0)
    points*=102/max(np.ptp(points,axis=0))
    points+=(128-points.max(axis=0))/2
    mat=np.asarray(Image.open(tex).convert('RGB'))
    im=Image.new('RGBA',(128,128));draw=ImageDraw.Draw(im)
    border='#bd8a53' if solar else '#9baeb1'
    draw.rounded_rectangle((2,2,125,125),radius=14,fill='#253638',outline=border,width=4)
    canvas=Image.new('RGBA',im.size)
    pen=ImageDraw.Draw(canvas)
    for i in np.argsort(zz[tris].mean(axis=1)):
        tri=tris[i]; coords=uv[tri].mean(axis=0)
        colour=mat[int(np.clip(coords[1],0,.999)*mat.shape[0]),int(np.clip(coords[0],0,.999)*mat.shape[1])].astype(float)
        a,b,c=xyz[tri];n=np.cross(b-a,c-a);n=n/max(np.linalg.norm(n),1e-8)
        light=.98+.20*n[1]+.12*n[2]-.13*n[0]
        if not garment:
            colour=colour*1.16+np.array([12,15,14])
        pen.polygon([tuple(p) for p in points[tri]],fill=tuple(np.clip(colour*light,0,255).astype(int))+(255,))
    silhouette=canvas.getchannel('A').filter(ImageFilter.MaxFilter(5 if not garment else 3))
    im.paste(('#c9a174' if solar else '#acbdc2'),(0,0,128,128),silhouette)
    im.alpha_composite(canvas)
    # National issue stamp, visible even when the pack is reduced to native size.
    if solar:draw.ellipse((8,9,20,21),outline=border,width=3)
    else:draw.line((8,9,8,23,19,23),fill=border,width=3)
    return im.resize((32,32),Image.Resampling.LANCZOS)

def build(first=1200,last=1231):
    def rows(name):return tomllib.loads((ROOT/f'src/tables/{name}.toml').read_text())['row']
    looks=rows('item_looks')
    for item in rows('items'):
        if not first<=item['id']<=last:continue
        look=next(r for r in looks if r['model']==item['model'])
        if 'part' in look:
            mesh=P/look['part'];tex=mesh.with_suffix('').with_suffix('.png')
        else:
            plug=tomllib.loads((P/look['plug']).read_text());mesh=P/plug['mesh'];tex=(P/plug['material']['texture']).with_suffix('.png')
        out=(P/item['icon']).with_suffix('.png');out.parent.mkdir(parents=True,exist_ok=True)
        icon(mesh,tex,min(item['races'])>4,'part' in look,'-left.' in out.name).save(out)
if __name__=='__main__':build()
