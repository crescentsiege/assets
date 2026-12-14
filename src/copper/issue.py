"""Sluice Guard fittings for the two crews at the splitter works."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/fen'))
import oilskins
from oilskins import patrol,outfits,arms,mounts,icons,BODIES,Kit,fit,shell,mix,edge
KEYS=('gate-rivet','sun-rivet','sluice-runner','ore-scout','water-clerk','burnished-rod','pan-vigil','forge-votive')
ARMS=(('stop-sword','pan-shield','haul-cleaver','gauge-knife','split-bow','spill-staff','rivet-mace'),
      ('slag-sabre','gate-disc','ore-pole','pin-knife','haul-reflex','turn-staff','lip-hammer'))
DESIGNS={key:(role,starter,((148,153,143),(154,100,68))[i%2],((86,100,106),(214,167,106))[i%2])
         for i,(key,(role,starter,*_)) in enumerate(zip(KEYS,outfits.DESIGNS.values()))}
def cut(body,kit):
    pieces = outfits.cut(body,kit)
    upper = pieces['upper']
    chest, left, right = upper[:3]
    if kit.role == 'warrior':
        # A pair of high stepped guards over the original scale sleeves.
        for sleeve in (left, right):
            upper.append(shell(sleeve, .73, .98, .080, 'plate'))
        upper.append(shell(chest, .21, .76, .035, 'cuirass', start=-1.49, stop=1.49))
    elif kit.role == 'rogue':
        # Turn the raised side away from the leather shoulder already on
        # the runner's coat. The other arm needs only a narrow wrist band.
        high, low = (left, right) if kit.solar else (right, left)
        upper.append(shell(high, .59, .95, .056, 'plate'))
        upper.append(shell(low, .16, .34, .025, 'buckle'))
    elif kit.role == 'mage':
        # A small circular staff gauge sits under the neck binding.
        upper.append(shell(chest, .22, .72, .036, 'cuirass', start=-.96, stop=.96))
    else:
        # Expose the paired stoles below a short, high brass yoke.
        upper.append(shell(chest, .70, .87, .044, 'cuirass'))
        for sleeve in (left, right):
            upper.append(shell(sleeve, .75, .92, .039, 'plate'))
    return pieces


def station(kit, p, s, t, rest, n, rgb):
    x, y, _ = np.moveaxis(rest, -1, 0)
    light = (.91+.12*n[...,1]+.10*n[...,2]+.04*np.cos(10*np.pi*s))[...,None]
    slate = np.array((63,42,37) if kit.solar else (30,54,71))*light
    pale = np.array((250,206,138) if kit.solar else (222,235,212))*light
    enamel = np.array((130,45,25) if kit.solar else (37,103,112))*light

    if p.finish in ('plate','cuirass','buckle'):
        band = np.maximum(edge(t-.11,.043), edge(t-.90,.038))
        rgb = mix(rgb, pale, band)
        if p.finish != 'cuirass':
            return rgb
        if kit.role == 'mage':
            # White ticks, a dark enamel dial and a needle leaning right.
            u, v = x, y-1.206
            r = np.hypot(u,v)
            rgb = mix(rgb, slate, np.clip((.098-r)*210, 0, 1))
            dial = edge(r-.089,.006)
            ticks = edge(r-.067,.012)*np.maximum(0,np.cos(16*np.arctan2(v,u)))**2
            needle = edge(u-.50*v,.009)*np.clip((.058-abs(v-.015))*200,0,1)
            return mix(rgb, pale, np.maximum.reduce((dial,ticks,needle)))
        if kit.role == 'warrior':
            gate = np.maximum(abs(x)-.087, .048-abs(x))
            rgb = mix(rgb, slate, np.clip(-gate*175,0,1))
            return mix(rgb, pale, edge(abs(x)-.083,.008))
        return mix(rgb, pale, .82*edge(t-.45,.11))

    if kit.role == 'mage' and p.material == 'sleeve' and p.finish == 'robe':
        # Bind the robe itself. A second hoop here separates on a bent arm.
        cuff = mix(slate, pale, np.maximum(edge(t-.79,.035), edge(t-.95,.03)))
        return mix(rgb, cuff, np.clip((t-.74)*64,0,1))
    if p.material == 'bodice':
        if kit.role == 'rogue':
            # Painted baldric continues over the back of the working coat.
            d = y-1.21-(1.1 if kit.solar else -1.1)*x
            rgb = mix(rgb, slate, np.clip((.075-abs(d))*100,0,1))
            return mix(rgb, pale, edge(abs(d)-.059,.008))
        if kit.role == 'priest':
            if p.finish == 'stole':
                return mix(pale, enamel, edge(abs(s-.5)-.34,.08))
            stripe = abs(abs(x)-.081)
            return mix(enamel, pale, np.clip((.031-stripe)*190,0,1))
        if kit.role == 'mage':
            return mix(rgb, enamel, np.clip((.122-abs(x))*120,0,1))
    if p.material in ('denim','linen'):
        return mix(rgb, slate, .61)
    if p.material == 'skirtside':
        if kit.role == 'priest':
            return mix(enamel, pale, np.clip((.28-abs(s-.5))*40, 0, 1))
        if kit.role == 'mage':
            rgb = mix(rgb, enamel, np.clip((.26-t)*65,0,1))
            return mix(rgb, pale, np.maximum(edge(t-.235,.026), edge(t-.092,.018)))
        return mix(rgb, pale, edge(t-.10,.028))
    return rgb


def plated(kit,body,p,s,t,rest,xyz,n):
    rgb=outfits.textile(kit,body,p,s,t,rest,xyz,n)
    if p.finish in ('plate','cuirass','scale','buckle'):
        row=np.floor(t*(6 if kit.solar else 3));v=t*(6 if kit.solar else 3)%1
        u=(s*(9 if kit.solar else 6)+.5*(row%2))%1
        border=np.minimum(u,1-u);lip=edge(v-.16,.087)
        rivet=np.exp(-((u-.16)/.083)**2-((v-.27)/.10)**2)
        light=.81+.19*n[...,1]+.16*n[...,2]+.32*lip-.24*edge(v-.89,.11)-.22*edge(border,.045)+.32*rivet
        rgb=np.array([180,104,62] if kit.solar else [82,98,107])*light[...,None]
    if p.finish in ('cloth','lining','robe','coat','stole'):
        welt=edge(t-.13,.016);rgb=mix(rgb,np.array(kit.lining),.74*welt)
    return station(kit,p,s,t,rest,n,rgb)


def forge(m,k,solar):
    for i,(x,y,z) in enumerate(m.positions):
        if k=='shield':x*=1.26-.26*np.clip(y+.45,0,1);z*=1.17
        elif k=='bow':z+=.085*np.sin(4*y);x*=1.05
        elif y>.19 and k in ('blade','greatblade','dagger'):x=x*(1.21 if y<.46 else .92)-.055*y*y
        elif y>.38 and k in ('mace','staff'):x*=1.54;z*=1.40
        m.positions[i]=(x,y,z)
def stamp(path,solar,k):
    arms.atlas(path,solar,k);raw=np.array(Image.open(path).convert('RGB'),float);y,x=np.mgrid[:256,:256]
    field=(x>191);stud=field&(((x%27-8)**2+(y%31-8)**2)<16)
    raw[field&((y%31)<3)]*=.62;raw[stud]=[219,164,96] if solar else [186,198,200]
    Image.fromarray(np.uint8(raw.clip(0,255))).save(path)
def build():
    for i,(key,(role,starter,cloth,lining)) in enumerate(DESIGNS.items()):
        solar=bool(i%2);kit=Kit(key.title(),role,solar,cloth,lining,(187,123,69) if solar else (103,121,130),(75,63,53))
        partners=(starter,list(outfits.DESIGNS)[i],patrol.KEYS[i],oilskins.KEYS[i],'kilnwright' if solar else 'sounder')
        for body in BODIES.values():
            if (body.cloth>=2)==solar:fit(key,body,kit,cut,plated,partners,{'upper':650,'lower':450})
    arms.build(ARMS,'sluice-guard',forge,stamp);mounts.build(DESIGNS,ARMS,'sluice-guard');icons.build(1500,1531)
if __name__=='__main__':build()
