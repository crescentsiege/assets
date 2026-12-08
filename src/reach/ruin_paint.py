"""Paint the circumference of the watchtower as one wall, from its damp foot to its crown."""
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

from building_paint import swatch, sample, image

WIDTH, WALL = 2048, 928


def tower_atlas():
    rng=np.random.default_rng(641)
    scan=swatch(1,1)
    v,u=np.mgrid[0:WALL,0:WIDTH]
    mortar=sample(scan,u/307,v/241).mean(axis=2)
    base=np.stack((.24*mortar+61,.22*mortar+61,.20*mortar+53),axis=2)
    atlas=image(base)
    # Stagger each course. Course boundaries share the same wavering mortar bed.
    levels=[0]
    while levels[-1]<WALL:
        levels.append(levels[-1]+int(rng.integers(37,64)))
    def bed(x,level):
        return int(level+3*np.sin(2*np.pi*x/WIDTH*6+level)+1.7*np.sin(2*np.pi*x/WIDTH*15+.1*level))
    for upper,lower in zip(levels,levels[1:]):
        stones=int(rng.integers(17,23))
        widths=rng.uniform(.58,1.56,stones)
        widths=np.rint(np.cumsum(widths/widths.sum()*WIDTH)).astype(int)
        origin=int(rng.integers(-110,-8))
        for left,right in zip([origin,*list(widths[:-1]+origin)],widths+origin):
            w=int(right-left); h=lower-upper+12
            vv,uu=np.mgrid[0:h,0:w]
            tone=rng.uniform(.82,1.14)
            # Select a fresh fragment of the original weathered face for each block.
            tex=sample(scan,float(rng.random())+uu/600,float(rng.random())+vv/570)
            grey=tex.mean(axis=2,keepdims=True)
            tex=(.60*tex+.4*grey)*tone
            top=bed(left,upper)-upper+6
            bottom=h-6+bed(right,lower)-lower
            chip=int(rng.integers(3,max(5,min(w//3,19))))
            polygon=[(3,top+4),(chip,top+1),(w//2,bed(left+w//2,upper)-upper+7),
                     (w-7,bed(right,upper)-upper+7),(w-2,top+8),(w-3,bottom-6),
                     (w-10,bottom-1),(w//3,bed(left+w//3,lower)-upper+4),(chip,bottom-3),(2,bottom-chip//2)]
            mask=Image.new("L",(w,h))
            ImageDraw.Draw(mask).polygon(polygon,fill=255)
            tile=image(tex); pen=ImageDraw.Draw(tile)
            pen.line(polygon[1:4],fill=tuple(map(int,np.clip(tex.mean((0,1))+23,0,255))),width=2)
            pen.line(polygon[5:9],fill=tuple(map(int,np.clip(tex.mean((0,1))*.66,0,255))),width=3)
            if rng.random()<.19:
                x=int(rng.uniform(.2,.8)*w)
                pen.line([(x,top),(x-3,top+8),(x+4,top+11),(x+1,top+19)],fill=(70,66,53),width=2)
            for offset in (0,WIDTH):
                atlas.paste(tile,(int(left)+offset,upper-6),mask)
    # Long movement cracks cut across several courses and fork as they descend.
    cracks=Image.new("L",atlas.size); pen=ImageDraw.Draw(cracks)
    for x,y,length in ((151,98,201),(669,170,176),(1143,247,203),(1595,52,244),(1854,514,124)):
        points=[(x,y)]
        for step in range(length//10):
            x+=int(rng.integers(-10,8)); y+=int(rng.integers(6,15)); points.append((x,y))
            if step%6==3:pen.line([(x,y),(x+8,y+9),(x+20,y+13)],fill=150,width=2)
        pen.line(points,fill=215,width=3)
    paint=np.asarray(atlas).astype(float)
    alpha=np.asarray(cracks.filter(ImageFilter.GaussianBlur(.45)))[...,None]/255
    paint=paint*(1-.68*alpha)
    growth=np.clip((v/WALL-.68+.09*np.sin(2*np.pi*u/WIDTH*4)+.055*np.sin(u*.047+v*.024))*3.3,0,1)
    lichen=sample(swatch(1,0),u/339,v/297).mean(axis=2)
    moss=growth*np.clip((lichen-52)/118+.2*np.sin(v*.25),0,1)
    paint=paint*(1-.40*growth[...,None])*(1-.62*moss[...,None])+np.array([76,84,46])*.62*moss[...,None]
    canvas=Image.new("RGB",(WIDTH,1024))
    canvas.paste(image(paint))
    y,x=np.mgrid[0:96,0:WIDTH]
    canvas.paste(image(sample(swatch(0,1),y/300,x/580)*.68),(0,WALL))
    return canvas
