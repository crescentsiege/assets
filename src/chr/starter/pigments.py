"""Project original faces and tailoring studies onto each body's six UV layouts."""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image
from diffuse import mix, sample
from surfaces import unit


@lru_cache
def panel(sheet, index):
    columns = 4 if sheet == "faces" else 2
    with Image.open(Path(__file__).with_name("paint") / (sheet + ".png")) as source:
        w, h = source.size
        row, col = divmod(index, columns)
        return np.array(source.convert("RGB").crop((col*w//columns+3, row*h//2+3,
                                                   (col+1)*w//columns-3, (row+1)*h//2-3)))


def read(source, u, v):
    x = np.clip(u, 0, 1)*(source.shape[1]-1)
    y = np.clip(v, 0, 1)*(source.shape[0]-1)
    i, j = x.astype(int), y.astype(int)
    right, below = np.minimum(i+1, source.shape[1]-1), np.minimum(j+1, source.shape[0]-1)
    fu, fv = (x-i)[..., None], (y-j)[..., None]
    return (source[j,i]*(1-fu)+source[j,right]*fu)*(1-fv)+(source[below,i]*(1-fu)+source[below,right]*fu)*fv


def mirror(x):
    return 1-np.abs(np.mod(x,2)-1)


def grain(material,xyz,normal):
    """Sample original material grain in metres across the three projection planes."""
    x,y,z=np.moveaxis(xyz,-1,0)
    weight=np.maximum(.001,np.abs(normal))**4
    weight/=weight.sum(axis=-1,keepdims=True)
    lum=0
    for axis,(h,v) in enumerate(((z,y),(x,z),(x,y))):
        rgb=sample(material,.07+.86*mirror(h*4.8+.26),.07+.86*mirror(v*4.8-.41))
        lum+=rgb.mean(-1)*weight[...,axis]
    return np.clip((lum-86)/140,-.44,.60)


def edge(x,width):
    return np.exp(-(x/width)**2)


def colour(body,p,s,t,rest,xyz,n):
    mat=p.material
    x,y,z=np.moveaxis(rest,-1,0)
    theta=(2*s-1)*np.pi
    facing=np.cos(theta)
    solar=body.cloth>=2
    face=panel("faces",max(0,body.face))
    if body.face<0:
        skin=sample("face",.32+.034*np.sin(theta),.60+.025*t)
    else:
        skin=read(face,.16+.042*np.sin(theta),.50+.058*t)
    if mat=="face":
        heights=[1.528,1.548,1.582,1.621,1.664,1.699,1.732,1.800]
        if body.face<0:
            v=np.interp(y,heights,[.951,.91,.733,.604,.399,.22,.077,.003])
            portrait=sample("face",.502+.391*x/.088,v)
        else:
            i=body.face
            v=np.interp(y,heights,[.982,.905,(.69,.71,.70,.72,.70,.74,.75)[i],
                                   (.51,.54,.53,.55,.53,.56,.58)[i],
                                   (.245,.29,.27,.29,.24,.27,.26)[i],.105,.016,.002])
            portrait=read(face,.50+.47*x/(.103 if body.beast else .094),v)
        rgb=mix(skin,portrait,np.clip((facing+.03)*2.9,0,1))
        # The portrait ends at the hairline. The vault gets skin and short
        # hide grain sampled in metres instead of a stretched forehead texel.
        scalp=skin*(1+.14*grain("boot",xyz,n)+.08*n[...,1])[...,None]
        scalp=mix(scalp,np.array((140,104,72) if body.beast else (162,115,83)),.12*np.ones_like(t))
        rgb=mix(rgb,scalp,np.clip((y-1.704)/.045,0,1))
        if body.beast:
            # Light the top of the bridge and the two whisker beds separately.
            bridge=edge(x,.026)*edge(y-1.653,.037)
            sides=edge(abs(x)-.041,.014)*edge(y-1.637,.038)
            jowl=edge(abs(x)-.033,.025)*edge(y-1.599,.013)
            reach=np.clip((z-.082)*9,0,1)
            hide=skin*(1.03+.19*grain("boot",xyz,n))[...,None]
            rgb=mix(rgb,hide,reach*edge(y-1.612,.046)*.96)
            rgb*=(1+reach*(.40*bridge-.40*sides+.23*jowl))[...,None]
            # The pale dorsal stripe narrows toward the pad. The whisker beds
            # turn underneath into a single closed upper lip.
            blaze=edge(x,.010+.008*np.clip((y-1.625)/.05,0,1))*edge(y-1.650,.035)
            buff=np.array((209,156,95) if not body.male else (149,106,70))
            rgb=mix(rgb,buff,reach*(.65*blaze+.48*jowl))
            philtrum=edge(x,.0036)*edge(y-1.601,.009)*reach
            rgb*=(1-.35*philtrum)[...,None]
            seam=edge(y-1.586-.04*abs(x),.0015)*reach
            rgb*=(1-.22*seam)[...,None]
        else:
            # End the painted lip line at the corners, before the cheek turns away.
            cheek=edge(y-1.584,.014)*np.clip((abs(x)-.024)/.023,0,1)*np.maximum(facing,0)
            rgb=mix(rgb,skin,cheek*.72)
            # Receding roots only inside the lock envelope, with an irregular hairline.
            line=1.666+.152*np.cos(1.13+.63*(1-facing)/2)
            roots=np.array(body.hair_colour)*(.66+.14*np.cos(theta*39+5*t)+.07*np.sin(theta*71))[...,None]
            rgb=mix(rgb,roots,np.clip((y-line-.011-.006*np.sin(9*theta))*95,0,1))
        return rgb*(.93+.07*np.maximum(0,n[...,2]))[...,None]
    if mat in {"neck","ear","foot","toehide","finger"}:
        hollow=edge(s-.49,.26)*edge(t-.54,.30) if mat=="ear" else 0
        rgb=skin*(.87+.09*n[...,1]+.07*n[...,2]-.18*hollow)[...,None]
        if mat=="finger":
            rgb=mix(rgb,np.array((77,51,38)),np.clip((t-.68)*20,0,1))
        if mat=="toehide":
            rgb=mix(rgb,np.array((138,113,76)) if body.beast else skin*1.22,
                    np.clip((t-.67)*8,0,1)*np.clip((n[...,1]+.3)*2,0,1))
        return rgb
    if mat=="nosepad":
        grain_value=grain("boot",xyz,n)
        nostril=edge(abs(x)-.018,.006)*edge(y-1.622,.0037)*np.clip(n[...,2]*2,0,1)
        return np.array((77,52,43))*(.91+.30*grain_value+.34*n[...,1]-.72*nostril)[...,None]
    if mat=="collar":
        return np.array((139,76,43))*(.75+.23*t+.17*grain("quilt",xyz,n))[...,None]
    if mat=="tie":
        return np.broadcast_to(np.array((163,157,140)),xyz.shape)*(.83+.17*n[...,2])[...,None]
    if mat=="horn":
        stone=read(panel("faces",7),.07+.84*s,.06+.89*t)
        ridge=.075*np.sin(t*85+3*np.sin(theta))+.033*np.cos(theta*14)
        return stone*(.56+.44*t+ridge)[...,None]
    if mat in {"strand","plait","fur"}:
        tracks=theta+.32*np.sin(4*t+.4)+.16*t
        strand=.16*np.cos(4*tracks)+.075*np.cos(11*tracks+2*t)+.043*np.sin(27*tracks)
        along=.57+.47*np.sin(np.pi*s)**.65+.16*t+.12*n[...,1]
        rgb=np.array(body.hair_colour)*(along+strand)[...,None]
        if body.hair_cut in {"cascade","queue","braid"}:
            rgb+=np.array((22,17,11))*(np.maximum(0,np.cos(theta*2+.65*np.sin(3*t)))**9)[...,None]
        if mat=="fur":
            rgb*= (.78+.30*t+.09*np.cos(theta*5))[...,None]
        if mat=="plait":
            rgb=mix(rgb,np.array((172,134,70)),edge(t-.12,.031)*.85)
        return rgb

    cloths=[(47,52,88),(46,77,77),(144,58,45),(106,48,39)]
    base=np.array(cloths[body.cloth],dtype=float)
    metal=np.array((184,181,164) if not solar else (213,166,82))
    if mat in {"bodice","sleeve","skirt","skirtside","mantle","sash","sashfall","linen","denim","shin"}:
        if mat=="mantle": base=np.array((178,66,43) if not body.beast else (138,65,43))
        if mat=="denim": base=np.array((47,51,76) if body.elf else (44,46,74))
        if mat=="linen": base=np.array((183,158,115) if body.beast else (202,186,152))
        if mat=="shin": base=np.array((147,117,78) if body.beast else (171,140,99))
        if mat in {"sash","sashfall"}: base=np.array((183,117,45) if body.beast else (204,147,59))
        wear=grain("quilt" if not solar else "forest",xyz,n)
        relief=.68+.22*np.maximum(0,n[...,1])+.22*np.maximum(0,n[...,2])+.16*np.maximum(0,-n[...,0])
        rgb=base*(relief+.58*wear)[...,None]
        if mat in {"bodice","sleeve","skirt","skirtside","mantle"}:
            # Quilted channels and staggered stitches use world-space lengths.
            d=(xyz[...,1]+.44*xyz[...,0]+.25*xyz[...,2])/.046
            e=(xyz[...,1]-.44*xyz[...,0]-.25*xyz[...,2])/.046
            channel=np.minimum(abs(d-np.rint(d)),abs(e-np.rint(e)))
            rgb*=(1-.18*edge(channel,.075)+.055*edge(channel-.14,.08))[...,None]
        if mat in {"mantle","sashfall","sash"}:
            fold=.13*np.cos((s*3 if mat=="sashfall" else t*2.6)*2*np.pi+.55*np.sin(2*theta))
            rgb*= (1+fold)[...,None]
        if mat=="bodice":
            # Front device is painted in physical x/y coordinates on the chest.
            dx=x/.046
            dy=(y-1.301)/.048
            r=np.hypot(dx,dy)
            if solar:
                crest=np.maximum(edge(r-.54,.095),edge(r-.94,.09)*(.35+.65*np.cos(8*np.arctan2(dy,dx))**6))
            elif body.elf:
                crest=edge(abs(dx)-.40*(1-dy*dy),.10)*np.clip((1-abs(dy))*12,0,1)
            else:
                crest=np.clip((.92-r)*14,0,1)*np.clip((np.hypot(dx-.34,dy-.17)-.76)*14,0,1)
            rgb=mix(rgb,metal,np.clip(n[...,2]*2,0,1)*crest*.94)
            if body.key!="human_f":
                painting=read(panel("cloth",body.cloth),.5+x/.40,np.clip((1.45-y)/.505,0,1))
                amount=.78 if not solar else .22
                rgb=mix(rgb,painting,np.clip((n[...,2]-.27)*2.0,0,1)*amount)
            if body.key=="human_f":
                old=sample("base",.5+x/.39,np.clip((1.450-y)/.497,0,1))
                rgb=mix(rgb,old,np.clip((n[...,2]-.22)*2.1,0,1)*.89)
        if mat in {"skirt","skirtside","mantle","sash","sashfall","sleeve"}:
            border=(edge(t-.083,.018)+.56*edge(t-.15,.010))
            if mat=="sashfall": border=edge(s-.09,.045)+edge(s-.91,.045)
            if mat=="sleeve": border*=.82
            rgb=mix(rgb,metal,border*.78)
        if mat in {"shin","linen"}:
            frequency=4.8 if mat=="shin" else 3
            pattern=t*frequency+.48*np.sin(theta+.70)
            ridge=np.mod(pattern,1)
            strength=1 if mat=="shin" else .42*np.clip((.68-y)/.18,0,1)
            rgb*= (1+strength*(-.28*edge(ridge-.13,.09)+.16*edge(ridge-.30,.09)))[...,None]
        if mat=="denim":
            seam=edge(abs(np.sin(theta))-.94,.038)
            rgb*= (1+.095*seam+.11*edge(y-.52,.060)*np.maximum(0,n[...,2]))[...,None]
        if mat=="sleeve":
            cuff=np.clip((.25-t)*24,0,1)
            leather=np.array((75,54,48) if not solar else (106,67,44))*(1+.72*wear)[...,None]
            rgb=mix(rgb,leather,cuff*.89)
            rgb+=edge(t-.21,.016)[...,None]*metal*.35
        if mat=="mantle":
            folds=.055*np.cos(7*theta+.6*t)
            rgb*= (1+folds)[...,None]
        if body.beast and mat in {"bodice","mantle"}:
            planes=.22*edge(abs(x)-.109,.064)*edge(y-1.334,.042)
            planes-=.20*edge(x,.023)*edge(y-1.315,.067)
            planes-=.20*edge(y-1.263-.070*abs(x),.015)
            rgb*= (1+planes*np.clip(z/.065,0,1))[...,None]
        return rgb
    leather=np.array((73,54,44) if not body.elf else (65,54,48))
    if mat=="welt": leather=np.array((52,39,33))
    if mat=="accent": leather=np.array((97,66,39))
    if mat in {"strap","anklet"}: leather=np.array((70,42,38))
    wear=grain("boot",xyz,n)
    polish=.11*np.maximum(0,n[...,1])+.06*n[...,2]
    rgb=leather*(.96+.98*wear+polish)[...,None]
    if mat in {"toe","boot","bootlip","strap"}:
        rgb+=(edge(t-.18,.06)+.55*edge(t-.82,.05))[...,None]*np.array((28,22,14))
        rgb*= (.82+.22*np.maximum(n[...,2],0)+.14*np.maximum(n[...,1],0))[...,None]
    if mat in {"strap","anklet"}:
        rgb+=edge(t-.13,.035)[...,None]*np.array((110,79,39))
    if mat in {"boot","bootlip","strap","palm","accent"}:
        seam=edge(t-.087,.031)+.73*edge(t-.89,.025)
        stitch=.40+.60*(np.cos(42*theta)>.15)
        rgb+=seam[...,None]*stitch[...,None]*np.array((69,49,28))
    return rgb


def interpolate(values,row,col,h,v):
    h=h[...,None]
    v=v[...,None]
    return ((1-h)*values[row,col]+h*values[row,col+1])*(1-v)+((1-h)*values[row+1,col]+h*values[row+1,col+1])*v


def bake(path,body,patches,rects,painter=colour):
    canvas=np.zeros((512,512,3),dtype=np.uint8)
    for i,p in enumerate(patches):
        for j,_ in enumerate(p.bounds()):
            x,y,w,h,rot=rects[i,j]
            yy,xx=np.mgrid[-3:h+3,-3:w+3]
            a=np.clip(xx/max(1,w-1),0,1)
            b=np.clip(yy/max(1,h-1),0,1)
            u,v=(1-b,a) if rot else (a,b)
            if j:
                # End discs get the material from the corresponding terminal
                # cross section. Their UVs are planar and independent of the side.
                end=(j==2 or not p.ends[0])
                u=(np.arctan2(u-.5,v-.5)/(2*np.pi)+.5)%1
                v=np.full_like(u,float(end))
            row=np.clip(np.searchsorted(p.v,v)-1,0,p.nrow-1)
            t=(v-p.v[row])/(p.v[row+1]-p.v[row])
            boundary=p.ring_u[row]*(1-t[...,None])+p.ring_u[row+1]*t[...,None]
            if j:
                u=boundary[...,0]+u*(boundary[...,-1]-boundary[...,0])
            col=np.clip((u[...,None]>=boundary).sum(axis=-1)-1,0,p.ncol-1)
            left=np.take_along_axis(boundary,col[...,None],axis=-1)[...,0]
            right=np.take_along_axis(boundary,(col+1)[...,None],axis=-1)[...,0]
            s=np.clip((u-left)/np.maximum(right-left,1.e-10),0,1)
            args=[interpolate(array,row,col,s,t) for array in (p.rest,p.xyz,p.normals)]
            rgb=painter(body,p,(col+s)/p.ncol,(row+t)/p.nrow,*args[:2],unit(args[2]))
            canvas[y-3:y+h+3,x-3:x+w+3]=np.clip(np.rint(rgb),0,255).astype(np.uint8)
    Image.fromarray(canvas).save(path,compress_level=9)
