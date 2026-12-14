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
def survey_marks(kit, p, s, t, rest, n, rgb):
    """Quarry crews wear a balance beam or a stepped sun on the same drill."""
    x, y, _ = np.moveaxis(rest, -1, 0)
    light = (.9+.12*n[...,1]+.09*n[...,2]+.04*np.cos(10*pi*s))[...,None]
    shale = np.array((60, 57, 68))*light
    rust = np.array((142, 52, 34))*light
    chalk = np.array((241, 224, 180))*light
    gold = np.array((244, 168, 65))*light
    beam = kit.role == 'mage'
    if p.material in ('linen', 'denim'):
        return mix(rgb, shale if beam else rust, .65)
    if p.material == 'bodice':
        if beam:
            # A pivot between two brass weights. Carry the beam to the
            # side seams so the crossbar still reads at travel distance.
            face = abs(x)+.45*abs(y-1.266)
            rgb = mix(rgb, shale, np.clip((.188-face)*150, 0, 1))
            rgb = mix(rgb, gold, edge(face-.168, .009))
            weight = abs(abs(x)-.088)
            pivot = abs(x)+.62*abs(y-1.30)
            drop = np.clip((.051-abs(y-1.244))*180, 0, 1)
            rgb = mix(rgb, chalk, np.maximum(edge(y-1.295,.012), edge(weight,.006)*drop))
            lozenge = np.minimum(pivot, weight+.62*abs(y-1.216))
            return mix(rgb, gold, np.clip((.028-lozenge)*240, 0, 1))
        if p.finish == 'stole':
            stripe = np.clip((.30-abs(s-.5))*40, 0, 1)
            return mix(rust, chalk, stripe)
        rise = y-1.174-.036*np.floor(abs(x)/.055)
        rgb = mix(rgb, rust, np.clip((rise+.045)*105, 0, 1))
        rgb = mix(rgb, chalk, edge(rise,.011))
        disk = np.hypot(x, y-1.255)
        rays = np.cos(12*np.arctan2(y-1.255,x))
        return mix(rgb, gold, np.clip((.049+.024*np.maximum(rays,0)-disk)*170, 0, 1))
    if p.material == 'sleeve':
        rgb = mix(rgb, shale if beam else rust, np.clip((1.145-y)*65, 0, 1))
        return mix(rgb, chalk, np.maximum(edge(y-1.111,.012),edge(y-1.073,.006)))
    if p.material == 'skirtside':
        if beam:
            angle = abs(s-.5)
            rgb = mix(rgb, shale, np.clip((angle-.29)*48, 0, 1))
            rgb = mix(rgb, gold, edge(angle-.322, .017))
            return mix(rgb, chalk, edge(t-.135, .024))
        # The split point repeats the steps of the dawn collar.
        line = abs(s-.5)+.40*(1-t)
        rgb = mix(rust, chalk, np.clip((.525-line)*42, 0, 1))
        return mix(rgb, gold, edge(line-.591, .023))
    return rgb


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
    if kit.solar and kit.role in ('mage', 'priest'):
        return survey_marks(kit, p, s, t, rest, n, rgb)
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
