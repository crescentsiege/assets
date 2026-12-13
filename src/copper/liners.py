"""Stepped stone behind the pan rails, and copper-green water against the salt line."""
from math import ceil
import numpy as np
from PIL import Image

from sluices import P, PANS

SEED = 6417
PANEL = "obj/blocking/copper/oreworks.ktx2"
PITS = ("first-wash","heavy-fines","clear-return")
WIDTH = 65
ROWS = 33


def level(a,b):
    return 3+.059*b+.018*a-.20


def courses(mesh,index,w,h):
    from fittings import SLATE, PAINT, IRON, BRONZE
    rng = np.random.default_rng(SEED+index)

    def block(side,u,y,r,width,height,thick,mat):
        # Local X follows the rim. The outside face of the widest course
        # is less than half a metre outside the authored pan edge.
        x,z = (u,r) if side<2 else (r,u)
        dx,dz = (width,thick) if side<2 else (thick,width)
        mesh.box(x,y,z,dx,height,dz,mat)

    for side in range(4):
        span,radius = (w,h) if side<2 else (h,w)
        d = radius*(-1 if side%2 else 1)
        block(side,0,-3.12,d,2*span+.67,3.24,.67,SLATE)
        block(side,0,-.071,d,2*span+.82,.18,.82,PAINT)
    yield
    for side in range(4):
        span,radius = (w,h) if side<2 else (h,w)
        s = -1 if side%2 else 1
        d = radius*s
        count = ceil(span/1.36)
        step = 2*span/count
        for i in range(count):
            u = -span+(i+.5)*step
            t = float(rng.uniform(.33,.56))
            block(side,u,.083,d,step-.018,t,.84,SLATE)
            block(side,u,.082+t,d,step-.022,.076,.89,IRON if i%4 else BRONZE)
            if i%2==index%2:
                block(side,u,-.72,d-.39*s,.32,1.17,.25,IRON)
            if (i+side)%4==0:
                block(side,u,-.12,d-.53*s,.88,.36,.29,SLATE)
    yield


def build():
    from plant import Shipyard
    from banks import small_shape
    for i,(name,(_,_,w,h)) in enumerate(zip(PITS,PANS,strict=True)):
        mesh = Shipyard()
        small_shape(name,mesh,courses(mesh,i,w,h),PANEL,"liners")
        assert all(abs(x)<=w+.99 and abs(z)<=h+.99 for x,_,z in mesh.positions)


def dress(lines):
    from verges import place
    for name,(x,z,_,_) in zip(PITS,PANS,strict=True):
        place(lines,level,"decor/liners",name,x,z,0)


def pond():
    # The pan levels are surveyed independently. The bed is mostly flat,
    # with a sill behind the salt band and a plume below each feed pipe.
    for index,(a,b,w,h) in enumerate(PANS):
        y = level(a,b)
        v,u = np.mgrid[0:1:256j,0:1:512j]
        edge = np.minimum((1-abs(2*u-1))*w,(1-abs(2*v-1))*h)
        steam = np.cos(37*u+4*v)*np.sin(19*v-7*u)
        r = np.hypot((u-(.18+.22*index))*w*2,(v-.88)*h*2)
        ripple = np.sin(119*v+1.41*np.cos(47*u+7*v)+.71*np.sin(104*u-5*v))
        ring = np.cos(14*r+.31*ripple)*np.clip(1.17-r*.19,0,1)
        pool = np.clip((edge-.39+.11*steam+.09*ripple)/1.92,0,1)
        pool = pool*pool*(3-2*pool)
        wash = np.exp(-((edge-.57+.11*steam+.056*ripple)/.17)**2)
        glint = np.maximum(0,ripple)**11*(.61+.39*steam)
        pigment = ([49,111,109],[50,99,98],[47,104,119])[index]
        rgb = (1-pool[...,None])*[126,182,148]+pool[...,None]*pigment
        rgb += (9*steam+37*wash+48*glint+35*ring)[...,None]
        rgba = np.dstack((rgb,225+18*pool+21*wash))
        name = PITS[index]
        Image.fromarray(np.uint8(rgba.clip(0,255))).save(P/f"environment/water/copper-{name}.png")
        vertices = []
        for v in np.linspace(0,1,ROWS):
            for u in np.linspace(0,1,WIDTH):
                x,z = a+w*(2*u-1),b+h*(1-2*v)
                d = min(w-abs(x-a),h-abs(z-b))
                alpha = round(151+104*min(1,d/.95))
                vertices.append(f'{{position=[{x:.5f},{y:.4f},{z:.5f}],colour={(alpha<<24)|0xffffff},'
                                f'uv=[{u:.7f},{v:.7f}]}}')
        yield (f'[[water]]\nkind="pond"\nrows={ROWS}\ncolumns={WIDTH}\n'
               f'texture="environment/water/copper-{name}.ktx2"\ncentre=[{a},{y:.4f},{b}]\n'
               f'radius={w+h}\nceiling={y+.01:.4f}\nripple_limit=0.0004\nvertices=[\n'
               +',\n'.join(vertices)+'\n]')


if __name__=="__main__":
    build()
