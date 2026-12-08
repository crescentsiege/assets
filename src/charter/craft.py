"""Shared painted lettering, material panels, timber framing and short acoustic cues."""
from pathlib import Path
import math,sys,wave
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/'src/sedge'),str(ROOT/'src/reach'),str(ROOT/'src')]
from shapes import Surface,export,PACKAGE
from fittings import spar
from audio import RATE,TAU,band_noise

def folder(rel):
    path=PACKAGE/rel
    path.mkdir(parents=True,exist_ok=True)
    return path

def emblem(symbol,base,ink,size=256):
    """Paint from a 256-unit cartoon so the sign and the small marks share a die."""
    im=Image.new('RGB',(256,256),base);d=ImageDraw.Draw(im)
    rng=np.random.default_rng(363)
    for _ in range(1100):
        x,y=rng.integers(2,254,2);value=rng.uniform(.87,1.10)
        d.line((x,y,min(253,x+rng.integers(1,12)),y),fill=tuple(int(min(255,c*value)) for c in base))
    d.rounded_rectangle((10,10,245,245),radius=18,outline=ink,width=5)
    d.rounded_rectangle((20,20,235,235),radius=12,outline=ink,width=2)
    def line(p,w=10):d.line(p,fill=ink,width=w,joint='curve')
    def disk(x,y,r):d.ellipse((x-r,y-r,x+r,y+r),fill=ink)
    if symbol in ('key','keys'):
        for y in ([102,157] if symbol=='keys' else [125]):
            d.ellipse((56,y-24,104,y+24),outline=ink,width=10);line([(100,y),(197,y),(197,y+22)]);line([(171,y),(171,y+16)])
    elif symbol in ('quill','reed'):
        for x,y in ([(90,65),(124,45),(160,74)] if symbol=='reed' else [(109,56)]):
            line([(x-33,196),(x+18,y+14)],7);d.polygon([(x-10,155),(x+7,y+15),(x+46,y),(x+25,y+64)],fill=ink)
    elif symbol=='parcel':
        d.rectangle((53,83,202,179),outline=ink,width=9);line([(55,85),(128,144),(201,85)],7);disk(128,139,13)
    elif symbol in ('seal','wheel'):
        d.ellipse((70,66,186,182),outline=ink,width=11)
        for i in range(8):
            a=i*math.pi/4;line([(128,124),(128+73*math.cos(a),124+73*math.sin(a))],7)
        disk(128,124,14)
    elif symbol=='rank':
        for y in (60,100,140):line([(61,y+42),(128,y),(195,y+42)],12)
    elif symbol in ('gate','bridge'):
        for x in (63,113,163):line([(x,76),(x,181)],11)
        line([(48,83),(207,83)],16);line([(51,161),(201,161)],8)
        line([(49,194),(91,184),(136,197),(199,185)],6)
    elif symbol=='lamp':
        line([(86,89),(127,49),(169,89),(155,177),(99,177),(86,89),(169,89)],8)
        d.polygon([(128,102),(144,145),(130,157),(115,145)],fill=ink)
    elif symbol is not None:raise ValueError(symbol)
    return im.resize((size,size),Image.Resampling.LANCZOS)

def sign(m,x,y,z,w,h):
    m.simple_face([(x-w/2,y,z),(x+w/2,y,z),(x+w/2,y+h,z),(x-w/2,y+h,z)],0)

class FullSheet(Surface):
    map_uv=staticmethod(lambda mat,u,v:(u,v))

def cue(group,name,notes,duration,noise,decay):
    t=np.arange(round(RATE*duration))/RATE
    mono=np.zeros(len(t))
    for i,(at,hz,strength) in enumerate(notes):
        s=t[int(at*RATE):]-t[int(at*RATE)]
        tone=(np.sin(TAU*hz*s)+.29*np.sin(TAU*(hz*2.68)*s)*np.exp(-9*s)+
              noise*band_noise(len(s),hz*.8,hz*5,157+i)*np.exp(-15*s))
        mono[int(at*RATE):]+=strength*np.minimum(1,520*s)*np.exp(-decay*s)*tone
    mono*=np.minimum(1,(duration-t)*80)
    file=folder('sound/'+group)/(name+'.wav')
    with wave.open(str(file),'wb') as wav:
        wav.setparams((1,2,RATE,len(t),'NONE','not compressed'))
        wav.writeframes(np.rint(mono*(21000/max(abs(mono)))).astype('<i2').tobytes())

class BuildingSurface(Surface):
    """Map our semantic materials onto the sixteen painted village swatches."""
    @staticmethod
    def map_uv(material,u,v):
        slot=(9,13,3,0,7,11,12,15,15)[material]
        return ((slot%4+.014+.972*u)/4,(slot//4+.014+.972*v)/4)

def fitted_shape(path, sections, collide):
    """Write independently painted shape parts at their authored detail levels."""
    from assetlib import Glb, material
    from shapes import progressive
    glb = Glb()
    material(glb, sections[0][3])
    glb.doc['materials'] = []
    meshes = []
    children = []
    for name, surface, build, texture in sections:
        levels = [(len(surface.positions), len(surface.indices)) for _ in build(surface)]
        primitive = surface.primitive(glb)
        primitive['material'] = len(meshes)
        primitive['extensions'] = {'CS_progressive_mesh': progressive(glb, levels)}
        glb.doc['materials'].append({'extensions': {'CS_material': {'texture': texture, 'colour_op': 'texture'}}})
        children.append({'name': name, 'mesh': len(meshes)})
        meshes.append({'primitives': [primitive]})
    hull = Surface()
    collide(hull)
    root = {'children': list(range(1, len(children) + 1)), 'extensions': {'CS_shape': {'collision': len(children) + 1}}}
    nodes = [root, *children, {'mesh': len(meshes)}]
    meshes.append({'primitives': [hull.primitive(glb, collision=True)]})
    glb.doc['extensionsUsed'].extend(['CS_progressive_mesh', 'CS_shape', 'CS_collision'])
    glb.doc.update(nodes=nodes, meshes=meshes, scenes=[{'nodes': [0]}], scene=0)
    glb.write(path)
