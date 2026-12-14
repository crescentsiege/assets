"""Embercut draw well. The water tucks inside the twelve sandstone coping blocks."""
from math import cos, pi, sin

import numpy as np
from PIL import Image

from land import P, ground
from masonry import METAL, ROOF, STONE, TRIM, WOOD

ROWS,COLS = 15,21


def basin(m):
    m.loft([(.81,0,0,1.79,1.39),(1.05,0,0,1.75,1.35)],12,TRIM)
    # Run up the outside, across the bevel and down the wet inner face.
    profile=[(1.01,1.75,1.35),(1.31,1.74,1.34),(1.37,1.84,1.43),
             (1.48,1.84,1.43),(1.53,1.76,1.36),(1.53,1.43,1.05),
             (1.47,1.38,1.01),(1.24,1.38,1.01),(1.02,1.38,1.01)]
    for i in range(12):
        def edge(j):
            t=pi*j/6
            return [(a*cos(t),h,b*sin(t)) for h,a,b in profile]
        a,b=edge(i),edge(i+1)
        for k,mat in enumerate((STONE,TRIM,METAL,TRIM,STONE,TRIM,METAL,WOOD)):
            m.simple_face([b[k],a[k],a[k+1],b[k+1]],mat)
    # The bronze feed projects from the back of the bowl, above a ripple fan.
    m.box(0,.84,-1.61,.49,1.34,.47,ROOF)
    m.box(0,2.1,-1.61,.63,.15,.61,TRIM)
    m.box(0,1.81,-1.18,.22,.21,.86,METAL)
    m.box(0,1.68,-.81,.27,.31,.26,METAL)
    for x in (-1.69,1.69):
        m.loft([(.82,x,1.16,.23,.26),(1.14,x,1.16,.38,.34),
                (1.46,x,1.16,.31,.29),(1.63,x,1.16,.15,.15)],10,ROOF)
        m.loft([(1.56,x,1.16,.2,.2),(1.67,x,1.16,.21,.21)],10,METAL)


def water():
    v,u=np.mgrid[0:1:256j,0:1:256j]
    x,z=1.56*(2*u-1),1.18*(1-2*v)
    edge=np.hypot(x/1.4,z/1.02)
    dist=np.hypot(x,z+.81)
    light=np.sin(27*x+4*z)*np.cos(17*z-3*x)
    wave=np.sin(dist*34+.56*light)
    glint=np.maximum(wave,0)**6*np.exp(-dist*.87)
    border=np.exp(-((edge-.91)/.09)**2)
    colour=[37,134,141]+(67*glint+9*wave+9*light)[...,None]
    colour+=border[...,None]*[91,49,17]-np.clip((edge-.91)*11,0,1)[...,None]*[18,47,34]
    rgba=np.dstack((colour,235+20*glint))
    Image.fromarray(np.uint8(rgba.clip(0,255))).save(P/"environment/water/cistern.png")
    level=round(float(ground("embercut",99,92)),4)+1.39*.84
    verts=[]
    for row in np.linspace(1,-1,ROWS):
        for col in np.sin(np.linspace(-1.54,1.54,COLS)):
            s=row*np.sqrt(1-col**2)
            x,z=1.56*col,1.18*s
            d=np.hypot(x,z+.81)
            y=level+.003*np.cos(13*d)*np.exp(-1.3*d)
            verts.append(f'{{position=[{99+.84*x:.6f},{y:.6f},{92+.84*z:.6f}],colour=4294967295,'
                         f'uv=[{(1+col)/2:.7f},{(1-s)/2:.7f}]}}')
    return (f'[[water]]\nkind="pond"\nrows={ROWS}\ncolumns={COLS}\n'
            f'texture="environment/water/cistern.ktx2"\ncentre=[99,{level:.6f},92]\n'
            f'radius=1.4\nceiling={level+.01:.6f}\nripple_limit=0.0005\nvertices=[\n'
            +',\n'.join(verts)+'\n]\n')
