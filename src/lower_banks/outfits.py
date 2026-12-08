"""Eight lockkeeper fittings. Body charts carry the panel cuts and the sounding tape."""
from math import pi
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/chr/ferry'))
from build_fits import foundation, shell, skirt_panel, fit, BODIES
from kits import Kit
from finish import paint, mix, edge

# Class, compatible starter kit, tarred cloth or oat drill, lining, and hardware.
DESIGNS={
    'ropewatch':('warrior','tideguard',(44,60,84),(118,147,148)),
    'haulguard':('warrior','gatekeeper',(177,143,99),(124,58,36)),
    'linewalker':('rogue','dapple',(49,63,83),(89,126,115)),
    'knotrunner':('rogue','ember-runner',(162,125,82),(111,61,37)),
    'leadsman':('mage','stillwater',(53,57,93),(117,147,164)),
    'sunplumb':('mage','ochre',(190,157,111),(161,94,47)),
    'ferrylight':('priest','votive',(67,77,103),(167,174,157)),
    'banksinger':('priest','hearth',(189,161,124),(152,73,48)),
}

def cut(body,kit):
    upper,lower=foundation(body)
    chest,left,right=upper
    skirt=lower[-1]
    role=kit.role
    def panel(a,b,length,finish):
        lower.append(skirt_panel(skirt,a,b,length,finish))
    if role=='warrior':
        for sleeve in (left,right):
            upper.append(shell(sleeve,.53,1,.042 if kit.solar else .035,'plate'))
            upper.append(shell(sleeve,.51,.63,.032,'belt'))
        upper.append(shell(chest,.34,.83,.014,'scale' if kit.solar else 'cuirass'))
        for i in range(4):
            a=-pi+i*pi/2
            panel(a+.04,a+pi/2-.04,.10 if kit.solar else .135,'lamella' if kit.solar else 'coat')
    elif role=='rogue':
        upper.append(shell(right if kit.solar else left,.59,.94,.034,'leather'))
        upper.append(shell(chest,.06,.21,.019,'belt'))
        upper.append(shell(right,.12,.38,.014,'lining'))
        panel(.42,1.85,.11,'leather')
        lower[0].finish='leather'
    elif role=='mage':
        upper.append(shell(chest,.70,.98,.026,'lining',start=-2.70,stop=2.70))
        for sleeve in (left,right):upper.append(shell(sleeve,.06,.52,.022,'robe'))
        for a,b in [(-pi+.09,-.07),(.07,pi-.09)]:panel(a,b,.27 if kit.solar else .32,'robe')
    else:
        upper.append(shell(chest,.64,.98,.025,'lining'))
        for a in (-.68,.23):upper.append(shell(chest,.08,.90,.018,'stole',start=a,stop=a+.43))
        if kit.solar:panel(-.49,.49,.31,'stole')
        else:
            for a in (-pi,0):panel(a+.03,a+pi-.03,.23,'coat')
    lower.append(shell(skirt,.61,.95,.018,'belt'))
    lower.append(shell(skirt,.65,.9,.029,'buckle',start=-.23,stop=.23))
    return {'upper':upper,'lower':lower}

def oat_drill(kit, p, s, t, normal):
    # Paint in the cut panel's grain direction. Alternating lifts at the
    # crossings interrupt the warp, so no thread traces a long contour.
    warp_count = max(8, round(p.width * 105))
    pick_count = max(6, round(p.height * 92))
    warp = s * warp_count
    pick = t * pick_count
    lift = np.cos(pi*warp)*np.cos(pi*pick)
    threads = .015*np.cos(2*pi*warp)*(.6+.4*lift) + .021*np.cos(2*pi*pick)*(.6-.4*lift)
    nx,ny,nz = np.moveaxis(normal,-1,0)
    shade = .91+.11*nz+.10*ny-.07*nx+threads
    # A few tapered folds pull from the sleeve seam or the waist. Their
    # shadows die out across the panel, leaving broad quiet areas of linen.
    for centre,height,tilt in ((.28,.29,.38),(.53,.61,-.44),(.71,.34,-.32),(.90,.18,.31)):
        delta = (s-centre+.5)%1-.5
        span = np.exp(-(delta/.22)**2)
        ridge = t-height-tilt*delta
        shade += span*(.080*np.exp(-((ridge-.038)/.078)**2)-.140*np.exp(-(ridge/.053)**2))
    shade += .035*edge(t-.08,.035)-.035*edge(t-.045,.024)
    base = kit.lining if p.finish in ('lining','stole') else kit.cloth
    rgb = np.array(base)*shade[...,None]
    binding = edge(t-.119,.012)*(.35+.65*(np.cos(2*pi*s*max(12,round(p.width*51)))>0))
    return mix(rgb,np.array((220,192,142)),.46*binding)

def textile(kit,body,p,s,t,rest,xyz,normal):
    rgb = paint(kit,body,p,s,t,rest,xyz,normal,cloth_painter=oat_drill if kit.solar else None)
    if p.finish in ('cloth','robe','coat','leather','lining','stole'):
        # A hand-stitched sounding tape has long whole marks and small half marks.
        across=(s-.19 if not kit.solar else s-.76)
        y=rest[...,1]
        tape=np.clip((.045-abs(across))*120,0,1)
        pitch=(y*14.2)%1
        notch=edge(pitch-.24,.06)*np.clip(1-abs(across)/.04,0,1)
        salt=np.clip((.99-y)*2.7,0,.23)*(.5+.5*np.cos(19*s+4*y))
        rgb=mix(rgb,np.array((115,118,105)),salt)
        rgb=mix(rgb,np.array(kit.lining),tape*.66)
        rgb=mix(rgb,np.array((228,192,133) if kit.solar else (205,218,206)),notch*tape)
    return rgb

def build():
    for key,(role,old,cloth,lining) in DESIGNS.items():
        solar=old in ('gatekeeper','ember-runner','ochre','hearth')
        kit=Kit(key.title(),role,solar,cloth,lining,(177,120,63) if solar else (141,161,168),(81,57,41))
        for body in BODIES.values():
            if (body.cloth>=2)==solar:
                fit(key,body,kit,cut,textile,(old,'kilnwright' if solar else 'sounder'),{'upper':650,'lower':450})
if __name__=='__main__':build()
