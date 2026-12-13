"""The ferry nursery's little reedspoon, a wader with a dipped copper bill."""
from math import cos, pi, sin
from pathlib import Path
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/npc'))
from fauna import Animal, Creature, write_creature


class Reedspoon(Creature):
    def __init__(self):
        self.key = "reedspoon"
        self.animal = Animal(715,.93,1.05,(65,103,103),(224,205,161),"sift_reeds")
        self.rig,self.index,self.patches,self.legs = [],{},[],[]
        self.joint("root",None,(0,0,0))
        self.joint("trunk","root",(0,.43,-.025))
        self.lobe("trunk","back-plumage",(0,.45,-.02),(.153,.154,.278),2.2,20)
        self.joint("neck","trunk",(0,.47,.105))
        self.tube("neck","throat",[(0,.45,.045),(0,.53,.14),(0,.65,.13),(0,.76,.20)],
                  [(.112,.115),(.091,.094),(.055,.057),(.054,.058)],1.45,12)
        self.joint("skull","neck",(0,.755,.205))
        self.lobe("skull","face",(0,.772,.23),(.09,.095,.113),1.75,16)
        self.tube("skull","bill",[(0,.751,.29),(0,.744,.36),(0,.731,.455),(0,.71,.525),(0,.714,.566)],
                  [(.055,.028),(.030,.022),(.028,.017),(.067,.017),(.048,.012)],1.65,12)
        self.lobe("skull","spoon",(0,.715,.536),(.070,.017,.065),2.2,14)
        for side in (-1,1):
            self.lobe("skull","eye",(side*.077,.788,.28),(.018,.020,.022),1.3,8,1)
            wing = 'fold_'+str(side)
            self.joint(wing,"trunk",(side*.115,.49,.09))
            self.tube(wing,"feather",[(side*.098,.51,.12),(side*.148,.49,.015),
                                      (side*.142,.457,-.14),(side*.093,.455,-.337)],
                      [(.023,.048),(.048,.10),(.037,.082),(.006,.012)],1.5,12)
            leg = 'leg_'+str(side)
            self.limb(leg,[(side*.064,.40,-.018),(side*.073,.204,-.077),(side*.084,.032,.015)],.023,'shank')
            for spread in (-.039,.035):
                self.tube(leg+'_knee','toe',[(side*.084,.027,.005),(side*.086+spread*.5,.018,.065),
                                             (side*.086+spread,.013,.111)],[(.014,.011),(.011,.008),(.005,.004)],.69,8,1)
        self.point("skull","crest",(0,.839,.19),(0,.933,.106),.027,1.1)

    def motion(self, action, t, stance):
        if action != self.animal.special:
            pose,lift = super().motion(action,t,stance)
            sway = sin(2*pi*t)
            for side in (-1,1):
                pose[self.index['fold_'+str(side)]] = (.07*sway, side*.085*sway)
            return pose,lift
        pose,lift = super().motion('idle',t,stance)
        dip = sin(pi*t)**2
        pose[self.index['trunk']] = (.21*dip,0)
        pose[self.index['neck']] = (1.13*dip,.32*sin(2*pi*t)*dip)
        pose[self.index['skull']] = (.34*dip,-.46*sin(2*pi*t)*dip)
        for side in (-1,1):
            pose[self.index['fold_'+str(side)]] = (-.16*dip,side*.22*dip)
        return pose,lift-.055*dip


def plumage(animal,panel,s,t,rest,xyz,normal):
    x,y,z = np.moveaxis(xyz,-1,0)
    mat = panel.material
    if mat in ('face','throat'):
        base = np.zeros_like(xyz)+[210,198,162]
        crown = np.clip((y-.798)/.054,0,1)
        base += crown[...,None]*[-131,-82,-53]
        if mat == 'face':
            # Paint both orbital disks into the head as well as the raised lids;
            # the eyes should still read when the low-detail mesh drops a lid.
            eye = ((z-.260)/.031)**2 + ((y-.789)/.027)**2
            band = np.exp(-((y-.792)/.024)**2)*np.clip((z-.175)/.045,0,1)
            base += band[...,None]*[-35,-37,-31]
            base = np.where((eye<1.19)[...,None],[134,105,61],base)
            base = np.where((eye<.74)[...,None],[29,38,38],base)
            glint = ((z-.268)/.006)**2+((y-.798)/.005)**2
            base = np.where((glint<1)[...,None],[244,225,184],base)
    elif mat=='eye':
        base = np.zeros_like(xyz)+[35,38,35]
        point = (normal[...,1]>.55)&(normal[...,2]>.34)
        base[point] = [238,210,148]
    elif mat=='spoon':
        base = np.zeros_like(xyz)+[204,134,71]
    elif mat=='bill':
        tip = np.clip((z-.455)/.065,0,1)
        base = np.zeros_like(xyz)+[90,87,75]+tip[...,None]*[130,60,12]
    elif mat in ('shank','toe','foot','leg'):
        base = np.zeros_like(xyz)+[127,100,77]
    elif mat=='crest':
        base = np.zeros_like(xyz)+[218,173,92]
    else:
        vanes = np.maximum(0,np.cos(63*z+27*y-12*abs(x)))**3
        shoulder = np.exp(-((z-.03)/.09)**2) if mat=='feather' else 0
        base = np.zeros_like(xyz)+[65,103,103]+vanes[...,None]*[16,23,18]
        if mat=='feather':
            base += shoulder[...,None]*[32,31,17]
            bar = np.exp(-((z+.08+.42*(y-.46))/.022)**2)
            base += bar[...,None]*[104,81,37]
            base -= np.clip((-.13-z)/.18,0,1)[...,None]*[23,45,40]
    return base*(.87+.18*normal[...,1]+.08*normal[...,2])[...,None]


def icons():
    dest = ROOT/'package/ui/icons/reedspoon'
    dest.mkdir(parents=True,exist_ok=True)
    for name in ('speckled-egg','reedspoon-harness','sift-reeds'):
        tile = Image.new('RGBA',(128,128));d=ImageDraw.Draw(tile)
        d.rounded_rectangle((4,4,123,123),radius=14,fill='#253f42',outline='#a1a487',width=5)
        if name=='speckled-egg':
            d.polygon([(30,86),(34,60),(51,30),(66,20),(80,28),(95,56),(100,83),(91,99),(69,107),(44,102)],fill='#dfd3ad',outline='#908a74',width=4)
            for x,y,r in [(46,72,6),(72,39,3),(77,74,5),(60,86,4),(55,54,3),(87,86,3)]:
                d.ellipse((x-r,y-r,x+r,y+r),fill='#6e807a')
        elif name=='reedspoon-harness':
            d.line([(25,37),(51,76),(80,89),(101,47)],fill='#d0b382',width=12)
            d.arc((31,38,91,91),2,170,fill='#789895',width=9)
            d.polygon([(56,77),(73,71),(82,81),(74,96),(60,96),(54,89)],fill='#d9a36c',outline='#705444',width=3)
        else:
            d.line([(27,30),(53,51),(76,56),(97,51)],fill='#ddb383',width=10)
            d.ellipse((83,44,108,59),fill='#ce9661')
            for off in (0,13):
                d.arc((23,64+off,105,85+off),0,180,fill='#9dbbbc',width=5)
        tile.resize((32,32),Image.Resampling.LANCZOS).save(dest/(name+'.png'))


def piping():
    folder = ROOT/'package/sound/reedspoon'
    folder.mkdir(parents=True,exist_ok=True)
    for name,notes in [('reedy-pair',[(.025,985,.105),(.20,796,.17)]),
                       ('bill-call',[(.012,1138,.11),(.13,1287,.075),(.24,884,.14)])]:
        t = np.arange(22560)/48000
        call = np.zeros_like(t)
        for start,pitch,length in notes:
            age = np.clip(t-start,0,length)
            phase = 2*pi*pitch*(age-.12*age*age/length) + .12*np.sin(2*pi*31*age)
            taper = np.maximum(np.sin(pi*age/length),0)**1.5
            call += taper*(np.sin(phase)+.26*np.sin(2*phase)+.12*np.sin(3*phase))
        assert np.all(np.isfinite(call)) and np.max(np.abs(call)) > .5
        with wave.open(str(folder/(name+'.wav')),'wb') as out:
            out.setparams((1,2,48000,0,'NONE','not compressed'))
            out.writeframes(np.int16(np.rint(16100*call/max(abs(call)))).astype('<i2').tobytes())


if __name__=='__main__':
    write_creature(Reedspoon(),plumage,far_minimums={'back-plumage':(2,5),'bill':(2,4)})
    icons()
    piping()
