"""Ink the toll-yard skill emblems and animate them on transparent 128 px charts."""
from math import cos, sin, pi
from PIL import Image, ImageDraw, ImageFilter

N = 256
MID = N / 2


def insignia(mark, colour, core):
    """Paths use a 32-unit grid. Closed paths carry enamel, open paths carry light."""
    im = Image.new('RGBA',(N,N))
    draw = ImageDraw.Draw(im)
    for path in mark.split(';'):
        closed = path.startswith('*')
        points = [tuple(int(k)*8 for k in p.split(',')) for p in path.lstrip('*').split()]
        if closed:
            draw.polygon(points, fill=colour)
            draw.line(points + [points[0]], fill=core, width=6, joint='curve')
        else:
            draw.line(points,fill=colour,width=19,joint='curve')
            draw.line([(x-2,y-2) for x,y in points],fill=core,width=7,joint='curve')
    return im


def icon(glyph, colour):
    im=Image.new('RGBA',(N,N))
    d=ImageDraw.Draw(im)
    rim=[(8,48),(48,8),(208,8),(248,48),(248,210),(210,248),(46,248),(8,210)]
    d.polygon(rim, fill='#22343c')
    d.line(rim+[rim[0]],fill=colour,width=9)
    d.line(rim[:3],fill='#f2dec1',width=5)
    im.alpha_composite(glyph.resize((224,224),Image.Resampling.LANCZOS),(16,16))
    return im.resize((32,32),Image.Resampling.LANCZOS)


def frame(glyph, mode, colour, core, phase):
    im=Image.new('RGBA',(N,N));d=ImageDraw.Draw(im)
    def orbit(angle,radius):
        return (int(MID+cos(angle)*radius),int(MID+sin(angle)*radius))
    def stamp(scale,angle=0,x=MID,y=MID):
        size=max(4,round(N*scale))
        image=glyph.resize((size,size),Image.Resampling.LANCZOS).rotate(angle,Image.Resampling.BICUBIC)
        im.alpha_composite(image,(round(x-size/2),round(y-size/2)))
    if mode=='ground':
        # Expanding broken waterline with a second, lagging front.
        for j in range(8):
            a=j*pi/4+.36*phase
            for k in (0,1):
                r=30+phase*80-11*k
                d.line([orbit(a+t*.53/20,r) for t in range(21)],fill=colour if k else core,width=4 if k else 7)
        if phase<.72:stamp(.49*(1-phase*.7))
    elif mode=='burst':
        stamp(.70*(1-.68*phase))
        for j in range(7):
            a=2*pi*j/7+.22
            r=16+phase*(72+12*(j%2))
            d.polygon([orbit(a-.10,r),orbit(a,r+21),orbit(a+.11,r),orbit(a,r-9)],fill=core if j%3==0 else colour)
    elif mode=='sweep':
        for j in (0,1):
            a=-2.6+2.8*phase
            pts=[orbit(a-1.6+i*.055,90-j*12) for i in range(30)]
            d.line(pts,fill=colour if j else core,width=6+j*2)
        x,y=orbit(a,72);stamp(.48,18-62*phase,x,y)
    elif mode=='flight':
        for j in range(3):
            d.line([(22+j*15,204-j*29),(106+j*8,130-j*12)],fill=colour,width=6+j)
        stamp(.78+.08*sin(pi*phase))
    elif mode=='rise':
        for j in range(3):
            y=178-75*phase+16*j
            d.arc((53,y-19,203,y+19),10,168,fill=colour,width=4)
        stamp(.68+.12*sin(pi*phase),0,MID,MID+24-40*phase)
    else:
        for j in range(3):
            a=j*2*pi/3+phase*1.9
            r=109-48*phase
            d.line([orbit(a+i*.039,r) for i in range(18)],fill=core,width=6)
        stamp(.28+.56*phase)
    glow=im.filter(ImageFilter.GaussianBlur(6))
    glow.alpha_composite(im)
    return glow.resize((128,128),Image.Resampling.LANCZOS)
