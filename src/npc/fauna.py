"""Bellwater wildlife. Articulated sections, patterned hides and species-specific displays."""
from dataclasses import dataclass
from math import pi, sin, cos
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"chr/starter"))
from tailor import Glb, PACKAGE, assemble, bake, hierarchy, layout, resolutions, skin, write_motion, write_part
from assetlib import lod_thresholds
from surfaces import Patch,unit
from sculpt import fixed

@dataclass(frozen=True)
class Animal:
    budget:int
    height:float
    span:float
    hide:tuple
    trim:tuple
    special:str

# Bind the moth at its ordinary flight height so the folded wings and
# antennae fit below the name plate even between wingbeats.
HOVER = .41

ANIMALS={
    "reed-skipper":Animal(560,.48,.85,(91,123,69),(200,174,84),"bank_leap"),
    "waxwing-moth":Animal(768,.65,1.13,(55,44,61),(236,218,158),"dust_veil"),
    "bramble-vixen":Animal(1180,.92,1.51,(160,77,45),(224,179,121),"feint"),
    "slateback-boar":Animal(1620,1.06,1.63,(90,78,69),(140,139,131),"shoulder_rush"),
    "bellcap-crawler":Animal(1440,.74,1.53,(81,88,68),(179,122,78),"shell_brace"),
    "scree-ram":Animal(1980,1.46,1.78,(125,112,91),(205,185,147),"ridge_charge"),
    "hollow-warden":Animal(2450,2.48,1.80,(106,112,100),(212,160,84),"slab_fall"),
    "pool-drake":Animal(2700,1.36,2.90,(53,106,103),(180,158,93),"ripple_breath"),
}

class Creature:
    def __init__(self,key):
        self.key=key
        self.animal=ANIMALS[key]
        self.rig=[]
        self.patches=[]
        self.index={}
        self.legs=[]
        self.joint("root",None,(0,0,0))

    def joint(self,name,parent,position):
        self.index[name]=len(self.rig)
        self.rig.append((name,self.index[parent] if parent else None,tuple(position)))

    def tube(self,joint,mat,points,radii,detail=1,facets=16,limit=3):
        axis=np.asarray(points,dtype=float)
        tangent=unit(np.gradient(axis,axis=0))
        ref=np.array((0.,0.,1.)) if mat=="wing" else np.eye(3)[np.argmin(np.max(np.abs(tangent),axis=0))]
        u=unit(ref-tangent*(tangent@ref)[:,None])
        v=np.cross(u,tangent)
        a=np.linspace(-pi,pi,facets+1)
        radii=np.array(radii)
        shape=axis[:,None,:]+u[:,None,:]*(radii[:,0,None]*np.sin(a))[...,None]+v[:,None,:]*(radii[:,1,None]*np.cos(a))[...,None]
        small=self.animal.budget<=800
        if mat in {"bristle","nostril","claw"}:limit=min(1,limit)
        if mat in {"foot","eye","cheek"}:
            limit=min(limit,1 if small else 2)
        if small and mat in {"ruff","snout","horn"}:
            limit=min(limit,2)
        closed_ends=(False,False) if small and (joint.startswith("leg_") or mat=="wing") else (True,True)
        patch=Patch(mat,shape,shape,fixed(self.index[joint]),True,closed_ends,detail,limit)
        self.patches.append(patch)

    def lobe(self,joint,mat,center,radius,detail=1,facets=16,limit=3):
        x,y,z=center
        rx,ry,rz=radius
        values=np.linspace(-1.49,1.49,10)
        self.tube(joint,mat,[(x,y+ry*np.sin(a),z) for a in values],
                  [(rx*np.cos(a),rz*np.cos(a)) for a in values],detail,facets,limit)

    def point(self,joint,mat,start,end,radius,detail=.9):
        start,end=np.array(start),np.array(end)
        self.tube(joint,mat,[start,(start+end)*.5,end],[(radius,.65*radius),(.69*radius,.45*radius),(.004,.003)],detail,10)

    def limb(self,name,locations,radius,material="hide"):
        upper,knee,foot=map(np.array,locations)
        self.joint(name,"trunk",upper);self.joint(name+"_knee",name,knee)
        self.tube(name,material,[upper,(upper+knee)/2,knee],[(radius,radius*.85),(radius*1.12,radius),(radius*.61,radius*.64)],1.4)
        self.tube(name+"_knee","leg",[knee,(foot+knee)/2,foot],[(radius*.69,radius*.65),(radius*.50,radius*.51),(radius*.40,radius*.44)],1.1)
        self.lobe(name+"_knee","foot",foot+[0,0,.036],(radius*.68,radius*.48,radius*1.16),1)
        self.legs.append(name)

    def anatomy(self):
        key=self.key
        h=self.animal.height
        moth=key=="waxwing-moth"; warden=key=="hollow-warden"
        skipper=key=="reed-skipper"; crawler=key=="bellcap-crawler"; drake=key=="pool-drake"
        boar=key=="slateback-boar";ram=key=="scree-ram";fox=key=="bramble-vixen"
        # Half-axes, shoulder level and muzzle projection establish each species in profile.
        width,depth,y,neck,headz={
            "reed-skipper":(.16,.21,.20,.26,.22),"waxwing-moth":(.117,.271,.31,.36,.247),
            "bramble-vixen":(.17,.33,.52,.64,.43),"slateback-boar":(.29,.48,.60,.50,.51),
            "bellcap-crawler":(.35,.45,.32,.27,.41),"scree-ram":(.26,.41,.79,.98,.43),
            "hollow-warden":(.39,.22,1.49,1.99,.03),"pool-drake":(.33,.63,.51,.73,.85)}[key]
        if moth:
            y+=HOVER
            neck+=HOVER
        self.joint("trunk","root",(0,y,0))
        self.lobe("trunk","stone" if warden else "hide",(0,y,0),(width,.47 if warden else width*.97,depth),1.8,8 if warden else 24)
        self.joint("neck","trunk",(0,neck,headz*.59))
        self.joint("skull","neck",(0,neck,headz))
        r=width*(.64 if crawler else .89 if boar else .79)
        self.tube("neck","ruff",[(0,y,depth*.43),(0,(neck+y)*.5,headz*.76),(0,neck,headz)],
                  [(width*.77,width*.86),(r,r*.95),(r*.77,r*.75)])
        self.lobe("skull","face",(0,neck,headz),(r,r*(1.15 if warden else .78),r*1.04),1.7,10 if warden else 20)
        muzzle=.24 if drake else .16 if fox or boar else .06 if ram else .028
        self.lobe("skull","snout",(0,neck-r*.26,headz+r*.58+muzzle*.38),(r*.76,r*.43,r*.58+muzzle*.67),1.2)
        for sign in (-1,1):
            self.lobe("skull","eye",(sign*r*.71,neck+r*.21,headz+r*.65),(r*.205,r*.17,r*.19),2,12,2)
            if fox or boar or ram:
                self.point("skull","ear",(sign*r*.64,neck+r*.40,headz),(sign*r*1.16,neck+r*(1.76 if fox else 1.12),headz-.045),r*.48)
            if boar:
                self.point("skull","horn",(sign*r*.65,neck-r*.34,headz+r),(sign*r*1.02,neck+r*.24,headz+r*1.50),.041)
            if ram:
                arc=np.linspace(-.45,pi*1.37,12)
                # The curl begins above the wool. Carry its wide root down
                # into the brow so it stays attached as the ear folds away.
                base=(sign*r*.43,neck+.067,headz+.061)
                curl=[(sign*(r*.73+.105*i/11),neck+.125+.170*cos(a),headz-.015-.17*sin(a))
                      for i,a in enumerate(arc)]
                sizes=[(.090*(1-i/12),.084*(1-i/12)) for i in range(12)]
                self.tube("skull","horn",[base,*curl],[(.097,.087),*sizes],1.8)
        if moth:
            for sign in (-1,1):
                self.tube("skull","horn",[(sign*.042,neck+.061,headz),
                          (sign*.101,neck+.184,headz+.075),
                          (sign*.189,neck+.272,headz+.095),
                          (sign*.232,neck+.289,headz+.13)],
                          [(.019,.018),(.012,.013),(.028,.026),(.009,.008)],2.6,8)
                for j,(spread,reach) in enumerate(((.48,.24),(.33,-.17))):
                    joint=f"wing_{sign}_{j}"
                    self.joint(joint,"trunk",(sign*.048,y,.09-j*.15))
                    if j==0:
                        self.joint(f"tip_{sign}",joint,(sign*.55,HOVER+.935,.414))
                    points=[(sign*.045,y,.08-j*.14),(sign*.18,y+.045,.09-j*.19),
                            (sign*spread*.78,y+.09,reach*.81),(sign*spread,y+.13,reach)]
                    self.tube(joint,"wing",points,[(.022,.016),(.133,.017),(.156 if j==0 else .114,.010),(.018,.004)],2.1)
        elif warden:
            for sign in (-1,1):
                self.limb(f"leg_{sign}",[(sign*.20,1.22,0),(sign*.24,.64,.09),(sign*.30,.12,.035)],.21,"stone")
                self.limb(f"arm_{sign}",[(sign*.31,1.81,0),(sign*.54,1.44,.022),(sign*.59,1.09,.09)],.215,"stone")
                self.lobe("trunk","stone",(sign*.36,1.83,0),(.27,.225,.255),1.55,8)
            for i in range(3):
                self.lobe("trunk","ember",(0,1.39+.144*i,.205),(.065-i*.01,.046,.026),1,10)
        else:
            zlegs=[depth*.63,-depth*.66]
            if crawler:zlegs.insert(1,0.)
            for sign in (-1,1):
                for i,z in enumerate(zlegs):
                    start=(sign*width*.72,y,z)
                    knee=(sign*width*(1.77 if skipper or crawler else 1.05),y*.64,z+(.15 if i else -.08))
                    foot=(sign*width*(2.18 if crawler else 1.37 if skipper else 1.07),max(.034,width*.20),z+(.095 if i else .032))
                    radius=width*(.18 if crawler else .61 if skipper and i else .39)
                    self.limb(f"leg_{sign}_{i}",[start,knee,foot],radius)
        if fox or drake or boar:
            tail_y=y+.035
            self.joint("tail","trunk",(0,tail_y,-depth*.75))
            self.joint("tail_tip","tail",(0,tail_y+.085,-depth*1.36))
            for joint,interval in (("tail",(0,.55)),("tail_tip",(.55,1))):
                t=np.linspace(*interval,6)
                reach=.67 if drake else .55 if fox else .22
                self.tube(joint,"tail",[(.10*a**2,tail_y+.12*sin(pi*a)+(.11 if fox else -.12)*a,-depth*.73-a*reach) for a in t],
                          [(max(.008,width*((.59+.19*sin(pi*a)) if fox else .67)*(1-a*.93)),max(.009,width*.61*(1-a*.94))) for a in t])
        if drake or boar:
            for i in range(6):
                z=-depth*.77+i*depth*.245
                top=y+width*np.sqrt(max(.10,1-(z/depth)**2))
                self.point("trunk","crest",(0,top-.03,z),(0,top+(.18 if drake else .085)*(1-i*.07),z-.065),.070)
        if crawler:
            for i in range(4):
                z=-depth*.68+i*depth*.45
                self.lobe("trunk","shell",(0,y+.105,z),(width*(.91+.08*sin(i)),.19,.215),1.28,16)
        if drake:
            # Cheek fans, a lower jaw and an oar-shaped tail distinguish the swimming silhouette.
            self.lobe("skull","throat",(0,neck-r*.46,headz+r*.78),(.151,.064,.246),1.35)
            for sign in (-1,1):
                self.point("skull","fin",(sign*.125,neck+.018,headz+.04),
                           (sign*.32,neck+.145,headz-.17),.094,1.4)
                self.lobe("skull","nostril",(sign*.070,neck-r*.21,headz+r*.58+muzzle*.91),(.024,.013,.018),1,10,1)
                for j in (0,1):
                    z=depth*.63 if j==0 else -depth*.66
                    for toe in (-1,0,1):
                        start=(sign*width*1.07+toe*.032,.064,z+.048)
                        self.point(f"leg_{sign}_{j}_knee","claw",start,
                                   (start[0]+toe*.036,.035,start[2]+.10+.018*(toe==0)),.028)
            self.tube("tail_tip","fin",[(.044,.64,-.84),(.076,.59,-.99),(.10,.49,-1.16),(.115,.47,-1.24)],
                      [(.035,.056),(.050,.13),(.034,.091),(.006,.009)])
        if warden:
            self.lobe("skull","socket",(0,neck+.045,headz+r*.85),(.151,.115,.072),1.7,8)
            for sign in (-1,1):
                self.lobe("skull","ember",(sign*.059,neck+.062,headz+r*1.03),(.035,.013,.041),1.4,8)
                self.tube("trunk","slab",[(sign*.25,1.65,.035),(sign*.32,1.81,.044),(sign*.48,1.94,-.03)],
                          [(.143,.22),(.205,.223),(.112,.185)],1.6,6)
                self.lobe(f"arm_{sign}_knee","slab",(sign*.595,1.105,.097),(.143,.150,.162),1.3,6)
            self.lobe("trunk","socket",(0,1.57,.194),(.132,.181,.067),1.5,7)
            self.lobe("trunk","ember",(0,1.57,.25),(.050,.104,.031),1.7,6)
        if fox:
            for sign in (-1,1):
                self.point("neck","ruff",(sign*.073,neck+.013,headz-.07),
                           (sign*.191,neck-.105,headz-.17),.064,1.22)
            self.lobe("skull","nostril",(0,neck-r*.14,headz+r*.96+muzzle*.92),(.057,.033,.036),1.3,12)
        if boar:
            for i in range(8):
                z=-.39+i*.087;ridge=y+.83*width*np.sqrt(max(.15,1-(z/depth)**2))
                self.point("trunk","bristle",(0,ridge,z),(.012,ridge+.12+.032*sin(i),z-.075),.078)
            self.lobe("skull","nostril",(0,neck-r*.19,headz+r*.86+muzzle*.94),(.101,.052,.039),1.3,14)
        if crawler:
            for sign in (-1,1):
                self.point("skull","horn",(sign*.079,neck-.032,headz+.119),
                           (sign*.155,neck+.005,headz+.215),.042)
        if ram:
            self.tube("skull","ruff",[(0,neck-r*.37,headz+.078),(0,neck-r*.69,headz+.095),(0,neck-r*1.16,headz+.060)],
                      [(.107,.085),(.081,.061),(.023,.018)],1.35)
        if skipper:
            for sign in (-1,1):
                self.lobe("skull","cheek",(sign*r*.86,neck-.020,headz),(r*.49,r*.54,r*.56))

    def motion(self,action,t,stance):
        walk=action in {"walk","run"}
        wave=sin(2*pi*t); pulse=sin(pi*t)**2
        rate=1.01 if action=="run" else .68
        joints={self.index["trunk"]:(.035*wave,.017*wave),self.index["skull"]:(-.032*wave,.058*wave)}
        dy=.012*self.animal.height*wave
        for i,name in enumerate(self.legs):
            sign=(-1)**(i//2+i%2) if len(self.legs)==4 else (-1)**i
            if walk:
                joints[self.index[name]]=(sign*rate*wave,0)
                joints[self.index[name+"_knee"]]=(.64*max(0,-sign*wave),0)
            elif action==self.animal.special:
                joints[self.index[name]]=(sign*.40*pulse,.14*pulse)
                joints[self.index[name+"_knee"]]=(.62*pulse,0)
        if "tail" in self.index:
            joints[self.index["tail"]]=(.11*wave,.29*wave)
            joints[self.index["tail_tip"]]=(.07*wave,.35*sin(2*pi*t+.72))
        for name,index in self.index.items():
            if name.startswith("wing_"):
                sign=-1 if "_-1_" in name else 1
                joints[index]=(.34*wave,sign*(.36+.35*wave)*(1.72 if action=="dust_veil" else 1))
            if name.startswith("tip_"):
                # The leading edge bends a quarter beat behind the thorax.
                sign=-1 if name.endswith("-1") else 1
                joints[index]=(.18*cos(2*pi*t),sign*.25*cos(2*pi*t))
        if action in {"attack","attack2"}:
            side=1 if action=="attack" else -1
            joints[self.index["neck"]]=(-.53*pulse+.34*sin(2*pi*t)*pulse,side*.56*pulse)
            joints[self.index["trunk"]]=(.20*pulse,side*.57*pulse)
            dy+=self.animal.height*.07*pulse
        elif action=="hit":
            joints[self.index["trunk"]]=(-.42*pulse,-.27*pulse)
        elif action=="die":
            fall=t*t*(3-2*t)
            joints[0]=(-.97*fall,.36*fall)
            dy=-self.animal.height*.16*fall
        elif action==self.animal.special:
            tilt,lift,twist={"bank_leap":(-.43,.67,.04),"dust_veil":(-.08,.045,.52),
                "feint":(-.25,.11,-.74),"shoulder_rush":(.37,.03,.30),"shell_brace":(.14,-.17,.02),
                "ridge_charge":(.41,.11,.10),"slab_fall":(.69,-.22,.42),"ripple_breath":(-.39,.12,.47)}[action]
            joints[self.index["trunk"]]=(tilt*pulse,twist*pulse)
            joints[self.index["neck"]]=(-tilt*pulse*.84,-twist*pulse*.55)
            dy+=self.animal.height*lift*pulse
        if self.key=="waxwing-moth":
            if action=="die":
                # Fold the trailing edges before settling belly down. Rolling
                # about the ground pivot would drive the hindwings below it.
                joints[0]=(.032*fall,.35*fall)
                fold=sin(min(1,t*1.52)*pi/2)**2
                for name,index in self.index.items():
                    if name.startswith(("wing_","tip_")):
                        pitch,yaw=joints[index]
                        side=-1 if "_-1_" in name else 1
                        wing=name.startswith("wing_")
                        joints[index]=(pitch*(1-fold)+(.82 if wing else 0)*fold,
                                       yaw*(1-fold)+(side*.56 if wing else 0)*fold)
                dy=-(HOVER+.187)*fall
            else:
                dy+=.057*wave
        return joints,dy

def paint(animal,p,s,t,rest,xyz,n):
    x,y,z=np.moveaxis(xyz,-1,0)
    key=p.material
    base=np.array(animal.hide); trim=np.array(animal.trim)
    shade=.85+.21*n[...,1]+.10*n[...,2]
    # Pattern in physical metres. Sample each hide independently of the mesh seams.
    species=animal.special
    hashgrain=np.sin(137*x+35*z)*np.cos(131*y-54*z)
    shade+=.023*hashgrain+.025*np.sin(21*x+15*y)*np.sin(16*z-9*y)
    fleck=(np.sin(x*173+y*127+np.sin(z*49))*np.sin(z*101-x*73)+.5*np.cos(y*51-z*84))*.035
    markings=.5+.5*np.sin(31*z+5*np.sin(12*x)+3.4*np.sin(11*y))
    if key=="eye":
        pts=p.xyz.reshape(-1,3);middle=(pts.min(0)+pts.max(0))*.5
        nx,ny,nz=np.moveaxis((xyz-middle)/np.maximum((pts.max(0)-pts.min(0))*.5,.0001),-1,0)
        # Paint both lateral iris planes with a dark limbus, pupil and a pin of light.
        lateral=(nz-.16)**2+(ny+.04)**2
        iris=np.clip((.83-lateral)*4,0,1)
        pupil=(nz-.13)**2/(.065 if species=="ripple_breath" else .23)+ny**2/.55<1
        colour=np.array([37,32,25])+(trim-np.array([37,32,25]))*iris[...,None]
        colour=np.where(pupil[...,None],np.array([29,29,26]),colour)
        glint=((nz+.14)**2+(ny-.34)**2)<.047
        return np.where(glint[...,None],np.array([225,221,188]),colour)
    if key in {"socket","nostril"}:
        return np.array([38,42,39])*(.82+.13*n[...,1]+.08*hashgrain)[...,None]
    if key=="wing":
        rings=np.cos(49*np.sqrt((t-.68)**2+(.56*(s-.5))**2))>.38
        markings=np.where(t>.64,.88*rings,.35+.31*np.cos(27*s+9*t))
    elif key in {"stone","slab"}:
        markings=np.where(np.abs(np.sin(9*y+3*np.sin(9*x+z)))<.09,-.35,.17*markings)
    elif key in {"horn","shell","crest","fin","claw","bristle"}:
        markings=.34+.56*t+.19*np.sin(55*t)
    elif key=="ember":markings=.96+.08*np.sin(39*x)
    elif key=="snout":markings=.06*markings; shade-=.15
    elif key=="tail":markings=.20*markings+.76*t**4
    elif key in {"foot","leg"}:markings=.16*markings;shade-=.11
    else:markings=.35*markings**3+.17*np.clip(-n[...,1],0,1)
    if key in {"hide","ruff","tail","face","leg","throat","snout","stone","slab"}:
        if species=="ripple_breath":
            rows=y*34+2*np.sin(6*z);u=(z*25+.5*np.floor(rows))%1
            scales=np.sqrt(((u-.5)*1.65)**2+((rows%1)-.27)**2)
            shade+=.075*np.exp(-((scales-.54)/.14)**2)-.09*np.exp(-((scales-.77)/.10)**2)
            markings+=.21*np.maximum(0,-n[...,1])
        elif species in {"feint","shoulder_rush","ridge_charge"}:
            grain=np.sin(176*z+55*y+3*np.sin(36*x+22*y))
            shade+=.048*grain+.035*np.sin(96*x-32*z)
            if species=="ridge_charge":shade+=.066*np.sin(45*z+3*np.cos(y*31))*np.cos(y*42+7*x)
            if species=="feint" and key=="ruff":markings=.84+.12*grain
            if species=="shoulder_rush" and key=="leg":shade-=.10
        elif species=="slab_fall":
            cracks=np.minimum(np.abs(np.sin(12*x+6*y+2.5*np.sin(8*z))),np.abs(np.sin(13*z-7*y+2*np.cos(6*x))))
            shade-=.25*np.exp(-(cracks/.074)**2)
            shade+=.10*np.exp(-((cracks-.135)/.091)**2)
        elif species=="bank_leap":
            spots=(np.sin(47*x+3*np.sin(10*y))+np.cos(37*z-18*y))*.5
            markings+=.40*np.exp(-((spots-.80)/.14)**2)-.23*np.clip((spots-.80)*9,0,1)
    return (base+(trim-base)*markings[...,None])*(shade+fleck)[...,None]

def build(key,finish=None):
    c=Creature(key);c.anatomy();a=c.animal
    if finish: finish.sculpt(c)
    write_creature(c,finish.paint if finish else paint)

def write_creature(c,painter,far_minimums=None):
    key=c.key;a=c.animal
    dest=PACKAGE/"npc"/key;dest.mkdir(parents=True,exist_ok=True)
    prefix="npc/"+key
    glb=Glb();glb.doc.update(nodes=hierarchy(c.rig),scenes=[{"nodes":[0]}],scene=0)
    skin(glb,c.rig);glb.write(dest/"creature.skel.glb")
    chart=layout(c.patches)
    levels=[resolutions({"upper":c.patches},max(1,i),int(a.budget*f),minimums=far_minimums if i>=2 else None) for i,f in enumerate((1,.60,.30,.13))]
    write_part(dest/"body.part.glb",prefix+"/hide.ktx2",c.rig,lambda i:assemble(c.patches,chart,levels[i]))
    bake(dest/"hide.png",a,c.patches,chart,painter=painter)
    actions=[("idle",54),("walk",32),("run",22),("attack",25),("attack2",30),("hit",19),("die",44),(a.special,42)]
    write_motion(dest,c.rig,((n,n,l,None) for n,l in actions),c.motion,starter=True)
    (dest/"creature.cschr").write_text(f'skeleton = "{prefix}/creature.skel.glb"\ntimeline = "{prefix}/base.timeline.glb"\nclips = "{prefix}/base.csclips"\n\n[lod]\nthresholds = {lod_thresholds(prefix + "/creature.skel.glb")}\n\n[parts]\nupper = "{prefix}/body.part.glb"\n')

if __name__=="__main__":build(sys.argv[1])
