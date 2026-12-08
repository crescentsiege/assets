"""The two watch houses, their crossing, and two cut patterns for charter cloaks."""
from pathlib import Path
import sys,struct,json,tomllib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'charter'))
from craft import *
from shapes import STONE,WOOD,ROOF,PLASTER,WINDOW,CLOTH
from assetlib import Glb,material
KIT='obj/blocking/weir'
STOCK='obj/blocking/village/building-materials.ktx2'
def watch(m):
    # The deep toe remains below the whole sloping site. Two battered courses
    # carry the shaft and expose a bevel where the footing meets the turf.
    m.loft([(-1.70,0,0,2.93,2.93),(.12,0,0,2.86,2.86),(.22,0,0,2.77,2.77)],12,STONE)
    m.loft([(.19,0,0,2.64,2.64),(.44,0,0,2.62,2.62),(.53,0,0,2.48,2.48)],12,STONE)
    m.loft([(-.6,0,0,2.28,2.28),(.65,0,0,2.14,2.14),(5.5,0,0,1.64,1.64)],8,STONE)
    m.loft([(5.38,0,0,2.11,2.11),(5.76,0,0,2.16,2.16)],8,WOOD)
    m.loft([(6.95,0,0,2.41,2.41),(8.28,0,0,.12,.12)],8,ROOF)
    yield
    for i in range(8):
        a=i*math.pi/4;x,z=1.68*math.sin(a),1.68*math.cos(a)
        m.box(x,5.7,z,.16,1.34,.16,WOOD)
    yield
def wheel(m):
    m.box(0,-.35,0,4.32,3.02,3.53,STONE);m.box(0,2.64,0,4.61,.22,3.8,WOOD)
    m.loft([(2.85,0,0,3,2.53),(4.21,0,0,1.47,.55)],4,ROOF)
    yield
    # Two rims share an axle. Each paddle crosses both rims.
    for i in range(12):
        a=i*math.pi/6;b=a+math.pi/6
        def pt(h,r,x):return (x,1.64+r*math.sin(h),r*math.cos(h))
        for x in (2.34,2.83):
            spar(m,pt(a,1.48,x),pt(b,1.48,x),.085,WOOD,5)
        spar(m,pt(a,1.52,2.23),pt(a,1.52,2.95),.14,WOOD,5)
        if i%2==0:spar(m,pt(a,.12,2.6),pt(a,1.52,2.6),.09,WOOD,5)
    yield
def gauge(m):
    m.loft([(-.2,0,0,1.16,1.16),(.32,0,0,1.12,1.12),(.52,0,0,.80,.80)],8,STONE)
    m.box(0,.46,0,.54,3.05,.47,WOOD)
    yield
    for i in range(12):m.box(-.03,.68+i*.23,.25,.41 if i%3==0 else .22,.057,.10,PLASTER)
    m.loft([(3.48,0,0,.47,.47),(3.62,0,0,.40,.40),(3.99,0,0,.05,.05)],8,ROOF);yield
def gate(m):
    for x in (-2.35,2.35):m.box(x,-.20,0,.55,3.6,.64,STONE)
    m.box(0,2.96,0,5.42,.41,.77,WOOD)
    yield
    for x in np.arange(-2.06,2.1,.51):m.box(x,.12,0,.46,2.59,.30,WOOD)
    for y in (.52,1.96):m.box(0,y,.19,4.61,.19,.19,ROOF)
    yield
def lever(m):
    m.loft([(-.12,0,0,.67,.59),(.23,0,0,.65,.58),(.57,0,0,.39,.36)],8,STONE)
    spar(m,(0,.42,0),(0,1.32,.47),.095,WOOD,8);yield
    for x in (-.25,.25):m.box(x,.52,0,.11,.43,.28,ROOF)
    for x in (-.33,.33):m.box(x,.62,0,.10,.19,.18,WOOD)
    spar(m,(-.36,1.32,.47),(.36,1.32,.47),.093,ROOF,8);yield
def bridge(m):
    for x in (-1.23,1.23):m.box(x,-.35,0,.29,.35,8.32,WOOD)
    m.box(0,-.09,0,2.78,.18,8.36,WOOD);yield
    for x in (-1.42,1.42):
        for z in (-3.91,-1.3,1.3,3.91):m.box(x,-.15,z,.16,1.31,.19,WOOD)
        for y in (.51,1.01):m.box(x,y,0,.13,.13,8,WOOD)
    for z in np.linspace(-3.9,3.9,15):m.box(0,.072,z,2.76,.045,.44,WOOD)
    yield
def counter(m):
    m.box(0,.82,0,2.74,.18,1.27,WOOD)
    for x in (-1.17,1.17):m.box(x,0,0,.23,2.49,.79,WOOD)
    m.box(0,2.43,0,2.95,.21,1.52,ROOF);yield
    for x in (-.74,0,.74):
        m.box(x,1.15,-.20,.57,1.24,.10,CLOTH)
        m.box(x,1.26,-.13,.59,.09,.11,PLASTER)
    m.box(0,.99,.35,1.04,.16,.42,PLASTER)
    m.box(0,.22,0,2.44,.14,.62,WOOD);yield
def board(m):
    for x in (-1.05,1.05):m.box(x,-.13,0,.25,2.85,.28,WOOD)
    m.box(0,.89,0,2.49,1.65,.24,WOOD);m.box(0,2.53,0,2.74,.24,.65,ROOF);yield
    for i in range(7):
        x=-.91+(i%4)*.54;y=1.06+i//4*.68
        m.box(x,y,.14,.38,.49,.048,PLASTER);m.box(x,y+.36,.18,.23,.047,.035,ROOF)
    yield
MODULES=[('gauge-tower',watch,5.86,7.1,5.86),('wheelhouse',wheel,5.7,3.7,3.8),('central-gauge',gauge,1.8,3.6,1.8),('sluice-gate',gate,5.3,3.5,.7),('gate-lever',lever,1.18,1.3,1.1),('catwalk',bridge,2.9,.15,8.4),('ruler-board',board,2.6,2.6,.54),('cloak-counter',counter,2.9,2.5,1.24)]
BODIES=['human_f','lunar_human_m','lunar_elf_f','lunar_elf_m','solar_human_f','solar_human_m','solar_beast_f','solar_beast_m']
def cloth(name,symbol,base):
    im=emblem(symbol,base,(215,184,117));a=np.asarray(im,dtype=float);y,x=np.mgrid[:256,:256]
    folds=1+.13*np.cos(x/9+.8*np.cos(y/63))+.043*np.cos(x/2.3)-.1*y/256
    return Image.fromarray(np.clip(a*folds[...,None],0,255).astype('uint8'))
def cloaks():
    dest=folder('item/cloaks')
    for name, symbol, base in [
        ('reed-bank', 'reed', (39, 71, 101)),
        ('canyon-steps', 'rank', (128, 56, 40)),
        ('lantern-watch', 'lamp', (47, 52, 101)),
        ('bronze-span', 'bridge', (113, 41, 39)),
    ]:
        cloth(name, symbol, base).save(dest / (name + '.png'))
    for design,symbol,base in [('tide-key','key',(42,81,89)),('ember-wheel','wheel',(126,61,37))]:
        tex=f'item/cloaks/{design}.ktx2';cloth(design,symbol,base).save(dest/(design+'.png'))
        for body in BODIES:
            raw=(PACKAGE/tomllib.loads((PACKAGE/f'chr/{body}/base.cschr').read_text())['skeleton']).read_bytes()
            nodes=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])['nodes'];j={n['name']:n['translation'] for n in nodes}
            width=j['shoulder_l'][0]*1.12;length=j['spine'][1]*1.16;depth=.31 if 'beast' in body else .20
            mesh=FullSheet()
            # The simple cloak solver indexes positions in this exact order,
            # from the free hem (row zero) up to the fixed shoulder line.
            for r in range(11):
                v=1-r/10
                for i in range(17):
                    u=i/16;theta=2*u-1
                    xyz=(theta*(width+.085*v),j['neck'][1]-.022-length*v+.08*theta**2*v**5,
                         -depth+.095*theta**2-v*.19+.017*math.cos(u*31+v*1.8))
                    normal=np.array([.40*theta,.10,-1.]);normal/=np.linalg.norm(normal)
                    mesh.vertex(xyz,tuple(normal),(u,v))
            for r in range(10):
                for i in range(16):
                    a=r*17+i
                    mesh.indices.extend([a,a+17,a+1,a+1,a+17,a+18])
            g=Glb();material(g,tex);g.doc.update(nodes=[{'mesh':0}],meshes=[{'primitives':[mesh.primitive(g)]}],scenes=[{'nodes':[0]}],scene=0)
            stem=design+'-'+body;g.write(dest/(stem+'.glb'))
            template=Path(__file__).with_name('company-cloak.toml').read_text()
            (dest/(stem+'.csplug')).write_text(template.replace('DESIGN',design).replace('FIT',stem))

def standard_panel(mesh, bottom, z, height):
    # The coarse face keeps the emblem readable in the distance. The folded hem
    # and rolled top corners give the hanging cloth thickness at close range.
    coords=[(-.56,bottom,z),(.56,bottom,z),(.56,bottom+height,z),(-.56,bottom+height,z)]
    mesh.simple_face(coords,0)
    yield
    for side in (-1,1):
        x=side*.56
        edge=[(x,bottom,z),(x+side*.035,bottom+.08,z-.08),
              (x+side*.035,bottom+height,z-.08),(x,bottom+height,z)]
        mesh.simple_face(edge,0,[(.5+.49*side,1),(.5+.48*side,.98),
                                 (.5+.48*side,0),(.5+.49*side,0)])
    yield

def build():
    dest=folder(KIT);ui=folder('ui/icons/weir')
    for i,(name,symbol,base) in enumerate([('lunar-standard','key',(38,77,87)),('solar-standard','wheel',(118,55,32))]):
        cloth(name,symbol,base).save(dest/(name+'.png'))
    for i,(name,fn,w,h,d) in enumerate(MODULES):
        def hull(mesh):
            if name=='gauge-tower':
                mesh.loft([(-1.70,0,0,2.93,2.93),(.22,0,0,2.77,2.77),
                           (.53,0,0,2.48,2.48),(5.55,0,0,1.68,1.68)],12,STONE)
            else:
                mesh.box(0,-.12,0,w,h,d,WOOD)
        if i < 2:
            flag=('lunar-standard','solar-standard')[i]
            bounds=((2.63,2.00,2.07),(.82,1.86,1.67))[i]
            parts=[('Building',BuildingSurface(),fn,STOCK),
                   ('Standard',FullSheet(),lambda surface:standard_panel(surface,*bounds),KIT+'/'+flag+'.ktx2')]
            fitted_shape(dest/(name+'.glb'),parts,hull)
        else:
            export('weir',name,fn,hull,STOCK,BuildingSurface(),always_lods=True)
    for name,symbol in [('hold-gauge','gate'),('turn-lever','key'),('clear-spillway','wheel')]:
        emblem(symbol,(40,70,76),(237,191,111),32).save(ui/(name+'.png'))
    cloaks()
if __name__=='__main__':build()
