"""The ferry nursery's little reedspoon, a wader with a dipped copper bill."""
from math import acos, atan2, cos, hypot, pi, sin
from pathlib import Path
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/npc'))
from fauna import Animal, Creature
from articulation import export


class Reedspoon(Creature):
    def __init__(self):
        self.key = "reedspoon"
        self.animal = Animal(776,.93,1.05,(65,103,103),(224,205,161),"sift_reeds")
        self.rig,self.index,self.patches = [],{},[]
        self.joint("root",None,(0,0,0))
        self.joint("trunk","root",(0,.40,-.018))
        self.lobe("trunk","back-plumage",(0,.45,-.02),(.153,.154,.278),2.2,20)
        self.joint("neck","trunk",(0,.47,.105))
        self.joint("nape","neck",(0,.625,.127))
        self.tube("neck","throat",[(0,.45,.045),(0,.53,.14),(0,.625,.127),(0,.705,.152),(0,.76,.20)],
                  [(.112,.115),(.091,.094),(.055,.057),(.047,.052),(.054,.058)],1.6,12)
        self.patches[-1].skin=lambda y: ((2,3),np.clip((y-.566)/.119,0,1))
        self.joint("skull","nape",(0,.755,.205))
        self.lobe("skull","face",(0,.772,.23),(.09,.095,.113),1.75,16)
        self.tube("skull","bill",[(0,.755,.29),(0,.75,.36),(0,.736,.455),(0,.718,.528),(0,.723,.578)],
                  [(.055,.024),(.030,.017),(.028,.014),(.074,.015),(.038,.008)],1.65,12)
        self.joint("mandible","skull",(0,.741,.294))
        self.tube("mandible","spoon",[(0,.736,.29),(0,.722,.433),(0,.698,.53),(0,.706,.577)],
                  [(.044,.014),(.024,.01),(.067,.011),(.034,.009)],1.1,10,2)
        for side in (-1,1):
            self.lobe("skull","eye",(side*.077,.788,.28),(.018,.020,.022),1.3,8,1)
            crest=f"crest_{side}"
            origin=(side*.018,.832,.215)
            self.joint(crest,"skull",origin)
            self.point(crest,"crest",origin,(side*.056,.94,.086),.025,1.12)
            self.patches[-1].limit=2
        self.joint("tail","trunk",(0,.45,-.19))
        self.tube("tail","fan",[(0,.469,-.19),(0,.472,-.29),(0,.49,-.39)],
                  [(.105,.044),(.115,.033),(.064,.008)],1.1,10,2)
        for side in (-1,1):
            fold,tip,cover=(f"{part}_{side}" for part in ("fold","tip","cover"))
            self.joint(fold,"trunk",(side*.115,.49,.09))
            self.joint(tip,fold,(side*.142,.46,-.118))
            self.joint(cover,fold,(side*.134,.5,.037))
            self.tube(fold,"feather",[(side*.098,.51,.12),(side*.148,.49,.015),
                                      (side*.142,.457,-.117),(side*.132,.47,-.229),(side*.093,.455,-.35)],
                      [(.023,.048),(.048,.10),(.037,.082),(.028,.044),(.006,.012)],1.5,12)
            self.patches[-1].skin=lambda y,i=self.index[fold]: ((i,i+1),np.clip((1-y)/2,0,1))
            # Store the longitudinal position for feather blending.
            wing=self.patches[-1]
            wing.rest=wing.xyz.copy()
            wing.rest[...,1]=np.arange(2,-3,-1)[:,None]
            self.tube(cover,"covert",[(side*.135,.512,.063),(side*.18,.535,-.046),
                                      (side*.162,.495,-.216)],[(.041,.039),(.031,.065),(.009,.014)],1.2,10,2)
        for side in (-1,1):
            x=side*.077
            leg=f"leg_{side}"
            hip,knee,ankle=(x,.40,-.018),(x,.204,-.077),(x,.032,.015)
            self.joint(leg,"root",hip)
            self.joint(leg+"_knee",leg,knee)
            self.joint(leg+"_foot",leg+"_knee",ankle)
            self.tube(leg,"shank",[hip,(x,.31,-.045),knee,(x,.13,-.037),ankle],
                      [(.032,.033),(.025,.023),(.018,.018),(.012,.012),(.013,.012)],1.24,10)
            self.patches[-1].skin=lambda y,i=self.index[leg]: ((i,i+1),np.clip((.294-y)/.18,0,1))
            for toe in (-1,1):
                key=f"{leg}_toe_{toe}"
                self.joint(key,leg+"_foot",ankle)
                self.tube(key,"toe",[ankle,(x+toe*.021,.018,.067),(x+toe*.044,.013,.13)],
                          [(.017,.014),(.013,.009),(.006,.005)],1,8,3 if toe<0 else 1)
                self.patches[-1].ends=(False,True)
        slots={"upper":["back-plumage","throat","fan"],"head":["face","crest","eye","bill","spoon"],
               "hands":["feather","covert"],"feet":["shank","toe"]}
        self.groups={k:[p for p in self.patches if p.material in mats] for k,mats in slots.items()}

    def motion(self, action, t, name):
        wave=sin(2*pi*t)
        accent=sin(pi*t)**2
        steps=name in ("walk","run")
        run=name=="run"
        impact=sin(pi*t**1.25)**6 if name in ("attack","attack2") else 0
        sift=accent if name=="sift_reeds" else 0
        preen=accent if name=="preen" else 0
        alert=accent if name=="alert" else 0
        call=accent if name=="call" else 0
        hit=accent if name=="hit" else 0
        dizzy=accent if name=="stun" else 0
        shake=accent*sin(10*pi*t) if name=="shake" else 0
        fall=(1-cos(pi*t))/2 if name=="die" else 0
        scan=accent if name=="idle2" else 0
        turn=wave*(.12+.60*scan+.38*sift+.29*dizzy)+1.8*preen+.74*shake
        if name=="attack2":
            turn+=1.26*wave*accent
        drop=.224*fall+.082*dizzy+.084*sift+.048*impact+.035*hit
        bounce=-.016+(.014 if run else .008)*cos(4*pi*t) if steps else .005*wave
        lift=bounce-drop
        lean=.1*steps+.17*run+.32*sift+.27*impact-.19*hit+.41*fall
        pose={
            "trunk":(lean+.028*wave,turn*.08),
            "neck":(.607*sift+.54*impact-.29*hit+.36*dizzy+.18*fall-.22*alert,turn*.46),
            "nape":(.35*sift+.13*fall+.23*preen+.043*wave-.29*call,turn*.32),
            "skull":(.14*sift+.32*impact-.24*call+.48*preen+.21*dizzy-.19*run-.054*wave,turn*.25,.19*shake),
            "mandible":(.025*accent+.27*impact+.14*sift+.31*call*(.7-.3*cos(8*pi*t)),0),
            "tail":(-.072*wave+.29*impact+.15*shake+.21*run,-.27*turn),
        }
        for side in (-1,1):
            spread=.42*run+.79*impact+.24*sift+.41*hit+.27*fall+.17*shake
            if side==1:
                spread+=.61*preen
            pose[f"fold_{side}"]=(.05*wave+.45*spread,-side*(spread+.03*wave))
            pose[f"tip_{side}"]=(-.06*wave-.32*spread,-side*(.052*wave+.44*spread))
            pose[f"cover_{side}"]=(.08*wave+.22*spread,side*(.052*wave+.21*shake))
            pose[f"crest_{side}"]=(-.10*wave+.47*alert-.37*fall-.29*shake,side*(.14*wave+.24*call))
            # Solve the two bones to a reversing foot path. Only the
            # returning foot lifts, and the ankle cancels the shank pitch.
            reach=side*(.119 if run else .074)*wave if steps else 0
            swing=max(0,side*cos(2*pi*t))**2 if steps else 0
            rise=(.107 if run else .062)*swing
            down=.368+lift-rise
            forward=.033+reach
            a,b=hypot(.196,.059),hypot(.172,.092)
            length=hypot(down,forward)
            angle=atan2(-forward,down)
            def bend(u,v):
                return acos(min(1,max(-1,(length*length+u*u-v*v)/(2*length*u))))
            thigh=angle+bend(a,b)-atan2(.059,.196)
            shin=angle-bend(b,a)+atan2(.092,.172)
            leg=f"leg_{side}"
            pose[leg]=(thigh,0)
            pose[leg+"_knee"]=(shin-thigh,0)
            pose[leg+"_foot"]=(-shin+.21*swing,.07*side*fall)
            for toe in (-1,1):
                pose[f"{leg}_toe_{toe}"]=(-.19*swing,toe*(-.21*swing+.12*sift+.04*wave))
        return {self.index[bone]:rotation for bone,rotation in pose.items()},lift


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
    elif mat=='covert':
        line=np.cos(92*z+47*y+5*np.sin(28*z))
        base=np.zeros_like(xyz)+[61,123,115]+np.maximum(line,0)[...,None]**4*[27,37,22]
        base[z<-.13]=[217,169,88]
    elif mat=='fan':
        base=np.zeros_like(xyz)+[38,72,77]
        base[z<-.336]=[166,134,84]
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
    bird=Reedspoon()
    # Preserve the curve at the elbow and the widened end of the bill.
    # Keep the crest and both eyes while retaining the bent legs and splayed feet.
    for patch in bird.patches:
        if patch.material in ("eye","crest"):
            patch.limit=3
        if patch.material=="shank":
            patch.compact_root=True
            patch.taper_from=3
        if patch.material in ("throat","feather","bill","crest"):
            patch.compact_root=patch.compact_tip=True
            patch.taper_from=2
    export(bird,bird.groups,plumage,[("idle2",66),("stun",41),("alert",32),
                                      ("call",47),("preen",65),("shake",31)],
           {0:{"eye":(2,5),"face":(4,8),"throat":(4,6),"bill":(4,6),"spoon":(3,5),
               "shank":(4,4),"toe":(2,3),"feather":(4,5),"back-plumage":(5,9)},
            1:{"face":(4,6),"eye":(2,4),"back-plumage":(4,8),"covert":(2,3),"spoon":(2,3),
               "fan":(2,3),"toe":(2,3),"crest":(2,3),"throat":(3,4),"bill":(4,4),"shank":(4,3),"feather":(3,4)},
            2:{"face":(4,6),"back-plumage":(4,7),"bill":(4,4),"shank":(2,3),"eye":(2,4),
               "throat":(4,4),"feather":(4,4),"crest":(2,3)},
            3:{"back-plumage":(4,5),"face":(3,6),"bill":(4,3),"shank":(2,3),"toe":(1,3),
               "throat":(3,3),"feather":(3,3),"eye":(2,3),"crest":(2,3)}},compact=True,compact_from=2)
    icons()
    piping()
