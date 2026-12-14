"""Marsh Expedition oilcloth, vented bronze lamp guards and silver rail fittings."""
from pathlib import Path
import sys
from math import pi
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/chalkbank'))
import patrol
from patrol import outfits,arms,mounts,icons,BODIES,Kit,fit,shell,mix,edge
KEYS=('wickwarden','shadeguard','pool-scout','rush-dancer','mist-reader','amber-flue','night-vigil','wick-bearer')
ARMS=(('rush-sabre','wick-board','sedge-cleaver','rush-lancet','osier-bow','mist-crook','cage-mallet'),
      ('oil-hanger','shade-disc','marsh-glaive','lamp-lancet','reed-reflex','fen-crook','vent-maul'))
DESIGNS={key:(role,starter,((45,68,79),(155,110,64))[i%2],((123,148,145),(148,84,51))[i%2])
         for i,(key,(role,starter,_,_)) in enumerate(zip(KEYS,outfits.DESIGNS.values()))}
def cut(body,kit):
    pieces=outfits.cut(body,kit);upper=pieces['upper'];chest,left,right=upper[:3]
    upper.append(shell(left if kit.solar else right,.65,.94,.057,'buckle' if kit.solar else 'plate'))
    for side in (-1,1):
        a,b=sorted([side*.10,side*1.3])
        upper.append(shell(chest,.035,.42,.029,'coat',start=a,stop=b))
    return pieces
def lantern_dye(kit, p, s, t, rest, n, rgb):
    """Linen lamp stoles for the keepers, soot-black baffles for the flue crews."""
    x, y, _ = np.moveaxis(rest, -1, 0)
    light = np.clip(.90+.14*n[...,1]+.10*n[...,2]+.026*np.sin(12*pi*s), .68, 1.1)
    dark = np.array((53, 41, 46))*light[...,None]
    madder = np.array((124, 43, 31))*light[...,None]
    wick = np.array((251, 226, 171))*light[...,None]
    brass = np.array((240, 159, 62))*light[...,None]
    keeper = kit.role == 'priest'

    if p.material in ('linen','denim'):
        return mix(rgb, dark, .72 if keeper else .57)
    if p.material == 'sleeve':
        cuff = np.clip((1.13-y)*38, 0, 1)
        rgb = mix(rgb, madder if keeper else dark, cuff)
        return mix(rgb, wick if keeper else brass, edge(y-1.106, .014))
    if p.material == 'bodice':
        if keeper:
            # Two bands run from the shoulders down to the belt, clear
            # of the bronze guard. A lit lamp sits between them.
            band = abs(abs(x)-.092)
            rgb = mix(rgb, madder, np.clip((.165-abs(x))*110, 0, 1))
            rgb = mix(rgb, wick, np.clip((.038-band)*230, 0, 1))
            rgb = mix(rgb, brass, edge(band-.046, .007))
            if p.finish == 'stole':
                return mix(wick, brass, edge(abs(s-.5)-.38, .055))
            bowl = np.clip(1.3-abs(x)/.042-abs(y-1.211)/.029, 0, 1)
            flame = np.hypot(x+.009*np.sin((y-1.26)*45), (y-1.29)*.45)
            rgb = mix(rgb, wick, np.clip((.032-flame)*185, 0, 1))
            return mix(rgb, brass, np.clip(2*bowl+edge(y-1.226,.007)*(abs(x)<.054), 0, 1))
        # Chevrons wrap around both sides of the collar. Wide slots
        # survive the distant view, finer stitching follows the rim.
        height = y-.49*abs(x)
        rgb = mix(rgb, dark, np.clip((height-1.12)*62, 0, 1))
        slots = np.clip((.58+np.cos(x*93))*3, 0, 1)
        field = np.clip((.064-abs(height-1.263))*90, 0, 1)
        rgb = mix(rgb, brass, slots*field)
        return mix(rgb, wick, np.maximum(edge(height-1.144,.014), edge(height-1.176,.006)))
    if p.material == 'skirtside':
        if keeper:
            # Turn the ends of the hanging stole back under two gold bars.
            band = abs(s-.5)
            rgb = mix(madder, wick, np.clip((.29-band)*65, 0, 1))
            return mix(rgb, brass, np.maximum(edge(t-.10,.034), edge(t-.18,.017)))
        line = t-.12-.075*np.cos(4*pi*s)
        rgb = mix(rgb, dark, np.clip((.095-line)*50, 0, 1))
        bars = np.clip((.30-abs((s*7)%1-.5))*14, 0, 1)
        rgb = mix(rgb, brass, bars*np.clip((.06-abs(line))*65, 0, 1))
        return mix(rgb, wick, edge(line-.101,.018))
    return rgb


def wax(kit,body,p,s,t,rest,xyz,n):
    rgb=outfits.textile(kit,body,p,s,t,rest,xyz,n)
    if p.finish in ('plate','buckle','cuirass','scale'):
        aperture=np.clip((.25-abs((s*9)%1-.5))*9,0,1)*np.clip((.32-abs(t-.51))*16,0,1)
        rim=edge(t-.19,.018)+edge(t-.83,.026)
        rgb=mix(rgb,np.array([53,48,37]) if kit.solar else np.array([70,89,92]),aperture*(.84 if kit.solar else .38))
        return mix(rgb,np.array([216,171,100]) if kit.solar else np.array([202,216,212]),np.clip(rim*.8,0,1))
    if p.finish in ('coat','robe','cloth','lining','stole','leather'):
        highlight=np.clip((n[...,1]*.45+n[...,2]*.67-.32)*.34,0,.15)
        rgb=mix(rgb,np.array([182,158,108]) if kit.solar else np.array([157,183,180]),highlight)
        welt=edge(t-.11,.023)+.55*edge(t-.155,.012)
        rgb=mix(rgb,np.array(kit.lining),np.clip(.86*welt,0,1))
    if kit.solar and kit.role in ('mage', 'priest'):
        return lantern_dye(kit, p, s, t, rest, n, rgb)
    return rgb


def forge(mesh,family,solar):
    for i,(x,y,z) in enumerate(mesh.positions):
        if family=='shield':x*=1.19-.27*np.clip(y+.4,0,1);z*=1.18
        elif family=='bow':z+=.075*np.sin(y*5);x*=.92
        elif family in ('staff','mace') and y>.36:x*=1.5;z*=1.21;x+=.10*(y-.36)
        elif family in ('dagger','blade','greatblade') and y>.16:x=x*.87+.095*(y-.16)**2
        mesh.positions[i]=(x,y,z)
def cover(path,solar,family):
    arms.atlas(path,solar,family);im=np.array(Image.open(path).convert('RGB'),float);y,x=np.mgrid[:256,:256]
    cell=(x>=192)&(y%40>8)&(y%40<30)
    vent=cell & ((x%18)>5) & ((x%18)<11)
    im[vent]*=.40;im[cell&((x%18)==5)]=[210,168,100] if solar else [178,210,204]
    Image.fromarray(im.clip(0,255).astype('uint8')).save(path)
def build():
    for i,(key,(role,starter,cloth,lining)) in enumerate(DESIGNS.items()):
        solar=bool(i%2);kit=Kit(key.title(),role,solar,cloth,lining,(187,135,75) if solar else (163,183,181),(80,62,43))
        partners=(starter,list(outfits.DESIGNS)[i],patrol.KEYS[i],'kilnwright' if solar else 'sounder')
        for body in BODIES.values():
            if (body.cloth>=2)==solar:fit(key,body,kit,cut,wax,partners,{'upper':650,'lower':450})
    arms.build(ARMS,'marsh-expedition',forge,cover)
    mounts.build(DESIGNS,ARMS,'marsh-expedition');icons.build(1400,1431)
if __name__=='__main__':build()
