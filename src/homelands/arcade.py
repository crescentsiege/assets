"""Enamelled door surrounds, market drapes and the two-sided lamps of the Moon Arch."""
from math import cos, sin, pi
from PIL import Image, ImageDraw
import numpy as np

from masonry import STONE, ROOF, METAL, WOOD, BANNER, DOOR, LIGHT, TRIM, arch


def decorate(atlas):
    # The atlas has eight 128 by 256 regions. Stone is cool in the shell,
    # the jambs take a darker blue, and hardware catches the morning sun.
    rng=np.random.default_rng(8104)
    y,x=np.mgrid[:256,:128]
    def tone(slot):
        return np.array(atlas.crop((128*(slot%4),256*(slot//4),128*(slot%4+1),256*(slot//4+1))),float)
    def paste(slot,image):
        if not isinstance(image,Image.Image):
            image=Image.fromarray(np.uint8(image.clip(0,255)))
        atlas.paste(image,(128*(slot%4),256*(slot//4)))

    for k,colour in [(STONE,(187,176,147)),(ROOF,(38,81,95)),(TRIM,(100,128,131)),(METAL,(186,131,61))]:
        base=tone(k)
        tint=base/base.mean(axis=(0,1))*colour
        flecks=rng.normal(0,3,x.shape)
        if k in (STONE,TRIM):
            tide=.31*np.cos(.11*x+.32*np.sin(.31*y))+.24*np.sin(.3*x+.13*y)
            flecks+=7*np.sin(.16*y+tide)+13*tide
            wash=np.clip((y/256+.21*tide-.69)*4,0,1)
            tint+=wash[...,None]*[-37,-25,-17]
        if k==ROOF:
            lap=y%24
            flecks+=26*np.exp(-((lap-21)/1.69)**2)-31*np.exp(-((lap-23)/1.14)**2)
        if k==METAL:
            flecks+=56*np.exp(-((x-61+11*np.sin(y/32))/12)**2)
        paste(k,tint+flecks[...,None])
    door=Image.fromarray(np.uint8((tone(DOOR)*[1.05,.9,.76]).clip(0,255)))
    draw=ImageDraw.Draw(door)
    for side in (6,66):
        draw.rounded_rectangle((side,9,side+54,211),6,outline=(183,139,76),width=3)
        for top,bottom in ((19,119),(131,196)):
            draw.rectangle((side+8,top,side+46,bottom),fill=(83,58,44),outline=(37,42,42),width=3)
            draw.line((side+11,bottom-6,side+11,top+4,side+42,top+4),fill=(141,101,55),width=2)
        for v in (42,157):
            draw.line((side,v,side+53,v),fill=(43,48,47),width=7)
            for u in (5,22,43):
                draw.ellipse((side+u,v-2,side+u+4,v+2),fill=(217,174,93))
    paste(DOOR,door)
    glass=tone(LIGHT)
    lead=np.minimum((x+y)%38,(x-y)%38)<3
    glass[lead]*=.43
    glass*=np.clip(1.19-.32*abs(x-64)/64,.76,1.15)[...,None]
    paste(LIGHT,glass)
    cloth=tone(BANNER)*[.63,1.14,1.04]
    cloth[(x<13)|(x>115)|((y>176)&(y<186))]=[220,162,73]
    paste(BANNER,cloth)


def lamp(m,x,y,z):
    m.loft([(y,x,z,.21,.21),(y+.15,x,z,.32,.32)],8,METAL)
    m.loft([(y+.15,x,z,.27,.27),(y+.71,x,z,.31,.31)],8,LIGHT)
    m.loft([(y+.71,x,z,.39,.39),(y+1.02,x,z,.06,.06)],8,ROOF)
    for a in (0,pi/2,pi,3*pi/2):
        m.box(x+.29*cos(a),y+.14,z+.29*sin(a),.062,.59,.062,METAL)


def valance(m,width,y,z,panels):
    step=width/panels
    m.box(0,y-.13,z,width,.14,.14,METAL)
    for i in range(panels):
        x=-width*.5+i*step
        pts=[(x,y-.10,z),(x+step,y-.10,z),(x+.94*step,y-.34,z+.09),
             (x+.51*step,y-.49-.11*(i%2),z+.13),(x+.06*step,y-.34,z+.09)]
        for face in (pts,pts[::-1]):
            m.simple_face(face,ROOF if i%2 else METAL,[(0,0),(1,0),(1,.6),(.5,1),(0,.6)])


def shop(m,kind):
    bank=kind=="bank"
    w,d,h=(12,9,5.3) if bank else (10,8,4)
    front=d*.5
    # The outside rim of the vault, a second darker reveal and the brass
    # central lock make the deep entrance read even below the upper arcade.
    arch(m,0,2.90,front+.83,1.31,.12,.15,METAL)
    for side in (-1,1):
        m.box(side*1.37,.14,front+.88,.19,2.8,.19,METAL)
        m.box(side*1.37,.32,front+.87,.49,.29,.31,ROOF)
        m.box(side*1.37,2.72,front+.86,.55,.22,.33,METAL)
        m.box(side*.19,1.44,front+.21,.11,.42,.12,METAL)
        m.box(side*w*.36,1.04,front+.36,2.19,.17,.57,METAL)
        for y in (1.34,2.78):
            m.box(side*w*.36,y,front+.17,1.42,.09,.21,WOOD)
        for x in (-.32,.32):
            m.box(side*w*.36+x,1.23,front+.17,.08,1.86,.21,WOOD)
        x=side*2.18
        m.box(x,3.19,front+.44,.12,.14,.91,WOOD)
        m.box(x,3.06,front+.80,.08,.32,.08,METAL)
        lamp(m,x,2.09,front+.8)
    m.box(0,h+.44,front+.26,w+.48,.21,.48,METAL)
    if bank:
        # Fanlight over the dark double doors.
        for j in range(9):
            a=(j+.5)*pi/9
            p=[(r*cos(t),2.92+r*sin(t),front+.24) for r,t in
               ((.18,a-.15),(.97,a-.15),(.97,a+.15),(.18,a+.15))]
            m.simple_face(p,LIGHT)
        m.box(0,4.38,front+.71,.59,.48,.54,METAL)
        for j in range(16):
            m.box((j-7.5)*.73,5.12,front+.26,.4,.56,.42,ROOF)
    else:
        for i in range(10):
            m.box(.07+i*.61,2.59,front+2.72,.56,.22+.15*(i%2),.11,ROOF if i%2 else METAL)
        for x in (-3.4,-2.66):
            m.box(x,8.21,-1.76,.53,.8,.57,ROOF)
            m.box(x,8.91,-1.76,.64,.12,.67,METAL)


def arcade(m,key):
    if key in ("bank","forge"):
        shop(m,key)
    if key=="awning":
        valance(m,6.38,3.03,2.26,11)
        for x in (-2.65,2.65):
            for y in (.13,2.55):
                m.box(x,y,1.68,.45,.19,.45,METAL)
        lamp(m,-2.65,1.94,1.89)
    if key=="landing":
        for z in (-2.22,2.22):
            m.box(0,.65,z,16.21,.08,.51,METAL)
            for x in (-7.6,0,7.6):
                m.box(x,1.03,z,.7,.18,.7,ROOF)
                lamp(m,x,1.18,z)
            for x in (-5.83,-3.94,-2.05,2.05,3.94,5.83):
                m.box(x,.14,z,.29,.7,.49,TRIM)
    if key in ("gate","herald"):
        sep,depth=(3.72,2) if key=="gate" else (2.95,3)
        for side in (-1,1):
            a=side*sep
            for y in (1.11,4.73):
                m.box(a,y,0,1.82,.2,1.82*depth,METAL)
            for z in (-1,1):
                lamp(m,a,1.27,z*depth*.84)
                m.box(a,1.13,z*depth*.84,.98,.19,.73,ROOF)
        arch(m,0,4.35,.71,sep-.54,.14,.22,METAL)
    if key=="parapet":
        m.box(0,.24,0,5.12,.11,1.23,ROOF)
        for i in (-1.53,0,1.53):
            m.box(i,-.71,.51,.36,.88,.15,TRIM)
            m.box(i,-.08,.59,.47,.17,.14,METAL)
