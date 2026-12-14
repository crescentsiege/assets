"""A folding-neck ash heron and a glass-crested outlet drake."""
from pathlib import Path
from math import pi,sin,cos
import numpy as np,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src/chalkbank'))
from life import worker,fixed
from fauna import Animal,Creature
from articulation import export
from stride import Runner
from sculpt import hinge


class Heron(Creature):
    """An S-shaped neck opens from below as the head reaches for the water."""
    def __init__(self):
        self.key='silt-heron'
        self.animal=Animal(1718,1.80,1.63,(157,168,153),(170,172,112),'fold_jab')
        self.rig=[];self.index={};self.patches=[]
        self.joint("root",None,(0,0,0))
        self.joint("trunk","root",(0,.91,-.04))
        self.lobe('trunk','body',(0,.96,0),(.22,.27,.41),2,20)
        self.joint('neck','trunk',(0,1.08,.28))
        self.joint('crook','neck',(0,1.23,.42))
        self.joint('nape','crook',(0,1.443,.27))
        self.tube('neck','plume',[(0,1.04,.19),(0,1.137,.352),(0,1.23,.42),(0,1.322,.351),
                                   (0,1.394,.27),(0,1.519,.29),(0,1.61,.44)],
                  [(.145,.15),(.12,.13),(.105,.115),(.094,.098),(.091,.09),(.08,.08),(.078,.08)],2.5)
        neck=self.patches[-1]
        neck.rest=neck.xyz.copy()
        neck.rest[...,1]=np.arange(7)[:,None]
        def bend(row):
            j=self.index["neck"]+int(row>3)
            return (j,j+1),(0,0,.5,1,.37,.93,1)[round(row)]
        neck.skin=bend
        self.joint('skull','nape',(0,1.59,.40))
        self.lobe('skull','face',(0,1.62,.46),(.108,.102,.155),1.7)
        self.tube('skull','bill',[(0,1.622,.54),(0,1.615,.77),(0,1.59,1.0)],
                  [(.079,.046),(.053,.032),(.006,.007)],2)
        self.joint("jaw","skull",(0,1.581,.54))
        self.tube("jaw","bill",[(0,1.573,.54),(0,1.577,.77),(0,1.586,.986)],
                  [(.064,.026),(.047,.019),(.005,.004)],1.54,12,2)
        for side in (-1,1):
            self.lobe('skull','eye',(side*.081,1.65,.53),(.041,.035,.038),1.79,14,2)
            plume=f"tuft_{side}"
            base=(side*.044,1.678,.462)
            self.joint(plume,"skull",base)
            self.point(plume,"tuft",base,(side*.063,1.738,.13),.042,1.17)
            self.patches[-1].limit=2
        self.groups={"upper":self.patches[:2],"head":self.patches[2:],"hands":[],"feet":[]}
        self.joint("tail","trunk",(0,.98,-.239))
        self.tube("tail","flight",[(0,.962,-.239),(0,.924,-.42),(0,.853,-.604)],
                  [(.117,.098),(.153,.064),(.108,.014)],1.5,14,2)
        self.groups["upper"].append(self.patches[-1])
        for side in (-1,1):
            root=f"fold_{side}"
            self.joint(root,"trunk",(side*.13,1.079,.15))
            self.joint(root+"_tip",root,(side*.174,.97,-.33))
            self.joint(root+"_fan",root,(side*.176,1.08,.06))
            self.tube(root,"flight",[(side*.13,1.11,.18),(side*.19,1.08,-.05),(side*.17,.97,-.33),
                                     (side*.15,.94,-.447),(side*.10,.91,-.58)],
                      [(.091,.096),(.13,.18),(.12,.14),(.083,.094),(.014,.026)],2.0)
            wing=self.patches[-1]
            wing.rest=wing.xyz.copy()
            wing.rest[...,1]=-wing.xyz[...,2]
            wing.skin=hinge(self.index[root],self.index[root+"_tip"],.33,.12)
            for j in range(3):
                x=side*(.241+.012*j)
                self.tube(root+"_fan","cover",[(side*.162,1.08,.113),(x,1.154-.069*j,-.096),
                                               (x*.87,1.11-.095*j,-.368-.071*j)],
                          [(.073,.053),(.079,.061),(.021,.007)],1.12,12,2 if j==1 else 1)
            self.groups["hands"].extend(self.patches[-4:])
        self.legs={}
        for side in (-1,1):
            hip,knee,pad=(side*.11,.91,-.04),(side*.13,.49,-.13),(side*.16,.055,.05)
            leg=f"leg_{side}"
            self.legs[leg]=(side,hip,knee,pad)
            self.joint(leg,"root",hip)
            self.joint(leg+"_knee",leg,knee)
            self.joint(leg+"_pad",leg+"_knee",pad)
            self.tube(leg,"shank",[hip,np.mean([hip,knee],0),knee,np.mean([knee,pad],0),pad],
                      [(.056,.056),(.04,.043),(.042,.038),(.026,.027),(.022,.023)],1.34)
            self.patches[-1].skin=hinge(self.index[leg+"_knee"],self.index[leg],.49,.164)
            self.patches[-1].ends=(True,True)
            for j in (-1,0,1):
                key=f"{leg}_toe_{j}"
                self.joint(key,leg+"_pad",pad)
                self.tube(key,"toe",[pad,(side*.16+j*.037,.025,.14),(side*.16+j*.09,.016,.26-abs(j)*.05)],
                          [(.025,.019),(.017,.016),(.008,.009)],1.06,10,3)
                self.patches[-1].ends=(False,True)
            self.groups["feet"].extend(self.patches[-4:])

    def motion(self,action,t,name):
        p=sin(pi*t)**2
        wave=sin(2*pi*t)
        walk=name=="walk"
        run=name=="run"
        fall=t*t*(3-2*t) if name=="die" else 0
        jab=sin(pi*t**1.25)**6 if name=="fold_jab" else 0
        reach=sin(pi*t**1.28)**5 if name in ("attack","attack2") else 0
        voice=p if name=="call" else 0
        preen=p if name=="preen" else 0
        turn=wave*(.16+(.54*p if name=="idle2" else 0))+1.81*preen
        if name=="attack2":
            turn+=1.73*p*wave
        shake=sin(12*pi*t)*p if name=="shake" else 0
        hit=p if name=="hit" else 0
        stunned=p if name=="stun" else 0
        watch=p if name=="alert" else 0
        lean=.22*run+.11*walk+.34*jab+.17*reach-.23*hit+.46*fall
        dy=-.021+.014*cos(4*pi*t) if walk or run else .009*wave
        dy-=.365*fall+.12*jab+.17*stunned+.06*hit+.08*reach
        pose={
            "trunk":(lean+.036*wave,.09*turn),
            "neck":(.34*jab+.36*reach-.46*preen+.44*fall+.27*stunned,.29*turn),
            "crook":(1.06*jab+.73*reach+.24*watch+.36*preen+.26*fall,.38*turn),
            "nape":(-.62*jab-.43*reach-.28*watch-.25*voice+.06*wave,.19*turn),
            "skull":(.49*jab-.41*reach-.33*voice+.48*preen-.19*run-.09*wave+.23*stunned,
                     .1*turn+.31*shake,.24*shake),
            "jaw":(.14*reach+.05*jab+.24*voice*(.7-.3*cos(8*pi*t))+.018*p,0),
            "tail":(-.11*wave+.19*reach+.17*shake,-.16*turn)}
        for leg,(side,hip,knee,pad) in self.legs.items():
            spread=.36*run+.78*reach+.36*jab+.63*hit+.25*fall+.12*shake
            if side==1:
                spread+=.58*preen
            fold=f"fold_{side}"
            pose[fold]=(.056*wave+.31*spread,-side*(spread+.047*wave))
            pose[fold+"_tip"]=(-.15*wave-.37*spread,-side*(.09*wave+.46*spread))
            pose[fold+"_fan"]=(.11*wave+.19*spread,side*(.066*wave+.27*shake))
            pose[f"tuft_{side}"]=(-.17*wave+.56*watch-.18*fall-.31*shake,side*(.12*wave+.21*voice))
            stride=side*(.273 if run else .171)*wave if walk or run else 0
            swing=max(0,side*cos(2*pi*t))**2 if walk or run else 0
            lift=(.223 if run else .154)*swing
            thigh,shin=Runner.solve(hip,knee,pad,lift-dy,stride)
            pose[leg]=(thigh,0)
            pose[leg+"_knee"]=(shin,0)
            pose[leg+"_pad"]=(-thigh-shin+.36*swing,.017*side*fall)
            for j in (-1,0,1):
                pose[f"{leg}_toe_{j}"]=(-.23*swing+.019*j*wave,j*(-.21*swing+.11*jab+.043*wave))
        return {self.index[k]:v for k,v in pose.items()},dy


class Outlet(Runner):
    fall_depth=.274

    def __init__(self):
        self.key='outlet-drake'
        self.animal=Animal(2912,1.83,3.1,(70,111,107),(170,172,112),'crest_spray')
        self.rig=[];self.index={};self.patches=[]
        self.h=.69
        self.joint("root",None,(0,0,0))
        self.joint("trunk","root",(0,.69,0))
        self.joint("neck","trunk",(0,.81,.28))
        self.joint("skull","neck",(0,.98,.96))
        self.lobe('trunk','body',(0,.69,0),(.49,.42,.95),2.4,24)
        self.tube('neck','scales',[(0,.77,.36),(0,.92,.63),(0,.99,.96)],
                  [(.35,.31),(.27,.24),(.23,.21)],1.7)
        self.lobe('skull','face',(0,.99,.99),(.28,.23,.33),1.6)
        self.tube('skull','snout',[(0,.98,1.04),(0,.95,1.27),(0,.92,1.48)],
                  [(.25,.15),(.20,.13),(.11,.087)],1.8)
        self.joint("jaw","skull",(0,.878,1.06))
        self.tube("jaw","jaw",[(0,.86,1.05),(0,.802,1.278),(0,.829,1.482)],
                  [(.204,.11),(.176,.064),(.098,.042)],1.45,14,3)
        for side in (-1,1):
            brow=f"ear_{side}"
            self.joint(brow,"skull",(side*.18,1.12,1.13))
            self.lobe(brow,'brow',(side*.18,1.12,1.13),(.13,.09,.16),limit=3)
            self.lobe('skull','eye',(side*.216,1.087,1.21),(.061,.052,.068),limit=3)
            self.patches[-1].limit=3  # Retain both eyes above the rounded jaw.
            self.point(brow,"glass",(side*.16,1.12,.998),(side*.32,1.21,.652),.069)
            self.patches[-1].limit=2
        self.groups={"upper":self.patches[:2],"head":self.patches[2:],"lower":[],"hands":[],"feet":[]}
        # Only the three front spines follow the neck. The rest are anchored
        # into the back and open in a wave behind them.
        for j in range(7):
            z=.88-j*.19
            h=.55-.041*j
            key=f"crest_{j}"
            self.joint(key,"neck" if j<3 else "trunk",(0,1.01,z))
            self.tube(key,'glass',[(0,1.01,z),(.015,1.16+h*.5,z-.10),(0,1.25+h,z-.32)],
                      [(.11,.112),(.054,.069),(.009,.009)],2,10,3)
            self.groups["upper"].append(self.patches[-1])
        line=[(0,.66,-.66),(0,.591,-.903),(0,.52,-1.11),(.061,.47,-1.29),
              (.15,.46,-1.48),(.263,.482,-1.67),(.38,.53,-1.81)]
        for i in range(3):
            self.joint(f"brush_{i}","trunk" if i==0 else f"brush_{i-1}",line[2*i])
        self.tube("brush_0","tail",line,[(.30,.23),(.257,.181),(.21,.14),(.15,.118),
                                        (.10,.08),(.063,.045),(.018,.016)],1.6)
        tail=self.patches[-1]
        tail.rest=tail.xyz.copy()
        tail.rest[...,1]=np.arange(7)[:,None]
        def weights(v):
            j=self.index["brush_0"]+int(v>3)
            return (j,j+1),(0,0,.5,1,.5,1,1)[round(v)]
        tail.skin=weights
        self.groups["lower"].append(tail)
        self.legs_and_paws(.596,.48,self.h,.137,.081)

    def motion(self,action,t,name):
        wave=sin(2*pi*t)
        p=sin(pi*t)**2
        special=name=="crest_spray"
        pose,dy=super().motion(action,t,"idle" if special or name=="sniff" else name)
        if special:
            pose[self.index["neck"]]=(-.37*p,.55*wave*p)
            pose[self.index["skull"]]=(.26*p,.46*wave*p)
            pose[self.index["jaw"]]=(.59*p,0)
        if name=="sniff":
            pose[self.index["neck"]]=(.52*p,.29*wave)
        for j in range(7):
            ripple=sin(2*pi*t-.54*j)
            pose[self.index[f"crest_{j}"]]=(.087*ripple+(.51*p if special else 0),0,.21*p*ripple)
        for j in range(3):
            pose[self.index[f"brush_{j}"]]=(.094*wave,.38*sin(2*pi*t-.75*j))
        return pose,dy


def finish(a,p,s,t,rest,xyz,n):
    col=np.array(a.hide);v=.83+.23*n[...,1]+.11*n[...,2]
    if p.material=='glass':col=np.array([114,175,164]);v+=.34*(abs(np.cos(s*10*pi))**10)+.16*t
    elif p.material=='eye':col=np.array([221,171,78])*(1-.92*np.exp(-((s-.5)/.11)**2))[...,None]
    elif p.material in ('bill','shank','toe'):col=np.array([137,110,69]);v+=.06*np.cos(t*55)
    elif p.material in ('tuft','cover'):
        col=np.array([45,65,70])+(np.array([91,107,111])*t[...,None])
        v+=.11*np.cos(52*s+3*t)
        v-=.36*(t>.78)
    elif p.material=='jaw':col=np.array([57,81,79])
    elif a.special=='fold_jab':
        col=np.array([102,121,122] if p.material=='flight' else [170,179,163]);v+=.13*np.cos((s*11+.35*t)*2*pi)*(.5+.5*t)
    else:
        u=(s*19+.5*(np.floor(t*12)%2))%1;h=t*12%1
        v+=.13*np.exp(-((h-.23)/.13)**2)-.13*np.exp(-((h-.86)/.09)**2)-.08*np.exp(-(np.minimum(u,1-u)/.08)**2)
    return col*v[...,None]
from crew import dress,paint as coat_paint
if __name__=='__main__':
    bird=Heron()
    # The bill, swept crown and trailing wings taper into the body.
    # Keep both wing joints and the tail through the far switch.
    for patch in bird.patches:
        if patch.material in ("eye","tuft","flight","bill"):
            patch.limit=3
            if patch.material!="eye":
                patch.compact_root=patch.compact_tip=True
                patch.taper_from=3
    export(bird,bird.groups,finish,[("idle2",63),("stun",45),("alert",36),
                                     ("call",54),("preen",65),("shake",34)],
           {0:{"face":(5,9),"eye":(3,6),"plume":(6,9),"shank":(4,6),"toe":(2,4),
               "flight":(4,7),"cover":(2,5),"body":(6,12)},
            1:{"plume":(6,6),"eye":(2,4),"shank":(4,4),"flight":(4,5)},
            2:{"body":(5,8),"face":(3,5),"plume":(5,5),"shank":(3,3),"toe":(2,4),
               "eye":(2,4),"bill":(2,4),"flight":(3,5),"cover":(2,3),"tuft":(2,3)},
            3:{"toe":(2,4),"body":(4,7),"face":(3,6),"plume":(5,4),"flight":(4,5),
               "shank":(2,3),"eye":(2,3),"bill":(2,3),"tuft":(2,3)}},compact=True)
    drake=Outlet()
    export(drake,drake.groups,finish,[("idle2",71),("stun",39),("alert",35),
                                       ("call",55),("sniff",54),("shake",38)],
           {0:{"body":(7,14),"snout":(2,10),"glass":(2,8),"eye":(4,8),
               "foreleg":(5,7),"haunch":(5,7),"tail":(6,8),"paw":(3,6)},
            1:{"eye":(4,7),"brow":(3,5),"foreleg":(4,5),"haunch":(4,5),"tail":(5,5)},
            # Retain the seven distinct hinges along the back. The eye
            # and lower jaw stay visible between crest and muzzle.
            2:{"body":(6,10),"scales":(2,7),"face":(4,8),"snout":(2,7),"jaw":(2,6),
               "eye":(3,5),"brow":(3,4),"glass":(2,5),"foreleg":(4,5),"haunch":(4,5),
               "tail":(5,6),"paw":(3,4)},
            3:{"body":(5,8),"scales":(2,5),"face":(4,6),"snout":(2,5),"jaw":(2,4),
               "eye":(3,3),"brow":(2,4),"glass":(2,4),"foreleg":(3,4),"haunch":(3,4),
               "tail":(4,5),"paw":(3,4)}},compact=True)
    worker('wire-reader','quest-giver',cloth=(100,127,128),accessory=dress,material_painter=coat_paint)
    worker('outlet-smith','smith',cloth=(147,123,90),accessory=dress,material_painter=coat_paint)
