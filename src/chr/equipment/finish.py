"""Paint metal fluting, leather grain, woven borders and national devices in the garment charts."""
import numpy as np
from pigments import edge, grain, mix

def paint(kit, body, p, s, t, rest, xyz, normal, cloth_painter=None):
    x,y,z=np.moveaxis(rest,-1,0)
    nx,ny,nz=np.moveaxis(normal,-1,0)
    mat=p.finish
    trim=np.array(kit.metal)*1.20
    u=2*np.pi*s
    front=np.clip(nz*1.8,0,1)
    light=.76+.20*ny+.17*nz-.10*nx
    if cloth_painter is not None and mat in {"cloth","robe","coat","lining","stole"}:
        rgb=cloth_painter(kit,p,s,t,normal)
    elif mat in {"plate","scale","buckle","cuirass","lamella"}:
        rough=grain("boot",xyz,normal)
        # A broad sky reflection breaks on the convex plate ridges.
        glint=.23*edge(ny+.36*nx-.22,.17)+.17*edge(ny-.45*nx-.59,.11)
        rgb=np.array(kit.metal)*(light+glint+.33*rough)[...,None]
        if kit.solar and mat in {"scale","lamella"}:
            # Deep overlapping courses. Each successive row has a different
            # pitch and lateral offset; the skirt tabs carry just a few plates.
            rows=max(1,round(p.height/.091))
            columns=max(1,round(p.width/.105))
            courses=t*rows
            courses+=.14*np.sin(np.pi*courses)+.044*np.sin(2*u+.75)
            row=np.floor(courses)
            level=courses-row
            position=s*columns+.43*(row%2)+.12*np.sin(row*2.7)
            # Periodic warp varies face widths without opening the wrapped seam.
            position+=.135*np.sin(u*max(1,columns//3)+row)
            plate=np.floor(position)
            across=position-plate
            patina=np.sin(plate*2.31+row*1.83)
            lip=.12+.18*(2*abs(across-.50))**3+.024*patina
            face=np.clip((level-lip)*19,0,1)*np.clip((.50-abs(across-.5))*23,0,1)
            convex=.25*edge(across-.33,.24)+.11*edge(level-.62,.32)
            casting=.82+convex+.068*patina+.20*rough
            bronze=np.array((169,103,54))*(casting*(light+.53*glint))[...,None]
            bronze*= (1-.37*edge(level-lip-.043,.052))[...,None]
            bronze+=np.array((81,65,39))*(edge(level-.938,.049)+.39*edge(across-.068,.032))[...,None]
            rgb=mix(np.array((65,43,37))*(.94+.28*rough)[...,None],bronze,face)
            for hole in (.24,.73):
                eye=edge(across-hole,.055)*edge(level-.31,.052)
                rgb*= (1-.73*eye)[...,None]
                lace=across-hole-(level-.31)*(.33 if hole<.5 else -.33)
                span=np.clip((.34-level)*29,0,1)
                rgb=mix(rgb,np.array((155,95,57)),edge(lace,.034)*span)
                rgb=mix(rgb,np.array((234,178,98)),edge(lace+.013,.013)*span*.80)
        elif mat in {"scale","lamella"}:
            row=t*3.8
            col=s*17+np.floor(row)*.5
            rim=np.mod(row,1)-.18-.20*np.cos(2*np.pi*col)
            rgb*= (1-.32*edge(rim,.07)+.19*edge(rim-.11,.09)-.19*edge(np.sin(np.pi*col),.14))[...,None]
        if mat=="plate":
            flute=np.cos(u*(6 if kit.solar else 4))**8
            rgb*= (1+.13*flute-.13*edge(t-.10,.043))[...,None]
        pins=edge(np.sin(u*(7 if kit.solar else 5)),.16)*(edge(t-.22,.037)+edge(t-.78,.037))
        rgb=mix(rgb,trim,np.clip(pins*.88,0,1))
        if mat=="lamella":
            edging=np.clip((.23-t)*13,0,1)+.76*edge(np.sin(np.pi*s),.17)
            rgb=mix(rgb,np.array(kit.cloth),np.clip(edging,0,1))
        if mat=="cuirass":
            ridge=edge(x,.007)*front
            rgb*= (1+.19*ridge-.16*edge(abs(x)-.013,.006)*front)[...,None]
            inlay=edge(abs(x)-(.024+.21*abs(y-1.35)),.0032)*front
            rgb=mix(rgb,np.array(kit.cloth),inlay*.93)
    else:
        hide=mat in {"leather","belt","pouch"}
        base=kit.leather if hide else kit.lining if mat in {"lining","stole"} else kit.cloth
        grain_value=grain("boot" if hide else "quilt",xyz,normal)
        rgb=np.array(base)*(light+.63*grain_value)[...,None]
        if mat in {"cloth","lining","stole","robe"}:
            fold=.08*np.cos(u*6+3*t)+.10*np.maximum(0,ny)
            weave=.016*np.cos(920*y+.6*np.sin(240*x))
            rgb*=(1+fold+weave)[...,None]
        if mat=="leather":
            d=(xyz[...,1]+.47*xyz[...,0])/.046
            e=(xyz[...,1]-.47*xyz[...,0])/.046
            channel=np.minimum(abs(d-np.rint(d)),abs(e-np.rint(e)))
            rgb*=(1-.21*edge(channel,.066)+.07*edge(channel-.12,.06))[...,None]
        if mat in {"belt","pouch"}:
            rgb+=trim*(.32*edge(t-.14,.035)*(.3+.7*(np.cos(34*u)>.18)))[...,None]
    hem=edge(t-.063,.033)+.63*edge(t-.144,.017)
    if mat in {"stole","lining","robe","coat"}:
        line=edge(s-.068,.028)+edge(s-.932,.028)
        hem=np.maximum(hem,line)
        marks=edge(t-.22,.05)*np.maximum(0,np.cos(u*(3 if kit.solar else 2)))**5
        rgb=mix(rgb,trim,marks*.72)
    rgb=mix(rgb,trim,np.clip(hem*.77,0,1))
    if p.material=="bodice" and mat in {"cloth","leather","scale","plate","cuirass"}:
        rx=x/.056
        ry=(y-1.304)/.057
        r=np.hypot(rx,ry)
        if kit.solar:
            badge=edge(r-.54,.081)+edge(r-.86,.09)*np.maximum(0,np.cos(8*np.arctan2(ry,rx)))**3
        else:
            badge=np.clip((.92-r)*16,0,1)*np.clip((np.hypot(rx-.34,ry-.19)-.75)*16,0,1)
        device=np.array(kit.cloth) if mat in {"plate","cuirass","scale"} else trim
        rgb=mix(rgb,device,np.clip(badge*front,0,1))
    return rgb
