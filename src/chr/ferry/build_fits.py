"""The Survey and Kiln work clothes, fitted to each nation's underlying body."""
from importlib import import_module
from math import pi
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'equipment'))
from build import BODIES, KITS, fit
from cuts import shell, Workshop
from finish import paint, edge, mix


def foundation(body):
    slots=Workshop(body).slots
    upper=[p for p in slots['upper'] if p.material in ('bodice','sleeve')]
    lower=[p for p in slots['lower'] if p.material in ('linen','denim','skirt')]
    for p in upper+lower:
        p.finish='cloth'
    return upper,lower


def skirt_panel(skirt, start, stop, length, finish):
    def hang(a,t,xyz,rest):
        scallop=.035*np.cos((a-start)*2*pi/(stop-start))
        drop=(1-t)*(length-scallop)
        rest[...,1]-=drop
        xyz[...,1]-=drop
        xyz[...,0]*=1+.16*(1-t)
        xyz[...,2]*=1+.22*(1-t)
        return xyz,rest
    return shell(skirt,.10,.95,.012,finish,start=start,stop=stop,drape=hang,material='skirtside')


def textile(kit,body,p,s,t,rest,xyz,normal):
    colour=paint(kit,body,p,s,t,rest,xyz,normal)
    y=rest[...,1]
    if not kit.solar and p.finish in ('coat','leather','cloth'):
        # Embroidered gauging ladder down the outside of each wader and coat flap.
        rail=edge(s-.18,.008)
        tick=edge(np.sin(y*65),.14)*np.clip((.28-s)*45,0,1)*np.clip((s-.16)*65,0,1)
        colour=mix(colour,np.array((192,207,200)),np.maximum(rail*.85,tick*.93))
    return colour


def build(key):
    design=import_module(key)
    compatible=[name for name,kit in KITS.items() if kit.solar==design.KIT.solar]
    for body in BODIES.values():
        if (body.cloth>=2)==design.KIT.solar:
            fit(key,body,design.KIT,design.cut,getattr(design,"paint",textile),compatible)

if __name__=='__main__':
    build(sys.argv[1])
