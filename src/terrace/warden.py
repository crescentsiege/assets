"""Gatewarden field clothes, hinge-capped arms and the sixteen outlet-proof stamps."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src/copper'))
import issue
from issue import patrol,oilskins,outfits,arms,mounts,icons,BODIES,Kit,fit,shell,mix,edge
KEYS=('hingeward','bronze-knuckle','glass-strider','sun-step','datum-reader','outlet-seer','silver-vigil','daybreak-bell')
ARMS=(('hinge-sabre','glass-board','datum-glaive','sill-lancet','wire-bow','weir-crook','gate-mallet'),
      ('outlet-sword','sun-buckler','gate-cleaver','brass-spur','high-reflex','sun-stave','knuckle-maul'))
DESIGNS={key:(role,starter,((101,123,130),(194,172,130))[i%2],((172,185,181),(135,106,73))[i%2])
         for i,(key,(role,starter,*_)) in enumerate(zip(KEYS,outfits.DESIGNS.values()))}
def cut(body,kit):
    pieces = outfits.cut(body,kit)
    upper = pieces['upper']
    chest, left, right = upper[:3]
    cap = 'buckle' if kit.solar else 'plate'
    if kit.role == 'warrior':
        # Broad paired hinge covers and a steel bridge across the sternum.
        for part in (left, right):
            upper.append(shell(part, .62, .98, .076, cap))
        upper.append(shell(chest, .45, .79, .037, 'cuirass', start=-1.32, stop=1.32))
    elif kit.role == 'rogue':
        # Tight sleeves leave the shoulder line open. Double bindings
        # follow the long arm of the counterweight runner.
        arm = left if kit.solar else right
        for low, high in ((.20,.32), (.37,.5)):
            upper.append(shell(arm, low, high, .030, cap))
    elif kit.role == 'mage':
        # One deep projecting bell guard balances the reading sleeve.
        upper.append(shell(left if kit.solar else right, .58, .96, .064, cap))
        upper.append(shell(chest, .15, .70, .044, 'cuirass', start=-.70, stop=.70))
    else:
        # The larger cape covers the short inner collar. Drop the
        # inner layer first so the two rims do not cross at distance.
        for layer in upper:
            if layer.finish=='lining':
                layer.limit=1
        # The choir's rounded shoulder cape has a scalloped lower edge.
        def scallop(angle, height, xyz, rest):
            drop = (.032+.025*np.cos(8*angle))*(1-height)
            xyz[...,1] -= drop
            rest[...,1] -= drop
            return xyz,rest
        upper.append(shell(chest,.58,.91,.049,'lining',drape=scallop))
        for part in (left,right):
            upper.append(shell(part,.72,.92,.041,'lining',drape=scallop))
    return pieces


def insignia(kit, p, s, t, rest, n, paint):
    x, y, _ = np.moveaxis(rest, -1, 0)
    glow = (.90+.14*n[...,1]+.11*n[...,2]+.04*np.cos(12*np.pi*s))[..., None]
    shade = np.array((74,41,34) if kit.solar else (42,48,70))*glow
    thread = np.array((248,210,129) if kit.solar else (200,231,222))*glow
    ground = np.array((146,61,44) if kit.solar else (45,89,108))*glow
    if p.finish in ('buckle','plate','cuirass','scale'):
        # A row of dark hinge barrels with a pin at either end.
        repeat = (s*(8 if p.closed else 5))%1
        slots = edge(repeat-.61,.11)*np.clip((.39-abs(t-.50))*24,0,1)
        paint = mix(paint, shade, .86*slots)
        paint = mix(paint, thread, edge(abs(t-.5)-.37,.036))
        if p.finish=='cuirass' and kit.role=='mage':
            # A visible staff scale with descending bars left and right.
            tick = edge((t*6)%1-.5,.14)
            left = np.where((t*3)%1<.5, s, 1-s)
            plate = mix(shade, thread, tick*np.clip((.55-left)*65,0,1))
            return mix(plate, thread, edge(s-.5,.05))
        return paint
    if p.material in ('linen','denim'):
        return mix(paint, shade, .59)
    if kit.role=='priest':
        if p.finish=='lining':
            trim = edge(t-.12,.044)+edge(t-.24,.022)
            return mix(ground, thread, trim)
        if p.finish=='stole':
            return mix(thread, shade, edge(abs(s-.5)-.36,.046))
        if p.material=='bodice':
            return mix(shade, thread, edge(abs(x)-.076,.021))
    if kit.role=='mage':
        if p.material=='skirtside':
            hem = t-.14+.061*np.cos(6*np.pi*s)
            paint = mix(paint,ground,np.clip((.08-hem)*58,0,1))
            return mix(paint,thread,edge(hem-.087,.025))
        if p.material=='bodice':
            return mix(ground,thread,edge(abs(x)-.083,.017))
    if kit.role=='rogue':
        if p.material=='bodice':
            cross = y-1.27+.52*abs(x)
            ribs = np.maximum(edge(cross-.055,.011),edge(cross+.055,.011))
            paint = mix(paint,shade,np.clip((.078-abs(cross))*110,0,1))
            return mix(paint, thread, ribs)
        if p.material=='sleeve':
            return mix(paint,ground,np.clip((1.16-y)*48,0,1))
    if kit.role=='warrior' and p.material=='skirtside':
        return mix(ground,thread,edge(t-.14,.022))
    return paint


def metal(kit,body,p,s,t,rest,xyz,n):
    paint=outfits.textile(kit,body,p,s,t,rest,xyz,n)
    if p.finish in ('plate','cuirass','scale','buckle'):
        u=s*(6 if kit.solar else 9)%1;v=t*4%1
        pin=np.exp(-((u-.21)/.083)**2-((v-.26)/.11)**2)
        light=.82+.29*n[...,1]+.12*n[...,2]+.24*edge(u-.44,.12)-.19*edge(u-.91,.057)+.34*pin
        paint=np.array([179,131,73] if kit.solar else [139,162,166])*light[...,None]
    if p.finish in ('cloth','lining','robe','coat','stole'):
        hem=edge(t-.14,.025)+.65*edge(t-.20,.012)
        paint=mix(paint,np.array(kit.lining),np.minimum(1,hem*.76))
    return insignia(kit,p,s,t,rest,n,paint)


def tool(m,family,solar):
    for i,(x,y,z) in enumerate(m.positions):
        if family=='shield':x*=1.18+.10*np.cos(3*y);z*=1.22
        elif family=='bow':z+=.095*np.sin(5*y)
        elif y>.18 and family in ('blade','dagger','greatblade'):x=x*(1.32 if y<.44 else 1.06)+.027*y*y
        elif y>.38 and family in ('staff','mace'):x*=1.61;z*=1.40
        m.positions[i]=(x,y,z)
def brass(path,solar,family):
    arms.atlas(path,solar,family);rgb=np.array(Image.open(path).convert('RGB'),float);y,x=np.mgrid[:256,:256];field=x>=192
    rib=field & ((x%20)<3);pin=field & (((x%29-9)**2+(y%29-9)**2)<12)
    rgb[rib]*=.78;rgb[pin]=[227,177,101] if solar else [199,220,222];Image.fromarray(np.uint8(rgb)).save(path)
def build():
    for i,(key,(role,starter,cloth,lining)) in enumerate(DESIGNS.items()):
        solar=bool(i%2);kit=Kit(key.title(),role,solar,cloth,lining,(190,137,75) if solar else (156,174,174),(79,70,59))
        partners=(starter,list(outfits.DESIGNS)[i],patrol.KEYS[i],oilskins.KEYS[i],issue.KEYS[i],'kilnwright' if solar else 'sounder')
        for body in BODIES.values():
            if (body.cloth>=2)==solar:fit(key,body,kit,cut,metal,partners,{'upper':650,'lower':450})
    arms.build(ARMS,'gatewarden',tool,brass);mounts.build(DESIGNS,ARMS,'gatewarden');icons.build(1600,1631)
    folder=ROOT/'package/ui/icons/gatewarden'
    for path in sorted(folder.glob('*.png')):
        if path.stem.startswith('proof-') or path.stem.endswith(('-upper','-lower')):continue
        im=Image.open(path).convert('RGBA');d=ImageDraw.Draw(im)
        d.polygon([(20,24),(25,19),(31,23),(31,29),(25,32),(20,29)],fill='#d5ac65',outline='#715432')
        d.arc((22,22,29,29),180,360,fill='#4c483a',width=2);d.line((22,27,29,27),fill='#4c483a')
        im.save(folder/('proof-'+path.name))
if __name__=='__main__':build()
