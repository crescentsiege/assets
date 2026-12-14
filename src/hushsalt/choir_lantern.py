"""A hovering brine lantern with ribbed bells, six sweeping petals and hanging chimes."""
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/npc'))
from fauna import Animal, Creature
from articulation import export
from sculpt import hinge


class ChoirLantern(Creature):
    def __init__(self):
        self.key='brine-lantern'
        self.animal=Animal(1780, 1.84, 1.72, (80,117,127), (225,167,110), 'chorus_fold')
        self.rig,self.index,self.patches=[],{},[]
        self.joint('root',None,(0,0,0))
        self.joint('trunk','root',(0,1.15,0))
        self.joint('lantern','trunk',(0,1.30,0))
        self.tube('lantern','crown',[(0,1.13,0),(0,1.26,0),(0,1.46,0),(0,1.67,0),(0,1.77,0)],
                  [(.36,.35),(.47,.45),(.36,.35),(.19,.18),(.038,.043)],2.7,24)
        self.joint("core","trunk",(0,1.156,0))
        self.lobe('core','pearl',(0,1.00,0),(.255,.28,.24),1.9,16)
        self.groups={"head":[self.patches[0]],"upper":[self.patches[1]],"hands":[],"lower":[],"feet":[]}
        for i in range(6):
            a=2*pi*i/6
            dx,dz=cos(a),sin(a)
            name='petal'+str(i)
            self.joint(name,'trunk',(dx*.29,1.24,dz*.29))
            self.joint(name+"_tip",name,(dx*.58,1.21,dz*.58))
            self.tube(name,'petal',[(dx*.23,1.30,dz*.23),(dx*.47,1.28,dz*.47),
                                    (dx*.66,1.13,dz*.66),(dx*.78,.94,dz*.78)],
                      [(.11,.14),(.15,.10),(.12,.093),(.033,.039)],1.54,12)
            blade=self.patches[-1]
            blade.rest=blade.xyz.copy()
            blade.rest[...,1]=np.arange(4)[:,None]
            blade.skin=hinge(self.index[name],self.index[name+"_tip"],1.5,.99)
            self.groups["hands"].append(blade)
        for i in range(5):
            a=(i+.27)*2*pi/5
            dx,dz=cos(a),sin(a)
            length=(.55,.68,.49,.74,.59)[i]
            joint='ribbon'+str(i)
            self.joint(joint,'trunk',(dx*.16,1.03,dz*.16))
            self.joint(joint+"_end",joint,(dx*.26,.72,dz*.25))
            self.tube(joint,'ribbon',[(dx*.16,1.05,dz*.16),(dx*.21,.90,dz*.21),
                                      (dx*.26,.72,dz*.25),(dx*.27,1.01-length,dz*.27)],
                      [(.046,.047),(.054,.044),(.035,.041),(.022,.021)],1.37,10)
            bead=(dx*.27,.97-length,dz*.27)
            self.patches[-1].skin=hinge(self.index[joint+"_end"],self.index[joint],.72,.133)
            self.groups["lower"].append(self.patches[-1])
            self.joint(joint+"_bead",joint+"_end",(dx*.27,1.01-length,dz*.27))
            self.lobe(joint+"_bead",'bead',bead,(.070,.116,.070),1.38,12)
            self.groups["feet"].append(self.patches[-1])

    def motion(self,action,t,name):
        phase=2*pi*t
        wave=sin(phase)
        p=sin(pi*t)**2
        beat=sin(phase*(2 if name=="run" else 1))
        fall=t*t*(3-2*t) if name=="die" else 0
        chorus=p if name=="chorus_fold" else 0
        alert=p if name=="alert" else 0
        toll=p if name=="toll" else 0
        furl=p if name=="furl" else 0
        settle=p if name=="settle" else 0
        recoil=p if name=="hit" else 0
        turn=p if name=="attack" else -p if name=="attack2" else 0
        dizzy=p*sin(3*phase) if name=="stun" else 0
        sway=p*wave if name=="idle2" else 0
        forward=.26 if name=="run" else .14 if name=="walk" else 0
        quiet=1-max(settle,fall)
        lean=(.06*beat+.17*abs(turn)+.32*recoil+.31*dizzy+forward)*quiet
        pose={"trunk":(lean,.08*wave+.43*turn+.39*sway,.24*dizzy),
              "lantern":(-.044*beat-.26*chorus,.12*beat+.74*chorus-.34*turn,.32*recoil),
              "core":(.19*wave+.58*toll,.39*wave-.67*chorus,.17*beat)}
        for i in range(6):
            a=2*pi*i/6
            key=f"petal{i}"
            reach=.22*sin(phase-a)+.51*abs(turn)+.48*chorus-.48*alert+.72*furl-.46*fall
            curl=.32*cos(phase-a)+.55*furl-.66*chorus+.24*toll
            # Each hinge rotates about the tangent of the bell at its base.
            pose[key]=(sin(a)*reach,.13*beat+.34*turn,-cos(a)*reach)
            pose[key+"_tip"]=(sin(a)*curl,.17*wave+.29*sway,-cos(a)*curl)
        for i in range(5):
            a=(i+.27)*2*pi/5
            key=f"ribbon{i}"
            swing=(.16*sin(phase+a)+.48*turn+.24*chorus+.12*forward)*quiet
            follow=(.24*sin(phase+a-.73)+.53*toll*cos(4*phase+a))*quiet
            pose[key]=(swing,.16*cos(phase+a),.21*cos(phase+a)*quiet)
            pose[key+"_end"]=(follow,.09*wave+.21*dizzy,-.37*swing)
            pose[key+"_bead"]=(.49*follow,.17*wave,.32*cos(phase+a-1.4)*quiet)
        rise=(.11 if name=="run" else .047)*beat*quiet
        rise+=.24*chorus+.14*alert+.13*toll-.108*max(fall,settle)
        return {self.index[k]:v for k,v in pose.items()},rise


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
    animal=ChoirLantern()
    export(animal,animal.groups,nacre,[("idle2",71),("stun",41),("alert",39),
                                       ("toll",60),("furl",58),("settle",49)],
           {0:{"crown":(4,18),"pearl":(5,10),"petal":(3,8),"ribbon":(3,6),"bead":(4,8)},
            1:{"petal":(3,6),"ribbon":(3,4),"bead":(3,5)},
            2:{"petal":(3,4),"ribbon":(2,3),"bead":(2,4)},
            3:{"crown":(3,7),"pearl":(3,5),"bead":(2,4),
               "petal":(2,4),"ribbon":(2,3)}},compact=True)
    chime_icon()
