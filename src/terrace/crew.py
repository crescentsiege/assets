"""Waterproof survey cape and wire reel, heat leathers and long-handled outlet tongs."""
import numpy as np
from sculpt import fixed
from workwear import fit_arm

def dress(w,trade):
    reader=trade=='quest-giver'
    replaced={'chart','map-tie','map-strap','mantle','sash','sashfall'} if reader else {
        'forge-apron','soot-leather','hammer-head','hammer-shaft','gauntlet','waist-belt'}
    for patches in w.slots.values():
        patches[:]=[p for p in patches if p.material not in replaced]
    w.slot='upper'
    def loft(name,rows,joint,sides=16):
        w.loft(rows,sides,name,fixed(joint),detail=3)
    def tube(name,rows,joint,sides=10):
        w.tube(rows,sides,name,fixed(joint),detail=2.8)
    if reader:
        # Open the front of the cloak so that the belt and reel remain visible.
        cut=[]
        for y,rx,rz,opening in [(.48,.27,.21,.78),(.88,.25,.19,.62),(1.18,.24,.18,.54),(1.37,.282,.188,.31),(1.49,.096,.103,.22)]:
            a=np.linspace(opening,2*np.pi-opening,21)
            cut.append(np.stack((rx*np.sin(a),y+min(.09,1.47-y)*np.cos(a)+.012*np.cos(5*a),rz*np.cos(a)),axis=-1))
        w.patch(np.array(cut),'rain-cape',fixed(9),False,detail=4)
        def yoke_hem(angle,v,point):
            x,y,z=point
            return x,y+v*(.048*np.cos(2*angle)-.042*np.cos(angle)),z
        w.loft([(1.16,0,-.01,.312,.193),(1.34,0,0,.28,.19),(1.465,0,0,.11,.108)],
               20,'storm-yoke',fixed(9),deform=yoke_hem,detail=3.5)
        w.slot='hair'
        loft('reed-hat',[(1.727,0,0,.209,.208),(1.752,0,0,.226,.214),(1.81,0,-.011,.132,.13),(1.87,0,-.018,.035,.036)],11,22)
        w.slot='upper'
        start = len(w.slots["upper"])
        # A sprung hoop and three spokes leave daylight through the reel.
        a=np.linspace(0,2*np.pi,21);cx,cy,cz=.34,.83,.112
        tube('brass-reel',[(cx+.11*np.cos(k),cy+.14*np.sin(k),cz,.016,.019) for k in a],14)
        tube('brass-reel',[(cx,.863,-.048,.017,.017),(cx,cy,cz+.014,.024,.024)],14)
        for k in (0,2.1,4.2):
            tube('brass-reel',[(cx,cy,cz,.012,.012),(cx+.11*np.cos(k),cy+.14*np.sin(k),cz,.014,.013)],14,8)
        tube('wire-line',[(cx,.71,cz,.006,.006),(cx+.014,.55,cz,.006,.006)],14,6)
        loft('plummet',[(.487,cx+.013,cz,.006,.006),(.546,cx+.013,cz,.036,.036),(.566,cx+.013,cz,.015,.016)],14,10)
        fit_arm(w, start)
    else:
        loft('forge-coat',[(.82,0,0,.201,.162),(1.00,0,0,.179,.143),(1.25,0,0,.206,.167),(1.39,0,0,.203,.157),(1.445,0,0,.095,.115)],8)
        loft('slag-collar',[(1.34,0,0,.226,.178),(1.42,0,0,.183,.16),(1.505,0,0,.112,.121)],9)
        for side in (-1,1):
            x=.115*side
            loft('heat-chaps',[(.425,x,0,.115,.12),(.54,x,0,.120,.13),(.73,x,0,.130,.141),(.92,x,0,.125,.14)],2 if side>0 else 5,14)
        loft('iron-belt',[(.948,0,0,.188,.16),(1.01,0,0,.185,.155)],1)
        # Offset, overlapping metal lames protect the working shoulder.
        for i in range(3):
            x=.28-i*.035;y=1.22+i*.07
            loft('copper-lame',[(y,x,0,.11,.126),(y+.035,x,0,.116,.133),(y+.105,x-.036,0,.082,.114)],12)
        w.slot='hands'
        loft('slag-collar',[(.79,.337,.028,.061,.063),(.89,.329,.026,.071,.075),(1.04,.307,.014,.097,.092)],14)
        for side in (-1,1):
            tube('tongs',[(-.290,.81,-.045+side*.029,.014,.012),(-.338,.86,.041+side*.012,.018,.014),
                          (-.436,.94,.215-side*.009,.017,.012),(-.55,1.03,.364-side*.060,.020,.013),
                          (-.608,1.07,.43-side*.026,.014,.012)],17,8)

PALETTE={'rain-cape':(53,97,106),'storm-yoke':(159,187,175),'reed-hat':(169,147,93),
         'brass-reel':(189,142,66),'plummet':(112,125,132),'wire-line':(205,172,99),
         'forge-coat':(51,68,83),'slag-collar':(107,62,47),'heat-chaps':(151,94,58),
         'iron-belt':(81,62,53),'copper-lame':(177,111,68),'tongs':(98,117,127)}
def paint(p,s,t,n):
    mat=p.material
    if mat not in PALETTE:return
    shade=.80+.20*n[...,1]+.13*n[...,2]
    hem=np.minimum(t,1-t)
    if mat in ('brass-reel','tongs','copper-lame','plummet','wire-line'):
        shade+=.31*np.exp(-((s-.31)/.1)**2)+.21*np.exp(-((t-.93)/.046)**2)-.20*np.exp(-((t-.04)/.048)**2)
    else:
        fold=s-.036*np.sin(3*t)
        shade+=.066*np.cos(28*fold)+.026*np.sin(95*s)*np.cos(117*t)-.11*np.exp(-((hem-.10)/.040)**2)
        shade+=.13*np.exp(-((hem-.068)/.025)**2)+.09*np.exp(-((hem-.125)/.013)**2)
        if mat=='storm-yoke':shade-=.19*(np.minimum(s,1-s)<.029)
    rgb=np.array(PALETTE[mat])*shade[...,None]
    if mat in ('storm-yoke','rain-cape'):
        tape=np.exp(-((t-.135)/.033)**2)+.76*np.exp(-((t-.21)/.014)**2)
        marks=np.exp(-(((s*24)%1-.5)/.12)**2)*((t>.14)&(t<.245))
        weight=np.clip(.87*tape+.73*marks,0,1)[...,None]
        rgb+=(np.array([48,79,87] if mat=='storm-yoke' else [157,179,158])-rgb)*weight
    if mat=='forge-coat':
        seam=np.minimum(abs(s-.52+.15*(t-.5)),abs(s-.48+.15*(t-.5)))
        lapel=np.exp(-(seam/.013)**2);rivets=np.exp(-(seam/.016)**2-(((t*5)%1-.50)/.10)**2)
        rgb+=(np.array([171,129,85])-rgb)*np.clip(.54*lapel+.83*rivets,0,1)[...,None]
    if mat in ('heat-chaps','slag-collar','copper-lame'):
        shadow=np.exp(-((t-.12)/.05)**2);stud=np.exp(-(((s*12)%1-.50)/.105)**2-((t-.18)/.055)**2)
        rgb*=1-.25*shadow[...,None]
        rgb+=(np.array([219,178,117])-rgb)*(.9*stud)[...,None]
    return rgb
