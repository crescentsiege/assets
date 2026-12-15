"""Paint a guarded close overlay and four distant records per side."""
import numpy as np
from PIL import Image


def shade_field(zone, ground, fade_end, width, tint, dry=None, *, tints=None):
    """Match the fade of the close road paint across the wider countryside."""
    from groundshade import shelter

    def sample(x,z):
        d = np.maximum(x,z)
        f = np.clip((fade_end-d)/width,0,1)
        amount = (1-f*f*(3-2*f))*.84*shelter(x,z,zone,1024,ground)
        if dry is not None:
            amount *= dry(x,z)
        if tints is None:
            return amount, np.asarray(tint)
        from .roadside import yards
        wash,cover = yards(zone,x,z,tints)
        if dry is not None:
            mask = dry(x,z)
            wash *= mask[...,None]
            cover *= mask
        alpha = amount+(1-amount)*cover
        rgb = wash*(1-amount[...,None])+np.asarray(tint)*amount[...,None]
        return alpha, rgb/np.maximum(alpha[...,None],1e-9)

    return sample


def field_overlay(path, patch, field):
    # Six samples per 2 m cell plus a copy of each neighbour.
    # Composite over the old road paint before copying edge texels.
    axis = (np.arange(3074)-.5)/3
    texels = np.zeros((3074,3074,4),np.uint8)
    for j in range(0,len(axis),96):
        x,z = np.meshgrid(axis,axis[j:j+96])
        shade,tint = field(x,z)
        strip = texels[j:j+len(x)]
        strip[...,:3] = np.where((shade>0)[...,None],np.rint(np.clip(tint,0,255)),0)
        strip[...,3] = np.uint8(np.rint(255*shade))
    # Retain the first and last guards of the close patch, and take
    # only the six interior samples of its other cells.
    inner = np.arange(720)
    take = np.r_[0,inner//6*8+inner%6+1,959]
    pigment = patch[np.ix_(take,take)]
    x,z = np.meshgrid(axis[:722],axis[:722])
    alpha,tint = field(x,z)
    paint = pigment[...,3]/255*(1-alpha)
    total = paint+alpha
    colour = pigment[...,:3]*paint[...,None]+tint*alpha[...,None]
    use = alpha>0
    pigment[use,:3] = colour[use]/total[use,None]
    pigment[...,3] = 255*total
    texels[:722,:722] = np.uint8(np.rint(np.clip(pigment,0,255)))
    t = np.arange(4096)
    i = t//8*6+t%8
    Image.fromarray(texels[np.ix_(i,i)]).save(path)


def bake(path,cover,surface,*,field=None):
    # Each 2 m cell maps six texels. A guard texel on either side repeats
    # the neighbouring sample across the edges of each cell.
    axis = np.arange(960)
    pos = 2*(axis//8+(axis%8-.5)/6)
    x,z = np.meshgrid(pos,pos)
    tint,amount = surface(x,z,cover(x,z))
    patch = np.dstack((tint,255*amount))
    if field is not None:
        return field_overlay(path,patch,field)
    image = Image.new("RGBA",(4096,4096))
    image.paste(Image.fromarray(np.uint8(np.rint(np.clip(patch,0,255)))),(0,0))
    image.save(path)


def distance_paint(mats,cover,surface,*,span=256,extent=480,field=None):
    # Four records along a side. Sample the colour mixture in linear light
    # and leave terrain lighting to the viewer.
    axes = (np.arange(2042)-.5)*span/510
    image = np.empty((2042,2042,3),dtype=np.uint8)
    tiles = []
    for pixels in mats:
        rgb = Image.fromarray(pixels).resize((64,64),Image.Resampling.BOX)
        tiles.append((np.mean((pixels/255)**2.2,axis=(0,1)),(np.asarray(rgb)/255)**2.2))
    for i in range(0,len(axes),96):
        x,z = np.meshgrid(axes,axes[i:i+96])
        mix = np.maximum(0,cover(x,z))**3
        mix /= np.maximum(.0001,mix.sum(axis=2,keepdims=True))
        ix = np.floor(15*x+4*np.cos(.63*z)).astype(int)%64
        iz = np.floor(15*z+5*np.sin(.94*x)).astype(int)%64
        rgb = np.zeros((*x.shape,3))
        for k,(mean,tile) in enumerate(tiles):
            if mix[...,k].any():
                rgb += mix[...,k,None]*(.29*mean+.71*tile[iz,ix])
        rgb *= (1+.095*np.sin(3.65*x+z*4.2)*np.cos(z*5.2-x*3.7))[...,None]
        if i<extent:
            u,v = x[:,:extent],z[:,:extent]
            tint,amount = surface(u,v,cover(u,v))
            rgb[:,:extent] = rgb[:,:extent]*(1-amount[...,None])+(tint/255)**2.2*amount[...,None]
        if field is not None:
            amount,tint = field(x,z)
            shade = amount[...,None]
            rgb = rgb*(1-shade)+(tint/255)**2.2*shade
        image[i:i+len(x)] = np.uint8(np.rint(255*np.clip(rgb,0,1)**(1/2.2)))
    t = np.arange(2048)
    guarded = t//512*510+t%512
    return image[np.ix_(guarded,guarded)]
