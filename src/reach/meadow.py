"""Paint cool hollows, sun-bleached grass and clover drifts in Bellwater world space."""
from math import cos, sin, pi
import numpy as np
from PIL import Image, ImageDraw
from groundcover import smooth

COLONIES=((55,35,3.2,2.4),(32,24,4.5,2.7),(81,56,4.1,2.3),
          (103,49,3.5,3.4),(49,59,4,2.3),(19,14,3.6,1.8),(73,30,2.1,2.3),
          (63,25,5.4,3.6),(51,36,5.2,3.7),(42,36,2.7,1.9),
          (68,75,3.7,2.9),(23,23,4,3.8),(20,32,5.3,2.7))


def colonies(x,z):
    drift=np.zeros_like(x,dtype=float)
    for cx,cz,rx,rz in COLONIES:
        distance=((x-cx)/rx)**2+((z-cz)/rz)**2
        drift=np.maximum(drift,smooth(1-distance+.15*np.sin(1.2*x+.8*z)))
    return drift


def pigment(x,z,grass):
    # A diagonal band of dry ground, broken by damp pockets and shorter crosswise strokes.
    field=(.63*np.sin(.110*x+.065*z+.55*np.sin(z*.09))+
           .37*np.cos(.048*x-.15*z))
    sun=smooth((field+.28)/1.22)
    hollow=smooth((.28-field)/1.22)
    # Keep coarse brushwork in the thin overlay so the ground blades remain visible.
    brush=.90+.10*np.cos(2.7*x+1.3*z+.43*np.sin(z*5))
    colony=colonies(x,z)
    bright=sun*.56
    shade=hollow*.62
    clover=colony*.18
    opacity=bright+shade+clover
    rgb=(bright[...,None]*[174,155,74]+shade[...,None]*[32,57,49]+clover[...,None]*[112,142,77])
    rgb/=np.maximum(.001,opacity[...,None])
    return rgb,(.5*np.minimum(.68,opacity)*grass*brush)


def wear(x,z,weights):
    """Shared close and distant wash. Vary patches in metres, across tile joins."""
    from groundcover import ribbon
    from landscape import ROAD, TRAIL
    grass=weights[:,:,:3].sum(2)
    track=weights[:,:,3:7].sum(2)
    woodland=weights[:,:,9]+weights[:,:,4]
    pigment_sum=np.zeros((*x.shape,3))
    cover=np.zeros_like(x,dtype=float)

    def layer(colour,density):
        alpha=np.clip(density,0,1)
        pigment_sum[:]=pigment_sum*(1-alpha[...,None])+np.asarray(colour)*alpha[...,None]
        cover[:]=cover*(1-alpha)+alpha

    base,alpha=pigment(x,z,grass)
    layer(base,alpha)
    loam=(.48*np.sin(.91*x+.64*z+.67*np.sin(1.05*z))+
          .37*np.sin(.56*z-1.34*x)+.23*np.cos(2.3*x+.45*z)+
          .17*np.sin(z*3.1-x*2.3)+.16*np.cos(.33*x+.37*z))
    dapple=.5+.27*np.sin(2.11*x+1.04*z)+.23*np.cos(3.73*z-.89*x)
    damp=smooth((loam-.16)*1.91)
    dry=smooth((-.19-loam)*1.74)
    layer([31,57,30],.58*damp*grass)
    layer([166,142,69],dry*grass*.5)
    layer([102,71,53],grass*smooth((loam-.61)*3.3)*.85)
    layer([46,36,20],woodland*damp*.72)
    layer([155,94,42],woodland*dry*(.27+.38*dapple))
    layer([73,54,34],track*damp*(.46+.26*dapple))
    layer([186,154,102],track*dry*.41)

    # Inset wheel ruts and a gravel crown. Fade through the market and
    # let water collect along sections of the cart track and the forest path.
    road=ribbon(x,z,ROAD)
    path=ribbon(x,z,TRAIL)
    plaza=np.hypot(.82*(x-32),z-36)
    edge=np.minimum(road-2.15,plaza-6.7)+.23*loam
    wheel=road-.84+.09*np.sin(1.32*x+1.05*z)
    strength=(.41+.39*dapple)*(.48+.52*smooth((plaza-3)/5))
    layer([52,36,23],np.exp(-(wheel/.29)**2)*strength)
    layer([202,167,95],np.exp(-(road/.44)**2)*.4*dapple)
    layer([43,32,25],np.exp(-((path-.62)/.32)**2)*.51*(1-dapple*.64))
    layer([49,38,29],np.exp(-((edge+.11)/.51)**2)*(.25+.45*dapple))
    layer([95,105,49],np.exp(-((edge-1.06)/.73)**2)*(.27+.43*dry))
    layer([32,54,27],np.exp(-((path-1.43)/.54)**2)*(.24+.46*damp))
    # The bank follows terrain levels. Wash the first dry shelf dark and
    # cool then let mud, sand and grass show through further up the bank.
    from landscape import ground
    depth=ground(x,z)-1.34
    basin=smooth((24-np.hypot(x-88,z-24))/4)
    band=basin*np.exp(-((depth-.095+.031*loam)/.212)**2)
    layer([35,39,30],band*(.63+.23*dapple))
    layer([72,108,89],basin*smooth(-depth/.22)*.72)
    # Ground beneath eaves and crowns stays cool at every time of day.
    # Retain mottled pools of light under the trees. This is the same
    # field in the close light map and the distant colour atlas.
    from groundshade import shelter
    shade=shelter(x,z)
    dapples=.72+.28*dapple
    layer([26,30,38],shade*dapples*smooth((depth+.15)/.43))
    return pigment_sum/np.maximum(cover[...,None],.00001),cover


def wash(x,z,weights=None):
    """Blend the green into the wider field in the last 18 metres."""
    from groundshade import shelter
    fade=smooth((126-np.maximum(x,z))/18)
    shade=(1-fade)*.84*shelter(x,z,extent=1024)
    tint=np.broadcast_to([26.,30.,38.],(*x.shape,3)).copy()
    if np.any(fade):
        # Only the corner containing the village needs the detailed wash.
        rows,cols=np.nonzero(fade)
        bounds=np.s_[:rows.max()+1,:cols.max()+1]
        if weights is None:
            from groundcover import fields
            local_weights,_=fields(x[bounds],z[bounds])
        else:
            local_weights=weights[bounds]
        pigment,alpha=wear(x[bounds],z[bounds],local_weights)
        local=alpha*fade[bounds]
        total=local+shade[bounds]
        colour=pigment*local[...,None]+tint[bounds]*shade[bounds][...,None]
        blend=tint[bounds]
        blend[:]=pigment
        mix=shade[bounds]>0
        blend[mix]=colour[mix]/total[mix,None]
        shade[bounds]=total
    from zones.roadside import yards
    wash,cover=yards("reach",x,z,([163,132,88],[91,53,43],[88,119,58]))
    use=cover>0
    alpha=shade[use,None]
    total=alpha+(1-alpha)*cover[use,None]
    tint[use]=(tint[use]*alpha+wash[use]*(1-alpha))/total
    shade[use]=total[:,0]
    return tint,shade


def light_map():
    # Each cell owns two samples and repeats one sample of each neighbour.
    # Sample each position once, including a border around the entire map.
    axis=(np.arange(2050)-.5)/2
    pixels=np.empty((2050,2050,4),dtype=np.uint8)
    for j in range(0,len(axis),128):
        x,z=np.meshgrid(axis,axis[j:j+128])
        rgb,alpha=wash(x,z)
        pixels[j:j+len(x),:,:3]=np.uint8(np.rint(np.clip(rgb,0,255)))
        pixels[j:j+len(x),:,3]=np.uint8(np.rint(255*alpha))
    t=np.arange(4096)
    i=t//4*2+t%4
    return Image.fromarray(pixels[np.ix_(i,i)])


def clover_tile(material,seed):
    # Leave a generous unpainted perimeter to preserve the exact eight-way joins.
    rng=np.random.default_rng(seed)
    img=Image.fromarray(material.copy())
    draw=ImageDraw.Draw(img)
    for _ in range(65):
        x,y=rng.uniform(20,235,2)
        blade=float(rng.uniform(4,9)); turn=float(rng.uniform(0,2*pi))
        for i in range(3):
            a=turn+2*pi*i/3
            dx,dy=cos(a)*blade,sin(a)*blade
            leaf=[(x,y),(x+dx-dy*.53,y+dy+dx*.53),(x+1.62*dx,y+1.62*dy),
                  (x+dx+dy*.56,y+dy-dx*.56)]
            draw.polygon(leaf,fill=(64,99,48))
            draw.line((x+.44*dx,y+.44*dy,x+1.28*dx,y+1.28*dy),fill=(151,169,91),width=1)
        if rng.random()<.60:
            draw.line((x,y,x+3,y-8),fill=(92,119,56),width=2)
            for px,py in ((2,-9),(5,-9),(0,-7),(3,-7),(6,-7),(3,-5)):
                tone=int(rng.integers(0,23))
                draw.ellipse((x+px-1,y+py-1,x+px+1,y+py+1),fill=(226-tone,219-tone,178-tone))
    return img
