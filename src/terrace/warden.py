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
    pieces=outfits.cut(body,kit);chest,left,right=pieces['upper'][:3]
    for part in (left,right):
        pieces['upper'].append(shell(part,.77,.99,.065,'buckle' if kit.solar else 'plate'))
    pieces['upper'].append(shell(chest,.45,.79,.037,'cuirass',start=-1.32,stop=1.32))
    return pieces
def metal(kit,body,p,s,t,rest,xyz,n):
    paint=outfits.textile(kit,body,p,s,t,rest,xyz,n)
    if p.finish in ('plate','cuirass','scale','buckle'):
        u=s*(6 if kit.solar else 9)%1;v=t*4%1
        pin=np.exp(-((u-.21)/.083)**2-((v-.26)/.11)**2)
        light=.82+.29*n[...,1]+.12*n[...,2]+.24*edge(u-.44,.12)-.19*edge(u-.91,.057)+.34*pin
        return np.array([179,131,73] if kit.solar else [139,162,166])*light[...,None]
    if p.finish in ('cloth','lining','robe','coat','stole'):
        hem=edge(t-.14,.025)+.65*edge(t-.20,.012);return mix(paint,np.array(kit.lining),np.minimum(1,hem*.76))
    return paint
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
