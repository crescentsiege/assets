"""Paint coat growth, scaled skin and weathered surfaces on the Bellwater creatures."""
import sys
import numpy as np
import wildlife
from wildlife import mix, rand, smooth, sculpt

def line(delta,width):
    return np.exp(-(delta/width)**2)

def locks(u,v):
    """Stagger broad locks with a dark root, lit tip and narrow parted edge."""
    row=np.floor(v)
    along=v-row
    shift=u+.5*(row%2)
    col=np.floor(shift)
    strand=shift-col-.5
    bend=.34*(rand(col,row)-.5)+.16*np.sin(3.1*along+col)
    width=.47-.38*along
    taper=smooth(0,.14,along)*(1-smooth(.84,1,along))
    body=line(strand-bend,width)
    return taper*(.29*body*(.30+along)-.31*line(strand-bend+width*.81,width*.31))

def paint(animal,p,s,t,rest,xyz,n):
    kind=animal.special
    mat=p.material
    base=wildlife.paint(animal,p,s,t,rest,xyz,n)
    rgb=base.copy()
    x,y,z=np.moveaxis(xyz,-1,0)
    nx,ny,nz=np.moveaxis(n,-1,0)
    if mat in {"nostril","socket","ember","fang","claw"}:
        return rgb
    if kind=="dust_veil" and mat=="hide":
        stripe=.5+.5*np.cos(68*z+2*ny)
        bands=smooth(.21,.74,stripe)*smooth(.025,.19,-z)
        return mix(rgb,(230,190,103),bands*.91)
    if mat=="horn":
        groove=(t*8+.35*np.sin(2*np.pi*s))%1
        shade=.23*line(groove-.36,.14)-.24*line(groove-.15,.09)
        return rgb*(1+shade)[...,None]
    if kind in {"feint","ridge_charge","shoulder_rush"}:
        # Dorsal hair flows tailward; shins, beard and cheek tufts hang.
        span=(x+1.14*y)*14+.66*np.sin(5*z+3*y)
        flow=-z*8-y*2.4+.40*np.sin(5*y)
        if mat in {"leg","foot","cheek","ruff","skull"}:
            span=(x+.55*z)*24+.40*np.sin(11*y)
            flow=-y*11+(2.4 if mat=="skull" else 0)*z
        if kind=="ridge_charge":
            span*=.83
            flow+=.53*np.cos(span*1.7)
        if kind=="shoulder_rush":
            span*=1.35
            flow*=.84
        coat=locks(span,flow)+.49*locks(2.3*span+.7,1.71*flow+1.4)
        rgb=rgb*(1+coat)[...,None]
        if mat in {"hide","skull","cheek","tail"}:
            # Ruff and saddle markings sit beneath the ends of the hair.
            if kind=="feint":
                flank=ny+.26+.16*np.sin(6*z)+.23*coat
                rgb=mix(rgb,(228,191,135),.66*(1-smooth(-.16,.11,flank)))
            elif kind=="shoulder_rush":
                mantle=line(ny-.49-.21*np.sin(z*5)+coat*.38,.24)
                rgb=mix(rgb,(175,158,126),.42*mantle)
            else:
                rgb=mix(rgb,(222,194,151),.45*smooth(.09,.33,coat+.12*ny))
    elif kind=="ripple_breath" or kind=="shell_brace":
        # Overlapping shields curve around each section. Larger crowns towards
        # the spine carry a reflected glint opposite the recessed lower lip.
        row=(y*13-z*3.2) if kind=="ripple_breath" else t*5.5
        col=(z*13+abs(x)*5) if kind=="ripple_breath" else s*11
        row+=.22*np.sin(col*.83)
        a=(col+.5*(np.floor(row)%2))%1-.5
        b=row%1-(.34+.88*a*a)
        rim=line(b,.066)
        sheen=line(b+.13,.09)*line(a+.13,.31)
        rgb=mix(rgb,(18,49,51) if kind=="ripple_breath" else (67,42,39),rim*.76)
        rgb=mix(rgb,(177,217,184) if kind=="ripple_breath" else (228,166,96),sheen*.65)
        rgb*= (1+.16*line(a+.13,.22)*line(b-.27,.23))[...,None]
    elif kind=="dust_veil" and mat in {"forewing","hindwing"}:
        a,_,b=np.moveaxis(rest,-1,0)
        dust=locks(a*89,b*42+3*a)
        veins=line(np.sin(21*b/(.21+a)+2.4*a),.095)*smooth(.12,.4,a)
        rgb*= (1+.76*dust-.22*veins)[...,None]
        flecks=smooth(.79,.98,rand(np.floor(67*a),np.floor(85*b)))
        rgb=mix(rgb,(234,209,151),flecks*.31)
    elif kind=="slab_fall":
        u=x*13+z*8;v=y*16-z*4
        fractures=line(np.sin(u*.7+1.9*np.sin(v*.36)+.28*np.sin(v*2)),.082)
        moss=smooth(.39,.77,ny*.49+.32*np.sin(4.9*x+z)+.38*np.cos(5.2*z-3*y))
        leaf=locks(u*2.5,v*1.8)
        rgb=mix(rgb,(47,48,44),.61*fractures)
        rgb=mix(rgb,(145,154,76),moss*(.32+.65*np.maximum(0,leaf)))
        rgb*=(1+.20*np.sin(u*.61+.69*v)+leaf*.52)[...,None]
    elif kind=="bank_leap":
        row=z*21+y*8
        flank=abs(x)*37+.40*np.sin(13*z)
        a=(flank+.5*np.floor(row))%1-.5;b=row%1-.47
        beads=np.hypot(a/.40,b/.31)
        rgb=mix(rgb,(46,78,62),.45*line(beads-.86,.34)*smooth(-.3,.58,ny))
        rgb=mix(rgb,(209,193,119),.42*line(beads-.51,.35)*smooth(.15,.8,ny))
        gloss=np.maximum(0,.79*ny+.48*nz-.28*nx)**8
        rgb=mix(rgb,(190,213,173),.59*gloss)
    else:
        rgb*= (1+locks((x+y)*47,z*32))[...,None]
    # Preserve the separately painted iris and the shadow of its sculpted lid.
    if mat=="skull":
        u,v=wildlife.orbit(rest,kind)
        weight=1-smooth(.80,1.2,np.hypot(u,v))
        rgb=mix(rgb,base,weight)
    return rgb

if __name__ == "__main__":
    wildlife.fauna.build(sys.argv[1],sys.modules[__name__])
