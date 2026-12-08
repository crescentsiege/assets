"""Tailor the two Watch pennons to the chest anchor of each national body."""
from pathlib import Path
import json
import math
import struct
import sys
import tomllib
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from assetlib import PACKAGE, Glb, Mesh, material

BODIES=('human_f','lunar_human_m','lunar_elf_f','lunar_elf_m','solar_human_f','solar_human_m','solar_beast_f','solar_beast_m')
WARDROBE=PACKAGE/'item/pennons'
UI=PACKAGE/'ui/front/honours'


def paint(lunar):
    """Warp/weft, a couched metallic border and a hand-stitched national device."""
    z,x=np.mgrid[:256,:256]
    base=np.array((49,53,104) if lunar else (143,42,50))
    thread=np.array((218,225,220) if lunar else (245,187,95))
    relief=(1+.16*np.cos(x/16+.6*np.sin(z/52))+.032*np.cos(x*np.pi)+.028*np.cos(z*np.pi/2))
    im=Image.fromarray(np.uint8(np.clip(base*relief[...,None],0,255)))
    d=ImageDraw.Draw(im)
    for edge in (11,244):
        d.line((edge,0,edge,256),fill=tuple(thread),width=4)
        for y in range(0,256,7):d.line((edge+3,y,edge+4,y+3),fill=tuple((thread*.76).astype(int)))
    ink=tuple(thread)
    if lunar:
        d.arc((76,49,178,151),49,307,fill=ink,width=13)
        d.polygon(((85,132),(120,143),(151,121),(129,151)),fill=ink)
        for y in (174,189):d.line((56,y,124,y+15,194,y-3),fill=ink,width=3)
    else:
        d.ellipse((103,85,153,135),fill=ink)
        for i in range(11):
            a=math.pi*(.03+.094*i)
            d.polygon([(128+int(r*math.cos(a+t)),111-int(r*math.sin(a+t))) for r,t in ((33,-.06),(69,0),(33,.06))],fill=ink)
        for y in (161,180):d.line((38,y-12,128,y+16,219,y-12),fill=ink,width=4)
    return im


def emblem(lunar,rank=False):
    """Draw the UI designs on a supersampled transparent canvas."""
    im=Image.new('RGBA',(128,128));d=ImageDraw.Draw(im)
    edge='#dce4e8' if lunar else '#f9cc83'
    cloth='#4b537c' if lunar else '#953338'
    if rank:
        d.polygon([(64,7),(105,32),(104,75),(64,118),(24,75),(23,32)],fill='#29323c',outline=edge,width=6)
    else:
        d.line((23,18,102,18),fill='#d2ae75',width=8)
        d.polygon([(30,21),(97,21),(105,111),(66,77),(21,111)] if lunar else
                  [(44,21),(87,21),(114,93),(64,112),(15,91)],fill=cloth,outline=edge,width=4)
    if lunar:
        d.arc((41,32,87,77),48,303,fill=edge,width=9)
    else:
        d.ellipse((52,49,75,72),fill=edge)
        for a in range(0,360,45):
            t=math.radians(a)
            d.line([(64+r*math.cos(t),60+r*math.sin(t)) for r in (16,23)],fill=edge,width=4)
    return im.resize((32,32),Image.Resampling.LANCZOS)


def fit(body,lunar,slug):
    root=tomllib.loads((PACKAGE/f'chr/{body}/base.cschr').read_text())
    data=(PACKAGE/root['skeleton']).read_bytes()
    joints={n['name']:n.get('translation',[0,0,0]) for n in json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])['nodes']}
    shoulder=joints['shoulder_l'][0]
    length=joints['spine'][1]*(.84 if lunar else .62)
    depth=.31 if 'beast' in body else (.215 if body.endswith('_m') else .183)
    mesh=Mesh()
    # Nine columns allow the split and the fan to have real folded hems.
    for r in range(6):
        v=r/5
        for i in range(9):
            u=i/8; c=2*u-1
            width=shoulder*(.78+v*(.18 if lunar else .48))
            hem=(.25*(1-abs(c))**4 if lunar else .105*c*c)
            pos=(c*width,.145-v*length+v**4*hem,-depth+.056*c*c-.125*v+.018*math.cos(3*math.pi*c+.4*v))
            mesh.vertex(pos,(0,0,-1),(u,v))
    for r in range(5):
        for i in range(8):
            a=r*9+i
            mesh.indices.extend((a,a+1,a+9,a+1,a+10,a+9))
    # Return face with independent normals. Back-face culling stays correct on edge views.
    count=len(mesh.positions)
    for (x,y,z),(u,v) in zip(mesh.positions[:],mesh.uv[:]):
        mesh.vertex((x,y,z+.004),(0,0,1),(u,v))
    mesh.indices.extend(i+count for i in reversed(mesh.indices[:]))
    glb=Glb();tex=f'item/pennons/{slug}.ktx2';material(glb,tex)
    glb.doc.update(nodes=[{'mesh':0}],meshes=[{'primitives':[mesh.primitive(glb)]}],scenes=[{'nodes':[0]}],scene=0)
    glb.write(WARDROBE/f'{body}.glb')
    (WARDROBE/f'{body}.csplug').write_text(f'mesh = "item/pennons/{body}.glb"\njoint = "chest"\n\n[material]\ntexture = "{tex}"\ncolour_op = "texture"\n')


if __name__=='__main__':
    for path in (WARDROBE,UI):path.mkdir(parents=True,exist_ok=True)
    for i,slug in enumerate(('accord','dominion')):
        lunar=i==0
        paint(lunar).save(WARDROBE/(slug+'.png'))
        emblem(lunar).save(UI/(slug+'.png'))
        emblem(lunar,True).save(UI/(slug+'-mark.png'))
        for body in BODIES[i*4:i*4+4]:fit(body,lunar,slug)
