"""Solar work wraps with rolled selvages, bound cuffs and a hammered bronze spaulder."""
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
    upper.extend([shell(left,.62,.99,.029,'plate'),
                  shell(left,.52,.67,.013,'belt'),
                  shell(right,.17,.39,.011,'lining',drape=selvage),
                  shell(chest,.034,.18,.014,'lining',drape=selvage),
                  shell(chest,.27,.47,.010,'turnback',start=-.95,stop=.79,drape=selvage)])
    lower.append(shell(lower[-1],.66,.96,.018,'belt'))
    return {'upper':upper,'lower':lower}


def paint(kit,body,p,s,t,rest,xyz,normal):
    from finish import edge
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
        return bronze+(ridge+.65*rivet)[...,None]*np.array((98,87,58))
    if p.finish=='belt':
        stitch=edge(t-.68,.038)*np.clip(2*np.cos(17*u),0,1)
        return np.array((116,76,44))*(light+.21*edge(t-.86,.07)-.16*edge(t-.13,.05)+.24*stitch)[...,None]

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
    base=(173,151,118) if p.finish=='cloth' else (159,133,99)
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
    return np.array(base)*shade[...,None]
