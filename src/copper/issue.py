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
    pieces=outfits.cut(body,kit);chest,left,right=pieces['upper'][:3]
    for sleeve in (left,right):
        pieces['upper'].append(shell(sleeve,.69,.96,.061,'plate'))
    pieces['upper'].append(shell(chest,.21,.76,.035,'cuirass',start=-1.49,stop=1.49))
    return pieces
def plated(kit,body,p,s,t,rest,xyz,n):
    rgb=outfits.textile(kit,body,p,s,t,rest,xyz,n)
    if p.finish in ('plate','cuirass','scale','buckle'):
        row=np.floor(t*(6 if kit.solar else 3));v=t*(6 if kit.solar else 3)%1
        u=(s*(9 if kit.solar else 6)+.5*(row%2))%1
        border=np.minimum(u,1-u);lip=edge(v-.16,.087)
        rivet=np.exp(-((u-.16)/.083)**2-((v-.27)/.10)**2)
        light=.81+.19*n[...,1]+.16*n[...,2]+.32*lip-.24*edge(v-.89,.11)-.22*edge(border,.045)+.32*rivet
        return np.array([180,104,62] if kit.solar else [82,98,107])*light[...,None]
    if p.finish in ('cloth','lining','robe','coat','stole'):
        welt=edge(t-.13,.016);return mix(rgb,np.array(kit.lining),.74*welt)
    return rgb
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
