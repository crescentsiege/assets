"""Fanfoot skaters sift the shallow salt benches with a plated rake-shaped snout."""
from math import pi, sin
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/npc'))
from fauna import Animal, Creature, paint, write_creature


class Fanfoot(Creature):
    def __init__(self):
        self.key = 'fanfoot-skater'
        self.animal = Animal(1730, 1.12, 2.27, (109,102,99), (196,166,134), 'heel_sweep')
        self.rig, self.index, self.patches, self.legs = [], {}, [], []
        self.joint('root',None,(0,0,0))
        self.joint('trunk','root',(0,.61,0))
        self.joint('neck','trunk',(0,.64,.33))
        self.joint('skull','neck',(0,.62,.56))
        self.lobe('trunk','mantle',(0,.63,-.06),(.255,.205,.52),2.1,20)
        self.tube('neck','mantle',[(0,.62,.19),(0,.67,.37),(0,.60,.57)],
                  [(.19,.15),(.153,.13),(.12,.095)],1.6)
        self.lobe('skull','head',(0,.62,.59),(.185,.145,.20),1.8,16)
        self.tube('skull','rake',[(0,.59,.68),(0,.55,.82),(0,.52,.90)],
                  [(.13,.08),(.195,.058),(.17,.027)],1.9,16)
        for tooth in (-3,-1,1,3):
            x = tooth*.042
            self.point('skull','rake',(x,.524,.872),(x,.493,.978-.009*abs(tooth)),.030)
        self.joint('tail','trunk',(0,.60,-.41))
        self.joint('tail_tip','tail',(0,.56,-.75))
        self.tube('tail','tail-hide',[(0,.61,-.39),(0,.56,-.57),(0,.56,-.76)],
                  [(.15,.12),(.13,.09),(.079,.067)],1.5)
        self.tube('tail_tip','vane',[(0,.56,-.74),(0,.60,-.89),(0,.70,-1.09)],
                  [(.071,.068),(.145,.046),(.027,.018)],1.5)
        for sign in (-1,1):
            self.lobe('skull','socket',(sign*.145,.68,.65),(.066,.058,.066),limit=2)
            self.lobe('skull','eye',(sign*.174,.692,.67),(.049,.047,.043),limit=2)
            self.joint(f'sail_{sign}','trunk',(sign*.14,.72,-.14))
            # A pair of collapsible sail lobes leaves a clear notch down the back.
            self.tube(f'sail_{sign}','sail',
                      [(sign*.16,.68,-.06),(sign*.23,.79,-.12),(sign*.29,.97,-.19),(sign*.34,1.07,-.24)],
                      [(.042,.28),(.058,.28),(.045,.17),(.012,.042)],1.7,12)
            for fore,z in ((True,.28),(False,-.32)):
                name=('arm' if fore else 'leg')+str(sign)
                foot=(sign*(.39 if fore else .44),.11,z+(.10 if fore else -.04))
                self.limb(name, [(sign*.17,.57,z),(sign*.39,.32,z-.08),foot], .063 if fore else .082)
                knee=name+'_knee'
                x,y,z0=foot
                self.lobe(knee,'pad',(x,.088,z0+.045),(.126,.051,.153),1.25,12)
                for toe in (-1,0,1):
                    self.tube(knee,'web',[(x+toe*.045,.09,z0+.09),(x+toe*.085,.074,z0+.17),
                                         (x+toe*.12,.060,z0+.24-abs(toe)*.034)],
                              [(.035,.029),(.045,.022),(.009,.011)],1,8,2)

    def motion(self, action, t, stance):
        pose, rise = super().motion('idle' if action == 'heel_sweep' else action,t,stance)
        sweep = sin(pi*t)**2 if action=='heel_sweep' else 0
        for side in (-1,1):
            pose[self.index[f'sail_{side}']] = (.06*sin(2*pi*t),side*(.10+.43*sweep))
        if sweep:
            pose[self.index['trunk']] = (.17*sweep,-.57*sweep)
            pose[self.index['leg1']] = (-.67*sweep,.72*sweep)
            pose[self.index['tail']] = (.12*sweep,.77*sweep)
        return pose,rise


def stripes(animal, patch, s, t, rest, xyz, normal):
    if patch.material not in ('mantle','head','rake','sail','tail-hide','vane','pad','web'):
        return paint(animal,patch,s,t,rest,xyz,normal)
    x,y,z = np.moveaxis(xyz,-1,0)
    base = np.zeros_like(xyz) + [119, 123, 128]
    if patch.material in ('sail','vane'):
        base[:] = [122, 77, 61]
        ridge = np.exp(-((np.sin(31*z+12*y))/.25)**2)
        base += ridge[...,None]*[96,89,64]
        margin = np.clip((y-.87)*7,0,1)
        base += margin[...,None]*[28,35,21]
        base += np.clip((y-.78)*3.6,0,1)[...,None]*[21,15,12]
    elif patch.material in ('pad','web','rake'):
        base[:] = [177,139,103]
        base += (.5+.5*np.cos(x*60))[:,:,None]*[24,18,14]
    else:
        band = np.exp(-((np.cos(z*14+abs(x)*4))/.31)**2)
        base -= band[...,None]*[43,40,32]
        shoulder = np.clip((y-.56)*4,0,1) * np.clip((z+.62)*2,0,1)
        base += shoulder[...,None]*[-23,10,2]
        base += np.clip((.63-y)*8,0,1)[...,None]*[51,43,29]
    return base*(.90+.18*normal[...,1]+.10*normal[...,2])[...,None]


def comb_icon():
    tile=Image.new('RGBA',(128,128));d=ImageDraw.Draw(tile)
    d.rounded_rectangle((4,4,123,123),radius=14,fill='#343b40',outline='#bcab87',width=5)
    d.polygon([(24,90),(46,48),(66,31),(86,26),(103,33),(75,57),(50,100),(31,105)],
              fill='#c9ac83',outline='#4f453d',width=4)
    for i in range(5):
        x,y=48+i*9,66-i*7
        d.polygon([(x,y),(x+12,y-6),(x+20,y+10),(x+17,y+18)],
                  fill='#ded2ae',outline='#816e56',width=2)
    d.line([(29,95),(53,52),(79,34)],fill='#f4dfbe',width=4)
    tile.resize((32,32),Image.Resampling.LANCZOS).save(ROOT/'package/ui/hushsalt/rake-comb.png')


if __name__=='__main__':
    write_creature(Fanfoot(),stripes,far_minimums={'mantle':(3,5),'head':(2,4),'sail':(2,4)})
    comb_icon()
