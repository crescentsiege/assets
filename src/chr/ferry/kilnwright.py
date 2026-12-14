"""Solar work wraps with rolled selvages, bound cuffs and a hammered bronze spaulder."""
from dataclasses import replace
from math import pi

import numpy as np
from build_fits import foundation, shell
from kits import Kit

KIT=Kit("Kilnwright's set","field",True,(188,149,99),(127,67,40),(162,105,59),(83,53,41))


def selvage(angle, t, xyz, rest):
    # The doubled cloth hangs lower at the tucked end of the wrap.
    hem=(1-t)**2*(.009+.007*np.cos(5*angle)+.014*np.cos(angle-.65))
    for chart in (xyz,rest):
        chart[...,1]-=hem
    return xyz,rest


def cut(body,kit):
    upper,lower=foundation(body)
    chest,left,right=upper
    # Tuck the last shirt ring inside the belt, especially on the broader
    # builds. Place the band from the original waist curve before tapering.
    belt=shell(chest,.0,.151,.019,'belt')
    tucked=chest.xyz.copy()
    waist=np.clip((1.039-chest.rest[...,1])/.075,0,1)
    tucked[...,0]*=1-.20*waist
    tucked[...,2]*=1-.22*waist
    upper[0]=replace(chest,xyz=tucked)
    upper[0].finish=chest.finish
    upper.extend([shell(left,.62,.99,.029,'plate'),
                  shell(left,.52,.67,.013,'belt'),
                  shell(right,.17,.39,.019,'lining',drape=selvage),
                  belt,
                  shell(chest,.27,.47,.010,'turnback',start=-.95,stop=.79,drape=selvage)])
    # Turn the leggings under the overshirt. Gather the two hip rings
    # inside the skirt, allowing for the larger cross section at the seat.
    def refit(panel, x_scale, z_scale):
        points=panel.xyz.copy()
        points[...,0]*=x_scale
        points[...,2]*=z_scale
        # A new patch recomputes normals and UV lengths from the fitted cut.
        fitted=replace(panel,xyz=points)
        fitted.finish=panel.finish
        return fitted

    for index,leg in enumerate(lower[:-1]):
        y=leg.rest[...,1]
        fold=np.clip((y-.715)/.135,0,1)
        lower[index]=refit(leg,1-.13*fold,1-.21*fold)
    # The upper folds overlap the lower ones at the belt. Keep the rolled
    # lower edge continuous across the wider beastfolk and human fittings.
    apron=lower[-1]=refit(lower[-1],1.07,1.20)
    lower.append(shell(apron,.61,.86,.017,'belt'))
    return {'upper':upper,'lower':lower}


def paint(kit,body,p,s,t,rest,xyz,normal):
    from finish import edge, mix
    nx,ny,nz=np.moveaxis(normal,-1,0)
    light=.91+.12*nz+.09*ny-.07*nx
    u=2*pi*s
    if p.finish=='plate':
        # The step at the rolled rim catches light above a dark undercut.
        ridge=edge(t-.90,.045)+.63*edge(t-.09,.045)
        hammer=.035*np.cos(7*u+2*t)*np.cos(17*t)*np.sin(4*u-9*t)
        sky=edge(.83*nx+.39*nz+.47*ny-.61,.19)
        bronze=np.array((153,92,46))*(light+.42*sky+hammer-.30*edge(t-.815,.038))[...,None]
        rivet=edge(np.sin(pi*(s-.04)*6),.28)*edge(t-.23,.065)
        undercut=edge(t-.17,.065)+edge(t-.805,.038)
        bronze=mix(bronze,np.array((68,32,23)),.87*undercut)
        channels=edge(np.sin(5*u+.24*np.sin(5*t)),.33)*np.sin(pi*t)**2
        bronze*=1-.35*channels[...,None]
        return bronze+(ridge+1.28*rivet)[...,None]*np.array((109,103,68))
    if p.finish=='belt':
        stitch=edge(t-.68,.038)*np.clip(2*np.cos(17*u),0,1)
        hide=np.array((78,41,29))*(light+.58*edge(t-.86,.07)-.36*edge(t-.13,.05)+.62*stitch)[...,None]
        # Copper keeper on the waist belt.
        if p.material=='bodice':
            keeper=edge(abs(s-.5)-.043,.007)*edge(t-.5,.43)
            keeper+=edge(abs(t-.48)-.31,.076)*np.clip((.047-abs(s-.5))/.006,0,1)
            hide=mix(hide,np.array((234,165,77)),keeper)
        return hide

    # Broad turns of unequal width; the upper edge loads up where the fabric
    # crosses a side seam. Keep the field quiet between overlapping selvages.
    y=rest[...,1]
    pitch={'bodice':.113,'sleeve':.079}.get(p.material,.096)
    courses=y/pitch+.16*np.cos(u-.4)+.13*np.sin(1.7*y/.31+u)
    if p.finish in ('lining','turnback'):
        courses=.13+.83*t+.06*np.cos(u)
    course=np.floor(courses)
    phase=courses-course
    tight=.5+.5*np.cos(u+course*.79)
    folds=(.090*edge(phase-.30,.23)-.12*edge(phase-.087,.082)
           +.067*edge(phase-.18,.055)-.044*edge(phase-.68,.28)*tight)
    # Shallow diagonal creases gather around the tuck; their ends feather out.
    dart=edge(np.sin(u-.80+.64*phase),.16)*np.sin(pi*phase)**2
    folds-=.080*dart*tight
    threads=.010*np.cos(2*pi*y/.006)+.009*np.cos(u*round(p.width*118))
    shade=light+folds+threads+.025*np.cos(course*2.19)
    base=(194,156,102) if p.finish=='cloth' else (172,110,57)
    if p.finish=='turnback':
        sel=edge(s-.048,.028)+edge(s-.96,.028)
        shade+=.105*sel-.11*edge(s-.09,.023)
    # Unequal groups of loose warp ends emerge below the last binding stitch.
    groups=.5+.5*np.cos(u*7+.6*np.sin(3*u))
    fibres=np.clip(.25+1.1*np.cos(u*max(23,round(p.width*87))),0,1)
    tips=.083-(.038+.038*groups)*fibres
    fringe=np.clip((t-tips)*85,0,1)*np.clip((.107-t)*65,0,1)
    shade-=.19*edge(t-.06,.04)
    shade+=.24*fringe+.07*edge(t-.125,.019)*np.clip(2*np.cos(33*u),0,1)
    # Match the dark split collar and the diagonal bindings on the quay icons.
    # Use the unscaled pattern so the inset follows the turnback across charts.
    x,_,z=np.moveaxis(rest,-1,0)
    rgb=np.array(base)*shade[...,None]
    red=np.array((133,43,27))*shade[...,None]
    gold=np.array((247,179,78))*shade[...,None]
    if p.material=='bodice':
        face=np.clip(z*38,0,1)
        side=np.abs(x-.014*np.sin(17*y))
        width=.029+.77*np.maximum(0,y-1.295)
        opening=side-width
        collar=y-1.376-.029*np.cos(u)
        red_band=np.maximum(face*np.clip(.5-opening*180,0,1),np.clip(.5+collar*80,0,1))
        rgb=mix(rgb,red,red_band)
        edge_light=face*edge(opening+.006,.005)*np.clip((1.394-y)*34,0,1)
        rgb=mix(rgb,gold,edge_light+.69*edge(collar,.005))
        # Three fire-gilt clasps bridge the placket below the neck.
        for h in (1.088,1.166,1.244):
            toggle=face*edge(y-h,.009)*np.clip((.048-side)*140,0,1)
            rgb=mix(rgb,np.array((70,32,20)),toggle)
            rgb=mix(rgb,gold,face*edge(y-h-.004,.005)*np.clip((.036-side)*170,0,1))
    elif p.material=='sleeve':
        cuff=np.clip((1.105+.017*np.cos(u)-y)*51,0,1)
        rgb=mix(rgb,red,cuff)
        rgb=mix(rgb,gold,.83*edge(y-1.086-.017*np.cos(u),.006))
    elif p.material=='linen':
        # Wound bands follow a rising line from the outside of each calf.
        turn=(y*9.2+.33*np.sin(u))%1
        course=np.clip((.808-y)*18,0,1)
        rgb=mix(rgb,np.array((109,61,38))*shade[...,None],.84*course)
        rgb=mix(rgb,gold,course*(.83*edge(turn-.26,.088)+.44*edge(turn-.43,.036)))
    elif p.material=='skirt':
        rgb=mix(rgb,red,.77)
        rgb=mix(rgb,gold,edge(t-.14,.036))
    return rgb
