"""Paint a guarded close overlay and four distant records per side."""
import numpy as np
from PIL import Image


def bake(path,cover,surface):
    # Each 2 m cell maps six texels. A guard texel on either side repeats
    # the neighbouring sample across the edges of each cell.
    axis = np.arange(960)
    pos = 2*(axis//8+(axis%8-.5)/6)
    x,z = np.meshgrid(pos,pos)
    tint,amount = surface(x,z,cover(x,z))
    patch = np.dstack((tint,255*amount))
    image = Image.new("RGBA",(4096,4096))
    image.paste(Image.fromarray(np.uint8(np.rint(np.clip(patch,0,255)))),(0,0))
    image.save(path)


def distance_paint(mats,cover,surface,*,span=256,extent=480):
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
        image[i:i+len(x)] = np.uint8(np.rint(255*np.clip(rgb,0,1)**(1/2.2)))
    t = np.arange(2048)
    guarded = t//512*510+t%512
    return image[np.ix_(guarded,guarded)]
