"""Pose-sized spell silhouettes. Positions are metres from the skill or status socket."""
import json
from math import cos, pi, sin

from PIL import Image, ImageColor, ImageDraw, ImageFilter

PALETTES={
    'warrior':('#e8a12d','#fff0ae'),
    'rogue':('#25c79d','#caffd7'),
    'mage':('#fc493b','#ffdb85'),
    'priest':('#bb84fd','#fff1ff'),
}
# name: stage, board width and height, starting height, upward travel, incoming-side offset
SHAPES={
    'rope-brace':('release',1.72,1.85,1.07,.14,0),
    'sill-blow':('target',1.70,1.93,.20,.14,-.42),
    'split-pin':('target',1.57,2.04,.22,.10,-.46),
    'reed-veil':('release',1.70,2.04,1.02,.24,0),
    'slack-line':('target',1.75,1.94,1.25,.18,-.43),
    'wickfire':('target',1.52,1.93,.72,1.62,-.28),
    'ferry-light':('target',1.51,1.94,.96,.33,0),
    'shelter-note':('target',1.90,2.06,1.13,.18,0),
}
HOLD={'rope-brace':5,'reed-veil':4,'ferry-light':6,'shelter-note':6}


def silhouette(name, palette, phase, held=False):
    # Draw luminous filaments over a coloured penumbra. The cut-outs leave
    # room for the body to remain legible inside a wrap or a lantern.
    size=256
    ink=Image.new('RGBA',(size,size))
    pen=ImageDraw.Draw(ink)
    hue,hot=[ImageColor.getrgb(c) for c in palette]

    def path(points,width,colour):
        pen.line([(round(2*x),round(2*y)) for x,y in points],fill=colour,width=round(2*width),joint='curve')

    def ribbon(points,width):
        path(points,width,hue)
        path(points,max(1,width*.32),hot)

    def curve(fn):
        return [fn(i/64) for i in range(65)]

    def twist(turn,height,radius,angle):
        return curve(lambda q:(64+radius*sin(2*pi*(turn*q+angle)),113-height*q+5*cos(2*pi*(turn*q+angle))))

    if held:
        # One low-luminance, open band with the same vocabulary as its onset.
        def band(q):
            a=2*pi*q
            if name=='rope-brace':return 64+46*cos(a),65+16*sin(a)+8*cos(a)
            if name=='reed-veil':return 64+44*cos(a),66+15*sin(a)-19*cos(a)
            if name=='ferry-light':return 64+37*cos(a),72+17*sin(a)+4*cos(3*a)
            return 64+46*cos(a),62+16*sin(a)-7*cos(2*a)
        ribbon(curve(band),3.4)
        if name=='reed-veil':
            for x,y in [(26,73),(92,53)]:ribbon([(x,y),(x+4,y-9),(x+9,y-13)],3)
        elif name=='rope-brace':
            ribbon([(92,62),(101,69),(94,74),(87,68),(92,62)],3)
        elif name=='ferry-light':
            ribbon([(64,83),(69,90),(64,98),(59,90),(64,83)],3)
        else:ribbon([(55,77),(64,84),(73,77)],3)
    elif name=='rope-brace':
        for angle in (0,.49):
            ribbon(twist(1.37,99,41,angle+.28*phase),6 if angle==0 else 3.7)
        for k in range(7):
            q=.08+k*.134
            x,y=twist(1.37,99,41,.28*phase)[round(q*64)]
            path([(x-2,y-3),(x+3,y+2)],2,hot)
    elif name=='reed-veil':
        for k in range(5):
            bend=(-1)**k*(12+8*phase)
            x=22+20*k
            ribbon(curve(lambda q:(x+(64-x)*q*.43+bend*sin(pi*q),111-(75+17*(k%3))*q)),3)
            for q in (.34,.62,.85):
                bx=x+(64-x)*q*.43+bend*sin(pi*q);by=111-(75+17*(k%3))*q
                tip=bx+(-1)**k*11
                ribbon([(bx,by),(tip,by-9),(tip+(-1)**k*2,by-18),(bx,by)],2.8)
        ribbon(twist(.64,67,43,.20+phase*.2),3.8)
    elif name in ('sill-blow','split-pin','slack-line'):
        # The bright chip advances down the struck flank. The two echoes
        # occupy successively earlier sections of the same path.
        def slash(q,lag=0):
            bend=sin(pi*q)
            return 24+43*q+19*bend+lag,111-101*q+lag*.55
        if name=='slack-line':
            ribbon(twist(1.30,98,37,.25+.23*phase),4.8)
        else:
            ribbon(curve(slash),8 if name=='sill-blow' else 4)
            if name=='split-pin':
                ribbon(curve(lambda q:(98-31*q-12*sin(pi*q),108-92*q)),4.8)
                ribbon([(74,73),(65,63),(74,52),(66,35)],2.6)
        for k in (0,1):
            q1=.56+.41*phase-.17*k
            ribbon([slash(q1-.34+i*.34/25,-8-7*k) for i in range(26)],3.5-k)
        x,y=slash(.36+.54*phase)
        r=6+10*(1-phase)**2
        for dx,dy in ((1,.35),(-1,-.35),(.30,-1),(-.30,1)):
            ribbon([(x,y),(x+dx*r,y+dy*r)],3)
    elif name=='wickfire':
        for k in range(5):
            x=29+17*k;h=65+34*(1-abs(k-2)/2)
            wave=phase*3.8+k
            spine=curve(lambda q:(x+(8+7*q)*sin(wave+q*5)*q,112-h*q-5*sin(pi*q)))
            outline=[(sx-9*(sin(pi*i/64)**.76),sy) for i,(sx,sy) in enumerate(spine)]
            outline+=list(reversed([(sx+5*sin(pi*i/64),sy) for i,(sx,sy) in enumerate(spine)]))
            pen.polygon([(int(2*x),int(2*y)) for x,y in outline],fill=hue)
            path(spine[:54],2.8,hot)
        for k in range(6):
            x=25+15*k+5*sin(k+5*phase);y=12+((k*17-26*phase)%61)
            path([(x,y),(x+2,y-4)],2,hue)
    elif name=='ferry-light':
        # A hanging lantern grows out of a rising flame.
        breathe=3*sin(phase*pi)
        for a in (-1,1):
            ribbon([(64,10),(64+a*35,39),(64+a*(27+breathe),87),(64,112)],4.2)
        ribbon([(29,39),(64,49),(99,39)],3)
        flame=curve(lambda q:(64+9*sin(q*6+phase*3)*sin(pi*q),95-63*q))
        ribbon(flame,7)
    else:
        # Bell profile: a shoulder, flared skirt and a swinging clapper.
        for a in (-1,1):
            ribbon(curve(lambda q:(64+a*(4+40*q+8*sin(q*2*pi)),14+84*q)),4.8)
        ribbon(curve(lambda q:(18+92*q,100-9*sin(pi*q))),4)
        x=64+9*sin(6*phase)
        ribbon([(64,71),(x,91),(x+4,96),(x,101),(x-4,96),(x,91)],3.6)
        ribbon([(55,15),(64,8),(74,15)],3.8)

    glow=Image.new('RGBA',ink.size,hue)
    glow.putalpha(ink.getchannel('A').filter(ImageFilter.GaussianBlur(6)).point(lambda a:min(215,a*2)))
    glow.alpha_composite(ink)
    if held:glow.putalpha(glow.getchannel('A').point(lambda a:round(a*.34)))
    return glow.resize((128,128),Image.Resampling.LANCZOS)


def board(frames, life, width, height, y, rise, forward, held=False):
    return f'''
kind = "billboard"
address = "clamp"
blend = ["src_alpha", "one"]
depth_test = false
frames = {json.dumps(frames)}
life = {life}
fade_in = {0.16 if held else 0.026}
fade_out = {0.10 if held else 0.075}
offset = [0, {y}, {forward}]
velocity = [0, {rise/life:.5f}, 0]
frame_rate = {(len(frames)-1)/life:.5f}
[part.billboard]
board_count = 1
width = {width}
height = {height}
'''


def apply(fx,prefix,name,stage,life,palette,chunks):
    main,width,height,y,rise,forward=SHAPES[name]
    if stage!=main:return
    frames=[]
    for i in range(10):
        stem=f'{name}-{stage}-{i}'
        silhouette(name,palette,i/9).save(fx/(stem+'.png'))
        frames.append(f'{prefix}/{stem}.ktx2')
    chunks[2]=board(frames,life,width,height,y,rise,forward)
    if name in HOLD:
        stem=name+'-held'
        silhouette(name,palette,0,held=True).save(fx/(stem+'.png'))
        aura=board([f'{prefix}/{stem}.ktx2'],HOLD[name],width,1.23,1.12,0,0,held=True)
        (fx/(stem+'.effect.toml')).write_text(f'life = {HOLD[name]}\nspeed = 0\n\n[[part]]'+aura)
