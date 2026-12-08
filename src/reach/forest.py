"""Build the wind-shaped broadleaves, layered firs and low coppice of the forest verge."""
from math import atan2,cos,sin,pi
from PIL import Image,ImageOps
import numpy as np
from shapes import *

def crown(m,x,y,z,w,h,d,mat,turn):
    start=len(m.positions)
    m.loft([(y-.36*h,x,z,.28*w,.28*d),(y-.16*h,x,z,.84*w,.83*d),
            (y+.11*h,x,z,w,d),(y+.37*h,x+.11*w,z,.74*w,.64*d),
            (y+.53*h,x+.16*w,z+.05*d,.23*w,.21*d)],8,mat)
    for k in range(start,len(m.positions)):
        a,b,c=m.positions[k]
        t=atan2(a-x,c-z)
        factor=1+.11*sin(3*t+turn)+.045*cos(5*t-turn)
        m.positions[k]=(x+(a-x)*factor,b+.10*h*cos(2*t+turn),z+(c-z)*factor)

def beech(m):
    m.loft([(-.33,0,0,.58,.47),(.27,0,0,.47,.41),(2.0,.10,.04,.29,.26),
            (4.4,-.17,.05,.24,.23),(6.4,.28,0,.13,.13),(7.35,.6,0,.04,.04)],9,BARK)
    crown(m,.3,6.9,.12,1.94,2.93,1.86,LEAF,1.)
    yield
    for k in range(5):
        t=k*2*pi/5+.4
        x,z=cos(t),sin(t)
        height=3.45+(k%2)*.82
        m.loft([(height,-.1,0,.19,.17),(height+.86,.92*x,.83*z,.16,.14),
                (height+1.42,1.44*x,1.41*z,.1,.09),(height+2.02,1.92*x,1.69*z,.038,.04)],7,BARK)
        crown(m,1.67*x,height+2.0,1.61*z,1.51,2.46,1.48,LEAF,k+.6)
        yield
    for k in range(5):
        t=k*2*pi/5
        m.loft([(-.20,.54*cos(t),.48*sin(t),.28,.24),
                (.13,.39*cos(t),.32*sin(t),.26,.20),(.65,.15*cos(t),.13*sin(t),.11,.11)],6,BARK)
    yield

def fir(m):
    m.loft([(-.34,0,0,.37,.32),(.48,0,0,.29,.26),(3.7,.06,.04,.19,.18),
            (7.85,.15,0,.04,.04)],8,BARK)
    for k in range(4):
        y=1.4+1.40*k
        w=1.77-.34*k
        m.loft([(y,0,0,w*.61,w*.62),(y+.18,0,0,w,w*.93),
                (y+.77,.03,0,w*.81,w*.75),(y+2.16,.12,.02,.06,.055)],10,NEEDLE)
    yield
    for k in range(10):
        a=k*2.4;h=2.1+(k%3)*1.26;w=1.54-(k%3)*.28
        x,z=cos(a),sin(a)
        crown(m,x*w*.76,h,z*w*.76,w*.68,1.13,w*.69,NEEDLE,k)
        yield

def coppice(m):
    for k in range(4):
        a=k*2.32;x,z=cos(a),sin(a)
        m.loft([(-.18,.16*x,.16*z,.095,.09),(.47,.39*x,.33*z,.068,.06),
                (1.02,.69*x,.56*z,.04,.035)],6,BARK)
        crown(m,.62*x,1.03+.13*k,.54*z,.63,.89,.55,LEAF,k)
        yield

def woodland_paint():
    """Scale the brushwork to whole crowns and shade their undersides."""
    source=Image.open(PACKAGE/"obj/blocking/village/reach-materials.png").convert("RGB")
    atlas=source.copy()
    for column,repeats in ((0,2),(1,5),(2,4)):
        left,right=column*1024//3,(column+1)*1024//3
        top=2*1024//3
        cell=source.crop((left+5,top+5,right-5,1019))
        mosaic=Image.new("RGB",(cell.width*repeats,cell.height*repeats))
        for y in range(repeats):
            for x in range(repeats):
                tile=ImageOps.mirror(cell) if x%2 else cell
                if y%2 and column: tile=ImageOps.flip(tile)
                mosaic.paste(tile,(x*cell.width,y*cell.height))
        pixels=np.asarray(mosaic.resize((right-left,1024-top),Image.Resampling.LANCZOS),dtype=float)
        v=np.linspace(0,1,pixels.shape[0])[:,None]
        u=np.linspace(0,1,pixels.shape[1])[None,:]
        # Crown rings run from v=0 at the top to v=1 under the branches.
        value=(1-.32*v+.065*np.sin(u*4*np.pi+.8)*np.sin(np.pi*v)) if column else (1-.19*v)
        tint=np.array([.88,.96,.86]) if column==1 else np.array([.91,.96,1.])
        atlas.paste(Image.fromarray(np.clip(pixels*value[:,:,None]*tint,0,255).astype(np.uint8)),(left,top))
    dst=PACKAGE/"obj/blocking/forest/woodland.png"
    atlas.save(dst)


def build():
    woodland_paint()
    for name,fn,r,h in (("forked-beech",beech,.38,5),("silver-fir",fir,.28,4),("low-coppice",coppice,.24,.8)):
        def hull(m):m.loft([(-.30,0,0,r,r),(h,0,0,.66*r,.66*r)],8,BARK)
        export("forest",name,fn,hull,texture="obj/blocking/forest/woodland.ktx2")
if __name__=="__main__": build()
