"""Cut fitted armour from the approved torso and sleeve sections of each body."""
from math import pi
import numpy as np
from anatomy import Workshop
from surfaces import Patch

def sample(array, height, angle):
    rows,cols=np.array(array.shape[:2])-1
    v=np.clip(height,0,1)*rows
    u=(angle%(2*pi))/(2*pi)*cols
    i=np.minimum(v.astype(int),rows-1)
    j=np.minimum(u.astype(int),cols-1)
    t=(v-i)[...,None]
    s=(u-j)[...,None]
    return ((1-t)*((1-s)*array[i,j]+s*array[i,j+1])+
            t*((1-s)*array[i+1,j]+s*array[i+1,j+1]))

def shell(source, low, high, offset, finish, *, start=-pi, stop=pi, material=None, drape=None, detail=1.35):
    # Angular slices keep the source seam on the back. Sample both rest
    # landmarks and finished anatomy so the same shape fits all four builds.
    angles=np.linspace(start,stop,25)
    a=np.broadcast_to(angles,(9,25))
    t=np.broadcast_to(np.linspace(0,1,9)[:,None],a.shape)
    level=low+(high-low)*t
    pushed=offset*(1+.24*np.exp(-((t-.13)/.15)**2))
    xyz=sample(source.xyz,level,a+pi)+sample(source.normals,level,a+pi)*pushed[...,None]
    rest=sample(source.rest,level,a+pi)
    if drape:
        xyz,rest=drape(a,t,xyz,rest)
    p=Patch(material or source.material,xyz,rest,source.skin,abs(stop-start-2*pi)<1e-5,
            (False,False),detail,3)
    p.finish=finish
    return p

def build_cut(body,kit):
    slots=Workshop(body).slots
    upper=[p for p in slots['upper'] if p.material in ('bodice','sleeve')]
    lower=[p for p in slots['lower'] if p.material in ('linen','denim','skirt')]
    chest=upper[0]
    skirt=lower[-1]
    k=kit.role
    solar=kit.solar
    chest.finish={'warrior':'scale' if solar else 'plate','rogue':'leather','mage':'cloth','priest':'cloth'}[k]
    for p in upper[1:]: p.finish='leather' if k in ('warrior','rogue') else 'cloth'
    for p in lower: p.finish='leather' if k=='rogue' and p is skirt else 'cloth'
    sleeves=tuple(upper[1:])
    def add_sleeve(sleeve,lo,hi,lift,finish,flare=0):
        def flare_cuff(a,t,xyz,rest):
            center=xyz[:,:-1,:].mean(axis=1,keepdims=True)
            radial=xyz-center
            xyz=xyz+radial*(flare*(1-t)**1.7)[...,None]
            return xyz,rest
        upper.append(shell(sleeve,lo,hi,lift,finish,drape=flare_cuff,detail=1.7))
    def apron(lo,hi,length,flare,finish,point=0,tip=0):
        def hang(a,t,xyz,rest):
            drop=(1-t)*(length+point*np.sin(np.pi*(a-lo)/(hi-lo))**2+tip*np.sin(a))
            # Swing the long hem with each thigh through the stride.
            rest[...,1]-=drop
            xyz[...,1]-=drop*(body.stride if body.elf else 1.075 if body.beast else 1)
            ease=(.09 if body.beast else .25)*np.exp(-((rest[...,1]-.866)/.099)**2)
            spread=1+(1-t)*flare+ease
            xyz[...,0]*=spread
            xyz[...,2]*=spread+.11*(1-t)*np.cos(5*a)
            return xyz,rest
        panel=shell(skirt,.08,.98,.010,finish,start=lo,stop=hi,material='skirtside',drape=hang)
        if length >= .24:
            panel.hem_follow=.67
        lower.append(panel)
    def over_chest(lo,hi,amount,finish,**kwargs):
        upper.append(shell(chest,lo,hi,amount,finish,**kwargs))
    if k=='warrior':
        for sleeve in sleeves:
            tiers=3 if solar else 2
            for i in range(tiers):
                lo=.52+.115*i
                add_sleeve(sleeve,lo,min(1,lo+.36),.024+.008*i,'scale' if solar else 'plate',.45 if solar else .72)
            add_sleeve(sleeve,.015,.34,.012,'plate',.30)
        over_chest(.30,.84,.014,'cuirass' if not solar else 'scale')
        sectors=6 if solar else 4
        for i in range(sectors):
            a=-pi+2*pi*i/sectors
            apron(a+.038,a+2*pi/sectors-.038,.13 if solar else .19,.24,'lamella' if solar else 'coat',.055)
    elif k=='rogue':
        shoulder=sleeves[1 if solar else 0]
        if solar:
            add_sleeve(shoulder,.52,.87,.016,'lining',.35)
            over_chest(.70,.99,.026,'lining')
        else:
            add_sleeve(shoulder,.64,1,.028,'leather',.93)
        for sleeve in sleeves: add_sleeve(sleeve,.025,.30,.009,'belt',.15)
        # Re-sample the diagonal directly on the torso so its edges lie on the jack.
        a=np.linspace(-pi,pi,33)[None,:]
        t=np.linspace(0,1,5)[:,None]
        v=.47+.13*t+(.21 if solar else -.23)*np.sin(a)
        pos=sample(chest.xyz,v,a+pi)+.009*sample(chest.normals,v,a+pi)
        belt=Patch('bodice',pos,sample(chest.rest,v,a+pi),chest.skin,True,(False,False),1.7,3)
        belt.finish='lining' if solar else 'belt'
        upper.append(belt)
        for a in ([.32,2.0] if solar else [-2.51,-.78]):
            apron(a,a+1.02,.12,.22,'leather',.125)
        apron(-.32,.36,.04,.10,'lining',.075)
    elif k=='mage':
        for sleeve in sleeves: add_sleeve(sleeve,.025,.57,.015,'lining',1.35 if solar else 1.90)
        for i in range(4):
            a=-pi+i*pi/2
            apron(a+.013,a+pi/2-.013,.43 if solar else .48,.44,'robe',.08)
        if solar:
            for sleeve in sleeves: add_sleeve(sleeve,.68,1,.027,'lining',.84)
            over_chest(.60,.98,.024,'lining')
        else:
            over_chest(.77,1,.024,'lining')
            apron(-.34,.34,.51,.43,'lining',.068)
    else:
        if solar:
            add_sleeve(sleeves[0],.42,.96,.025,'lining',.70)
            add_sleeve(sleeves[1],.19,.36,.014,'belt',.18)
        else:
            for sleeve in sleeves: add_sleeve(sleeve,.46,.76,.014,'lining',.68)
            over_chest(.65,.95,.020,'scale')
        for a in (0,pi):
            apron(a-.62,a+.62,.24 if solar else .31,.28,'robe',.09)
        if solar:
            # A single broad stole crosses front and back and falls over the opposite hip.
            t=np.linspace(.01,.99,13)[:,None]
            for back in (False,True):
                center=-.76+1.73*t
                if back: center=pi-center
                a=center+np.linspace(-.46,.46,11)
                pos=sample(chest.xyz,t,a+pi)+.014*sample(chest.normals,t,a+pi)
                band=Patch('bodice',pos,sample(chest.rest,t,a+pi),chest.skin,False,(False,False),1.65,3)
                band.finish='stole'
                upper.append(band)
            apron(-1.19,-.27,.44,.37,'stole',.045)
        else:
            # Parallel front and rear bands span the shoulders of the Votive vest.
            for side in (-1,1):
                center=side*.72
                over_chest(.02,.99,.030,'stole',start=center-.25,stop=center+.25)
                apron(center-.28,center+.28,.32,.34,'stole',.04)
                over_chest(.02,.99,.022,'stole',start=pi-center-.20,stop=pi-center+.20)
    lower.append(shell(skirt,.65,.97,.024,'belt',detail=1.65))
    lower.append(shell(skirt,.64,.98,.032,'buckle',start=-.20,stop=.20,detail=1.5))
    return {'upper':upper,'lower':lower}
