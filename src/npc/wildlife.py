"""Sculpted orbital rims, hooked jaws and broad four-panel wings; anatomically placed hide markings."""
import sys
from math import pi
import numpy as np
import fauna
from surfaces import Patch
from sculpt import fixed,hinge

def orbit(direction,kind):
    x,y,z=np.moveaxis(direction,-1,0)
    angle=np.arctan2(abs(x),z)
    centre=.66 if kind=="ripple_breath" else .87
    height=.47 if kind=="ripple_breath" else .22
    aperture=.10 if kind in {"ripple_breath","slab_fall"} else .13 if kind=="ridge_charge" else .17
    return (angle-centre)/.33,(y-height-.095*(angle-centre))/aperture

def sculpt(c):
    key=c.key
    face=next(p for p in c.patches if p.material=="face")
    lo,hi=face.xyz.min((0,1)),face.xyz.max((0,1))
    center=(lo+hi)/2;radius=(hi-lo)/2
    # One continuous skull surface includes the eyelids, brow shelf and concave orbit.
    c.patches=[p for p in c.patches if p.material not in {"eye","face"}]
    if key=="hollow-warden":
        c.patches=[p for p in c.patches if not (p.material in {"socket","ember"} and p.xyz[...,1].mean()>1.85)]
    az,el=np.meshgrid(np.linspace(-pi,pi,49),np.linspace(-1.54,1.54,25))
    unit=np.stack((np.cos(el)*np.sin(az),np.sin(el),np.cos(el)*np.cos(az)),-1)
    u,v=orbit(unit,c.animal.special);rr=np.sqrt(u*u+v*v)
    relief=-.15*np.exp(-2.1*rr**2)+.082*np.exp(-((rr-1.06)/.33)**2)+.087*np.exp(-((v-1.07)/.50)**2-u*u)
    coords=center+unit*radius*(1+relief[...,None])
    if key=="pool-drake":
        coords[...,1]+=.033*np.exp(-((abs(unit[...,0])-.65)/.26)**2)*np.maximum(unit[...,1],0)
    c.patches.append(Patch("skull",coords,unit,fixed(c.index['skull']),True,(True,True),3.8,3))
    if key=="pool-drake":
        c.patches=[p for p in c.patches if p.material not in {"snout","throat","nostril"}]
        # The upper profile falls away from the brow to a downturned beak; a deep, separately articulated-looking jaw supports the fangs.
        for material,rings in (("upper-jaw",[(.91,.744,.194,.142),(1.022,.749,.183,.144),(1.13,.741,.129,.106),(1.213,.709,.088,.082),(1.259,.662,.044,.049),(1.251,.629,.016,.017)]),
                ("jaw",[(.911,.627,.171,.085),(1.034,.619,.144,.076),(1.133,.629,.105,.049),(1.198,.643,.060,.026)])):
            cross=np.linspace(-pi,pi,17)
            rows=np.asarray([np.stack((rx*np.sin(cross),y+ry*np.cos(cross),np.full_like(cross,z)),axis=-1) for z,y,rx,ry in rings])
            rows=rows[:,::-1].copy() if np.cross(rows[0,1]-rows[0,0],rows[1,0]-rows[0,0])@(rows[0,0]-rows[0,:-1].mean(0))<0 else rows
            c.patches.append(Patch(material,rows,rows,fixed(c.index['skull']),True,(True,True),3.5,3))
        for side in (-1,1):
            c.tube("skull","brow",[(side*.177,.783,1.055),(side*.192,.849,.952),(side*.244,.918,.802),(side*.28,.947,.696)],[(.043,.044),(.062,.056),(.052,.042),(.008,.009)],2.6,12)
            for z,x in ((1.069,.143),(1.119,.117),(1.172,.092)):
                c.point("skull","fang",(side*x,.693,z),(side*(x+.007),.617,z+.013),.021,1.8)
    if key=="slateback-boar":
        c.patches=[p for p in c.patches if p.material not in {"snout","nostril","horn"}]
        c.tube("skull","tusk-snout",[(0,.458,.651),(0,.452,.734),(0,.446,.805),(0,.451,.837)],
               [(.127,.11),(.128,.093),(.114,.081),(.108,.076)],2.8,16)
        for side in (-1,1):
            # Start inside the narrowest muzzle ring even at the far
            # mesh. Both the socket and the tip turn with the skull.
            c.tube("skull","horn",[(side*.034,.444,.718),(side*.149,.417,.780),
                                   (side*.221,.478,.857),(side*.256,.562,.896)],
                   [(.047,.036),(.043,.031),(.025,.017),(.004,.003)],1.7,10)
            c.lobe("skull","nostril",(side*.054,.462,.840),(.022,.022,.009),2,10,2)
    if key=="waxwing-moth":
        c.patches=[p for p in c.patches if p.material!="wing"]
        for side in (-1,1):
            for j in (0,1):
                # Leading edge, scalloped margin and swept hindwing are actual mesh contours.
                stations=((.043,.16,.025),(.19,.265,-.041),(.39,.387,-.103),(.55,.417,-.057),(.644,.361,.063),(.731,.419,.281)) if j==0 else (
                          (.045,-.02,-.112),(.15,-.008,-.247),(.31,-.037,-.342),(.42,-.072,-.434),(.48,-.098,-.301),(.51,-.116,-.221))
                sections=[]; rest=[]
                for x,front,back in stations:
                    a=np.linspace(-pi,pi,13)
                    z=(front+back)*.5+(front-back)*.5*np.cos(a)
                    lift = .56*x if j==0 else .16*x
                    y=fauna.HOVER+.329+lift+1.03*(z-(.08 if j==0 else -.08))-.14*x*x+.024*np.sin(a)
                    sections.append(np.stack((np.full_like(a,side*x),y,z),-1))
                    # The paint uses X and Z. The Y channel controls spanwise flex.
                    rest.append(np.stack((np.full_like(a,x),np.full_like(a,x),z),-1))
                xyz=np.array(sections);refs=np.array(rest)
                if side>0:xyz=xyz[:,::-1].copy();refs=refs[:,::-1].copy()
                base=c.index[f"wing_{side}_{j}"]
                skin=hinge(base,c.index[f"tip_{side}"],.55,.112) if j==0 else fixed(base)
                c.patches.append(Patch("forewing" if j==0 else "hindwing",xyz,refs,skin,True,(True,True),3.2,3))

def mix(a,b,weight):
    return np.asarray(a)+(np.asarray(b)-np.asarray(a))*np.clip(weight,0,1)[...,None]
def smooth(a,b,x):
    q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
def rand(i,j):
    return np.mod(np.sin(i*127.1+j*311.7)*43758.5453,1)
def hairs(u,v,rough):
    # Each staggered cell holds one tapered brush mark; length and value differ by fibre.
    i=np.floor(u);j=np.floor(v+.37*i)
    a=u-i-.20-.58*rand(i,j); b=(v+.37*i)%1
    mark=np.exp(-((a+.16*(b-.5))/(.10+.16*np.sin(pi*b)))**2)*np.sin(pi*b)**.8
    return mark*(rand(j-19,i+7)-.43)*rough
def stone(x,y,z,n):
    u=x*4.6+z*2.1;v=y*4.4-z*2.4
    i=np.floor(u);j=np.floor(v);a=np.full_like(u,20.);b=a.copy()
    for di in (-1,0,1):
        for dj in (-1,0,1):
            dx=i+di+.13+.74*rand(i+di,j+dj)-u;dy=j+dj+.15+.7*rand(j+dj,i+di-3)-v
            dd=dx*dx+dy*dy;b=np.minimum(b,np.maximum(a,dd));a=np.minimum(a,dd)
    gap=b-a
    rgb=mix((65,72,72),(144,139,119),.50+.28*n[...,1]+.14*n[...,0])
    rgb=mix((39,43,40),rgb,smooth(.007,.055,gap))
    rgb=mix(rgb,(157,150,124),.30*np.exp(-((gap-.083)/.033)**2))
    moss=smooth(.32,.82,.45*n[...,1]+.39*np.cos(3.8*x+2*z)+.34*np.sin(7.3*z-4*y)+.18*np.cos(9*y+1.1*x))
    return mix(rgb,(76,90,46),moss*(.84+.14*rand(np.floor(147*x+30*z),np.floor(168*y))))
def eye(rgb,p,rest,kind):
    u,v=orbit(rest,kind);rad=np.sqrt(u*u+v*v)
    rgb=mix(rgb,(38,35,32),.68*np.exp(-((rad-.84)/.30)**2))
    lens=np.maximum(0,1-u*u)*.73+np.maximum(0,1-abs(u))*.15
    opening=(1-smooth(lens-.09,lens+.04,abs(v)))*(1-smooth(.85,1.05,abs(u)))
    iris=(160,191,154) if kind=="ripple_breath" else (224,170,74) if kind!="slab_fall" else (241,179,80)
    lens_rgb=mix((60,51,36),iris,np.exp(-1.4*(u*u+v*v)))
    pupil=(u/(.19 if kind in {"ripple_breath","feint"} else .34))**2+(v/.67)**2
    lens_rgb=mix(lens_rgb,(16,25,24),1-smooth(.61,1.03,pupil))
    lens_rgb=mix(lens_rgb,(252,235,195),np.exp(-((u+.24)/.105)**2-((v-.25)/.14)**2))
    return mix(rgb,lens_rgb,opening)
def paint(animal,p,s,t,rest,xyz,n):
    k=animal.special;m=p.material
    x,y,z=np.moveaxis(xyz,-1,0); nx,ny,nz=np.moveaxis(n,-1,0)
    light=.91+.17*ny+.07*nz-.05*nx
    if m in {"forewing","hindwing"}:
        u,_,v=np.moveaxis(rest,-1,0)
        leading=.23+.22*u if m=="forewing" else -.014-.22*u
        margin=smooth(.15,.56,u)
        # Dark velvet margins, pale traverse and paired blue-green eyes.
        rgb=mix((48,32,61),(175,83,47) if m=="forewing" else (114,56,65),.19+.79*margin)
        scale=u+(.13 if m=="hindwing" else 0)
        edge=smooth(.533,.575,scale+.021*np.cos(37*v))
        rgb=mix(rgb,(38,29,52),edge)
        dots=np.exp(-((scale-.618)/.024)**2)*smooth(.06,.75,np.sin(59*v+6*u))
        rgb=mix(rgb,(238,213,155),dots)
        band=v+.19*np.cos(3.9*u)+.14*u
        rgb=mix(rgb,(42,29,49),.94*np.exp(-((band-.174)/.042)**2))
        rgb=mix(rgb,(252,220,139),.98*np.exp(-((band-.223)/.032)**2))
        for i in range(4):
            line=leading-(.20+.25*i)*u
            rgb=mix(rgb,(89,61,48),.42*np.exp(-((v-line)/.0046)**2))
        ux,vy=(.47,.176) if m=="forewing" else (.34,-.21)
        r=np.sqrt(((u-ux)/.112)**2+((v-vy)/.09)**2)
        rgb=mix(rgb,(239,210,135),1-smooth(.93,1.03,r))
        rgb=mix(rgb,(66,55,62),1-smooth(.70,.82,r))
        rgb=mix(rgb,(87,211,198),1-smooth(.41,.56,r))
        return rgb*(.98+hairs(u*148,v*123,.12))[...,None]
    if m in {"horn","claw","fang"}:
        rgb=mix((97,68,41),(223,206,151),t*.64+.2+.15*np.maximum(ny,0))
        if m=="horn":rgb*= (1-.19*np.exp(-(((t*12)%1-.12)/.095)**2))[...,None]
    elif m=="nostril" or m=="socket":rgb=np.broadcast_to((42,40,36),xyz.shape)
    elif m=="ember":rgb=mix((185,108,42),(254,213,121),np.maximum(nz,0))
    elif k=="slab_fall":rgb=stone(x,y,z,n)
    elif k in {"feint","shoulder_rush","ridge_charge"}:
        # Bristles lie back along the flank; the leg coat falls towards the hoof.
        du=(x*1.5+y*1.2)*47;dv=z*24-y*7
        if m in {"leg","foot","ruff"}:du=(x+.38*z)*100;dv=y*45
        hair=hairs(du,dv,.32)+hairs(du*.51+.19,dv*.60,.19)
        if k=="feint":
            rgb=mix((148,62,34),(198,107,54),.38+.36*ny+.17*nz)
            bib=smooth(-.06,-.73,ny)*.65
            if m in {"ruff","cheek"}:bib=.48+.47*smooth(.34,-.62,ny)
            if m=="tail":bib=smooth(.59,.83,t) if z.mean()<-.40 else 0.
            if m in {"foot","leg","ear"}:rgb=mix(rgb,(50,43,39),.68 if m!="ear" else .40+.48*t)
            rgb=mix(rgb,(228,203,157),bib)
        elif k=="shoulder_rush":
            saddle=smooth(.2,.86,ny)*smooth(.41,-.25,z)
            rgb=mix((83,58,44),(150,151,133),saddle*.91)
            if m=="tusk-snout":rgb=mix((109,75,63),(163,121,98),.46+.28*ny)
            if m in {"crest","bristle"}:rgb=mix((67,57,49),(171,164,140),t)
            if m in {"leg","foot"}:rgb=mix(rgb,(48,43,38),.58)
        else:
            rgb=mix((147,134,112),(217,207,174),.40+.45*ny)
            if m in {"skull","leg","foot","ruff"}:rgb=mix((72,64,57),(155,137,115),.40+.35*ny)
            if m=="hide":hair+=hairs(du*.44+2,dv*.55,.40)
        light+=hair
    elif k=="ripple_breath":
        row=y*33+z*3;col=z*30+abs(x)*12+.50*np.floor(row)
        half=(col%1-.5);edge=(row%1)-(.59+.79*half**2)
        rgb=mix((34,82,80),(79,143,127),.44+.43*ny+.09*np.cos(z*5))
        if m in {"throat","jaw","fin","crest"}:rgb=mix(rgb,(166,153,93),.54+.21*t)
        if m=="jaw":rgb=mix(rgb,(44,39,36),smooth(.4,.8,ny)*.83)
        light+=.21*np.exp(-((edge+.11)/.10)**2)-.26*np.exp(-(edge/.065)**2)+.17*np.maximum(0,.65*ny+.75*nz)**7
    elif k=="shell_brace":
        rgb=mix((64,65,51),(146,90,55),.35+.44*ny+.12*nz)
        if m=="shell":
            rgb=mix((73,53,43),(175,111,67),.28+.62*np.maximum(ny,0))
            rim=np.minimum(t,1-t)
            rgb=mix(rgb,(221,172,96),.7*np.exp(-((rim-.13)/.04)**2))
            light+=.18*np.maximum(0,ny*.84+nz*.44)**8
        elif m in {"foot","leg"}:rgb=mix((69,54,43),(154,113,70),.55*t)
    elif k=="bank_leap":
        rgb=mix((167,165,97),(57,116,82),smooth(-.68,.64,ny))
        stripe=np.abs(abs(x)-(.095+.028*np.cos(8*z)))
        rgb=mix(rgb,(201,179,86),.78*np.exp(-(stripe/.016)**2)*smooth(.0,.63,ny))
        for i in range(6):
            cx=.032+.039*(i%3);cz=-.17+.064*i
            d=((abs(x)-cx)/.016)**2+((z-cz)/.025)**2
            rgb=mix(rgb,(57,82,62),.75*np.exp(-d)*smooth(.1,.59,ny))
        light+=.28*np.maximum(0,ny*.8+nz*.55)**9
    else:
        rgb=mix((100,73,59),(203,165,100),.37+.33*ny)
        light+=hairs(x*120+y*80,z*89,.16)
    rgb=rgb*light[...,None]
    return eye(rgb,p,rest,k) if m=="skull" else rgb
if __name__=="__main__":fauna.build(sys.argv[1],sys.modules[__name__])
