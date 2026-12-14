"""Eight lockkeeper fittings. Body charts carry the panel cuts and the sounding tape."""
from dataclasses import replace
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

def taper(panel, width, depth):
    points=panel.xyz.copy()
    points[...,0]*=width
    points[...,2]*=depth
    fitted=replace(panel,xyz=points)
    fitted.finish=panel.finish
    return fitted


def cut(body,kit):
    upper,lower=foundation(body)
    # Tuck the shirt and trouser tops under the belt. Keep the skinning
    # landmarks, but recalculate the surface normals on the new contours.
    waist=np.clip((1.045-upper[0].rest[...,1])/.088,0,1)
    # The lower pattern narrows across the male seat while the shirt
    # broadens. Meet halfway on both sides of the waist. Keep the belt
    # depth fixed so its clasp still seats against the front of the strap.
    wide=kit.solar and body.male
    if wide:
        allowance=.152 if body.beast else .084
        lower[-1]=taper(lower[-1],1+allowance,1)
    fold=.204 if wide else .15
    upper[0]=taper(upper[0],1-fold*waist,1-.20*waist)
    for i,leg in enumerate(lower[:-1]):
        gather=np.clip((leg.rest[...,1]-.72)/.135,0,1)
        lower[i]=taper(leg,1-.10*gather,1-.17*gather)
    chest,left,right=upper
    skirt=lower[-1]
    role=kit.role
    def panel(a,b,length,finish):
        tail=skirt_panel(skirt,a,b,length,finish)
        # The waist stays under the strap. Leave extra cloth over the seat
        # so the scalloped tails can swing clear of the thighs in a stride.
        tail.split_robe=finish=='robe'
        y=tail.rest[...,1]
        ease=np.clip((.956-y)/.10,0,1)*np.clip((y-.50)/.245,0,1)
        tuck=np.clip((y-.928)/.055,0,1)
        rear=np.clip(-tail.xyz[...,2]/.10,0,1)
        fitted=taper(tail,1+.095*ease-.115*tuck,
                     1+(.15+.105*rear)*ease-.105*tuck)
        if tail.split_robe:
            # Spread the trailing quarter of each panel around the boot,
            # with a shallow rise at the centre back to clear the ground.
            flare=np.clip((.876-y)/.275,0,1)*np.clip(-fitted.xyz[...,2]/.10,0,1)
            fitted=taper(fitted,1+.12*flare,1+.30*flare)
            points=fitted.xyz.copy()
            points[...,1]+=.035*flare
            fitted=replace(fitted,xyz=points)
            fitted.finish=finish
        lower.append(fitted)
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
        # Take in the trouser tops under the two long panels. Leave the
        # knee and lower leg at full size where the slit exposes them.
        for i in (0, 1):
            leg = lower[i]
            dart = np.clip((leg.rest[...,1]-.69)/.146, 0, 1)
            lower[i] = taper(leg, 1-.117*dart, 1-.22*dart)
            lower[i].robe_thigh = 2 if i == 0 else 5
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
    # The face of the buckle stands above the belt. Turn its two ends
    # back into the strap so a side view cannot see daylight between them.
    span=.23
    def turn_ends(angle,t,xyz,rest):
        xyz[...,2]-=.020*(abs(angle)/span)**3
        return xyz,rest
    lower.append(shell(skirt,.65,.9,.029,'buckle',start=-span,stop=span,
                       drape=turn_ends,detail=2.10))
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

def sunplumb(kit,body,p,s,t,rest,xyz,normal):
    rgb=textile(kit,body,p,s,t,rest,xyz,normal)
    # The survey robe carries the instrument's cord down the breast.
    # Keep the sun high and the hanging weight clear of the waist strap.
    x,y,z=np.moveaxis(rest,-1,0)
    light=np.clip(.90+.16*normal[...,1]+.11*normal[...,2],.62,1.1)
    madder=np.array((118,43,32))*light[...,None]
    gold=np.array((242,181,75))*light[...,None]
    if p.material in ('linen','denim'):
        return rgb*np.array((.68,.53,.47))
    if p.material=='bodice':
        if p.finish=='lining':
            return mix(madder,gold,.84*edge(t-.12,.054))
        radius=np.hypot(x,y-1.256)
        angle=np.arctan2(y-1.256,x)
        rise=np.clip((y-1.087)/.165,0,1)
        bib=np.clip((.034+.092*rise-abs(x))*180,0,1)
        rgb=mix(rgb,madder,bib)
        rays=.062+.032*np.maximum(0,np.cos(8*angle))**2
        sun=np.clip((rays-radius)*220,0,1)*np.clip((radius-.043)*210,0,1)
        weight=np.clip((.030-abs(x)-.60*abs(y-1.075))*180,0,1)
        cord=edge(x,.005)*np.clip((1.23-y)*110,0,1)*np.clip((y-1.073)*150,0,1)
        return mix(rgb,gold,np.maximum.reduce((sun,edge(radius,.026),weight,cord)))
    if p.finish=='robe':
        # Bring the two front edges, scalloped hem and bell cuffs into
        # one wide red facing. Brass ticks repeat at measured intervals.
        hem=.29 if p.material=='skirtside' else .37
        border=t-hem
        if not p.closed:
            border=np.minimum(border,1.55*np.minimum(s,1-s)-.13)
        facing=np.clip((.025-border)*36,0,1)
        rgb=mix(rgb,madder,facing)
        marks=edge(t-.134,.046)*np.maximum(0,np.cos(2*pi*s*max(5,round(p.width*14))))**2
        stitch=np.maximum(edge(border+.046,.025),edge(t-.042,.016))
        return mix(rgb,gold,np.maximum(stitch,marks))
    return rgb


def build():
    for key,(role,old,cloth,lining) in DESIGNS.items():
        solar=old in ('gatekeeper','ember-runner','ochre','hearth')
        kit=Kit(key.title(),role,solar,cloth,lining,(177,120,63) if solar else (141,161,168),(81,57,41))
        for body in BODIES.values():
            if (body.cloth>=2)==solar:
                dye=sunplumb if key=='sunplumb' else textile
                fit(key,body,kit,cut,dye,(old,'kilnwright' if solar else 'sounder'),{'upper':650,'lower':450})
if __name__=='__main__':build()
