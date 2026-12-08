"""Bellwater stall fittings. Preserve the load-bearing frame at the coarsest LOD."""
from pathlib import Path
from math import sin,cos,pi
import sys
import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'reach'))
from shapes import Surface, export, PACKAGE


class Bench(Surface):
    @staticmethod
    def map_uv(mat,u,v):
        return ((mat+.025+.95*u)/4,.012+.976*v)


def palette(path,quench):
    y,x=np.mgrid[:256,:64]
    u,v=x/63,y/255
    grain=2.7*np.sin(5*v)+np.sin(11*v+2*u)
    wood=.91+.11*np.cos(35*u+grain)+.08*np.cos(69*u+grain)-.19*np.exp(-((u-.05)/.055)**2)
    iron=.71+.34*np.cos(4*u-.8)+.24*np.exp(-((v-.08)/.03)**2)+.04*np.sin(58*u+75*v)
    bronze=.79+.27*np.cos(5*u-1)+.19*np.exp(-((v-.10)/.04)**2)
    river=.86+.08*np.cos(24*v+1.8*np.sin(7*u))+.24*np.maximum(0,np.cos(44*v+3*np.cos(9*u)))**14
    tones=((102,78,58),(90,89,79),(173,128,73),(72,122,121)) if quench else (
           (133,99,67),(82,82,79),(178,140,81),(74,99,117))
    bands=[np.clip(a[...,None]*c,0,255).astype('uint8') for a,c in zip((wood,iron,bronze,river),tones)]
    Image.fromarray(np.concatenate(bands,axis=1)).save(path)


def rack(m):
    for x in (-.58,.58):
        m.box(x,0,0,.11,1.32,.13,0)
        m.box(x,0,0,.24,.09,.62,1)
    m.box(0,1.14,0,1.34,.13,.10,0)
    m.box(0,.48,0,1.34,.10,.12,0)
    yield
    # Samples hang across the crossbar. Their varied lengths leave a clear skyline.
    for i,x in enumerate((-.40,-.13,.13,.40)):
        y=.35+.075*(i%3)
        m.loft([(y,x,.12,.014,.015),(.79,x,.10,.026,.021),
                (1.13,x,.09,.018,.014)],5,2 if i%2 else 1)
        m.box(x,1.08,.045,.107,.045,.18,2)
    m.box(0,1.27,0,.47,.19,.065,3)
    for x in (-.18,.18):
        m.box(x,1.31,.037,.032,.096,.025,2)
    yield


def trough(m):
    # The side and end boards bound an open basin. The low water leaves the inner rim visible.
    for x in (-.60,.60):
        m.box(x,0,0,.16,.24,.70,0)
    m.box(0,.19,0,1.70,.12,.66,0)
    for z in (-.33,.33):
        m.box(0,.28,z,1.74,.40,.070,0)
    for x in (-.835,.835):
        m.box(x,.28,0,.07,.40,.62,0)
    m.box(0,.47,0,1.60,.015,.59,3)
    yield
    for x in (-.63,.63):
        for z in (-.373,.373):
            m.box(x,.21,z,.077,.46,.027,1)
            for y in (.28,.57):
                m.box(x,y,z*1.045,.033,.033,.018,2)
        m.box(x,.18,0,.077,.026,.74,1)
    for z in (-.33,.33):
        m.box(0,.675,z,1.78,.046,.097,0)
    m.loft([(.39,.86,.09,.044,.04),(.43,.90,.09,.055,.045),
            (.46,.91,.09,.044,.038)],6,2)
    yield


def build():
    for name,shape,dimensions in [('sample-rack',rack,(1.34,1.30,.46)),
                                  ('quench-trough',trough,(1.76,.70,.74))]:
        prefix='obj/blocking/ferry/'
        out=PACKAGE/prefix
        out.mkdir(exist_ok=True,parents=True)
        w,h,d=dimensions
        export('ferry',name,shape,lambda m:m.box(0,0,0,w,h,d,0),
               prefix+name+'.ktx2',mesh=Bench())
        palette(out/(name+'.png'),name=='quench-trough')


if __name__=='__main__':
    build()
