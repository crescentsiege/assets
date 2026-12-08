"""Level-eleven River Patrol issue. Survey bars on canvas, square counterweights on ochre drill."""
from pathlib import Path
import sys
from math import pi
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/lower_banks'))
import outfits,arms,mounts,icons
from outfits import BODIES,Kit,fit,shell,mix,edge
KEYS=('cutwatch','tileward','ledge-strider','flint-runner','bar-reader','sun-fulcrum','white-cantor','dawn-scale')
ARMS=(('bench-hanger','survey-board','chalk-shear','notch-knife','cut-yew','datum-staff','bench-mace'),
      ('weight-sabre','square-buckler','kiln-bill','flint-knife','horn-limb','sun-balance','weigh-maul'))
DESIGNS={key:(role,starter,(52,77,103) if i%2==0 else (159,122,71),(190,192,173) if i%2==0 else (150,94,46))
         for i,(key,(role,starter,_,_)) in enumerate(zip(KEYS,outfits.DESIGNS.values()))}
def cut(body,kit):
    pieces=outfits.cut(body,kit);chest=pieces['upper'][0]
    if kit.role in ('warrior','mage'):
        shoulder=pieces['upper'][1 if kit.solar else 2]
        pieces['upper'].append(shell(shoulder,.64,.88,.050,'buckle' if kit.solar else 'lining'))
    else:pieces['upper'].append(shell(chest,.13,.27,.026,'belt',start=-2.4,stop=2.4))
    return pieces
def paint(kit,body,p,s,t,rest,xyz,n):
    rgb=outfits.textile(kit,body,p,s,t,rest,xyz,n)
    if p.finish in ('coat','cloth','robe','lining','stole','leather'):
        binding=edge(t-.13,.040)+.7*edge(t-.21,.012)
        if kit.solar:
            lozenge=(np.abs((s*8)%1-.5)<.25)&(abs(t-.22)<.075)
            rgb=mix(rgb,np.array([174,122,62]),lozenge*.8)
            rgb=mix(rgb,np.array([213,177,116]),edge(t-.28,.016)*lozenge)
        else:
            scale=edge((t*9)%1-.22,.075)*np.clip((.105-abs(s-.24))*40,0,1)
            rgb=mix(rgb,np.array([188,207,199]),scale*.84)
        rgb=mix(rgb,np.array([195,184,149]) if kit.solar else np.array([205,207,184]),np.clip(binding*.82,0,1))
    return rgb
def fittings():
    for old,(key,(role,starter,cloth,lining)) in zip(outfits.DESIGNS,DESIGNS.items()):
        solar=starter in ('gatekeeper','ember-runner','ochre','hearth')
        kit=Kit(key.title(),role,solar,cloth,lining,(184,129,68) if solar else (170,183,182),(83,61,43))
        for body in BODIES.values():
            if (body.cloth>=2)==solar:
                fit(key,body,kit,cut,paint,(old,starter,'kilnwright' if solar else 'sounder'),{'upper':650,'lower':450})
def forge(mesh,family,solar):
    # A flat survey spine, stepped square guard and broad counterpoise
    # distinguish the issue in silhouette without moving either palm plug.
    for i,(x,y,z) in enumerate(mesh.positions):
        if family in ('blade','greatblade','dagger') and y>.10:
            x=x*(1.23 if y<.30 else .86)-(.016 if solar and y>.3 else .006)*y
        elif family=='shield':
            x*=1.15 if y<.17 else .83;z*=1.17
        elif family=='bow' and abs(y)>.19:x=x*1.27+.035*abs(y)
        elif family in ('staff','mace') and y>.35:
            x*=1.38;z*=1.12
        mesh.positions[i]=(x,y,z)
def enamel(path,solar,family):
    arms.atlas(path,solar,family)
    rgb=np.asarray(Image.open(path).convert('RGB'),dtype=float)
    yy,xx=np.mgrid[:256,:256];panel=xx>=192
    rgb[panel]=rgb[panel]*([1.06,.96,.78] if solar else [1.09,1.11,1.12])
    if solar:
        stamp=panel&(abs((xx%32)-16)<10)&(abs((yy%64)-32)<10)
        rgb[stamp]=rgb[stamp]*.44+np.array([182,135,76])*.56
    else:
        tape=panel&((xx<201)|(xx>245)|((yy%44<4)&(xx<227)))
        rgb[tape]=rgb[tape]*.28+np.array([201,209,186])*.72
    Image.fromarray(rgb.clip(0,255).astype('uint8')).save(path)
def build():
    fittings()
    arms.build(ARMS,'river-patrol',forge,enamel)
    mounts.build(DESIGNS,ARMS,'river-patrol')
    icons.build(1300,1331)
if __name__=='__main__':build()
