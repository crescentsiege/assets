"""A hovering brine lantern with ribbed bells, six sweeping petals and hanging chimes."""
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/npc'))
from fauna import Animal, Creature, write_creature


class ChoirLantern(Creature):
    def __init__(self):
        self.key='brine-lantern'
        self.animal=Animal(1660, 1.84, 1.72, (80,117,127), (225,167,110), 'chorus_fold')
        self.rig,self.index,self.patches,self.legs=[],{},[],[]
        self.joint('root',None,(0,0,0))
        self.joint('trunk','root',(0,1.15,0))
        self.joint('lantern','trunk',(0,1.30,0))
        self.tube('lantern','crown',[(0,1.13,0),(0,1.26,0),(0,1.46,0),(0,1.67,0),(0,1.77,0)],
                  [(.36,.35),(.47,.45),(.36,.35),(.19,.18),(.038,.043)],2.7,24)
        self.lobe('trunk','pearl',(0,1.00,0),(.255,.28,.24),1.9,16)
        for i in range(6):
            a=2*pi*i/6
            dx,dz=cos(a),sin(a)
            name='petal'+str(i)
            self.joint(name,'trunk',(dx*.29,1.24,dz*.29))
            self.tube(name,'petal',[(dx*.23,1.30,dz*.23),(dx*.47,1.28,dz*.47),
                                    (dx*.66,1.13,dz*.66),(dx*.78,.94,dz*.78)],
                      [(.11,.14),(.15,.10),(.12,.093),(.033,.039)],1.54,12)
        for i in range(5):
            a=(i+.27)*2*pi/5
            dx,dz=cos(a),sin(a)
            length=(.55,.68,.49,.74,.59)[i]
            joint='ribbon'+str(i)
            self.joint(joint,'trunk',(dx*.16,1.03,dz*.16))
            self.tube(joint,'ribbon',[(dx*.16,1.05,dz*.16),(dx*.21,.90,dz*.21),
                                      (dx*.26,.72,dz*.25),(dx*.27,1.01-length,dz*.27)],
                      [(.046,.047),(.054,.044),(.035,.041),(.022,.021)],1.37,10)
            bead=(dx*.27,.97-length,dz*.27)
            self.lobe(joint,'bead',bead,(.070,.116,.070),1.25,12)

    def motion(self,action,t,stance):
        wave=sin(2*pi*t)
        pulse=sin(pi*t)**2
        fast=action=='run'
        beat=sin(2*pi*t*(2 if fast else 1))
        fold=pulse if action in ('attack','attack2','chorus_fold') else 0
        pose={self.index['trunk']:(.06*beat+.16*fold,.08*wave),
              self.index['lantern']:(-.041*beat,.12*beat)}
        for i in range(6):
            a=2*pi*i/6
            pose[self.index['petal'+str(i)]]=(sin(a)*(.19*beat+.55*fold), cos(a)*(.12*beat+.37*fold))
        for i in range(5):
            a=2*pi*i/5
            pose[self.index['ribbon'+str(i)]]=(.22*sin(2*pi*t+a)+.48*fold,.16*cos(2*pi*t+a)-.19*fold)
        rise=(.11 if fast else .052)*beat
        if action=='chorus_fold':
            rise+=.24*pulse
            pose[self.index['lantern']]=(-.27*pulse,.74*pulse)
        elif action=='hit':
            pose[self.index['trunk']]=(.38*pulse,-.29*pulse)
        elif action=='die':
            rest=t*t*(3-2*t)
            pose[self.index['root']]=(.76*rest,.35*rest)
            rise-=.45*rest
        return pose,rise


def nacre(animal,patch,s,t,rest,xyz,normal):
    x,y,z=np.moveaxis(xyz,-1,0)
    if patch.material=='crown':
        angle=np.arctan2(z,x)
        rib=np.exp(-((np.sin(8*angle+.3*y))/.24)**2)
        rim=np.exp(-((y-1.28)/.032)**2)
        colour=np.zeros_like(xyz)+[82,132,139]
        colour+=np.clip((y-1.22)*1.7,0,1)[...,None]*[86,67,34]
        colour+=rib[...,None]*[32,40,34] + rim[...,None]*[58,41,13]
    elif patch.material=='petal':
        distance=np.hypot(x,z)
        stripe=np.clip((distance-.40)*2.75,0,1)
        colour=np.zeros_like(xyz)+[67,101,115]+stripe[...,None]*[122,57,-9]
    elif patch.material=='ribbon':
        colour=np.zeros_like(xyz)+[67,81,109]
        colour+=np.exp(-((np.sin(26*y))/.27)**2)[...,None]*[64,55,35]
    else:
        shine=np.clip(.45+.40*normal[...,0]+.30*normal[...,1],0,1)
        colour=np.zeros_like(xyz)+[171,115,73]+shine[...,None]*[65,72,48]
    light=.93+.17*normal[...,1]+.10*normal[...,2]
    return colour*light[...,None]


def chime_icon():
    tile=Image.new('RGBA',(128,128));d=ImageDraw.Draw(tile)
    d.rounded_rectangle((4,4,123,123),radius=14,fill='#293d43',outline='#ac9991',width=5)
    d.line([(40,25),(65,41),(79,24)],fill='#81a4a9',width=6)
    d.polygon([(64,34),(83,52),(91,76),(80,93),(58,105),(42,85),(43,61)],
              fill='#c99f6f',outline='#624d45',width=4)
    d.polygon([(64,39),(72,60),(67,92),(55,92),(50,76)],fill='#eed5a2')
    d.line([(71,43),(81,66),(73,90)],fill='#977257',width=4)
    tile.resize((32,32),Image.Resampling.LANCZOS).save(ROOT/'package/ui/hushsalt/choir-bead.png')


if __name__=='__main__':
    write_creature(ChoirLantern(),nacre,far_minimums={'crown':(3,6),'pearl':(2,4)})
    chime_icon()
