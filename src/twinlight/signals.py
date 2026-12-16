"""The bell keeper's gilt signs, rising lantern motes and three-note level chime."""
from pathlib import Path
from math import cos, sin, tau
import wave

import numpy as np
from PIL import Image, ImageDraw

PACKAGE = Path(__file__).resolve().parents[2]/"package"
FX = PACKAGE/"fx/twinlight"
SOUND = PACKAGE/"sound/twinlight"


def sign(name):
    badge = Image.new("RGBA", (128,128))
    d = ImageDraw.Draw(badge)
    ink = "#071427"
    paint = {"available":"#ffdb70","active":"#9edafa","ready":"#6fffcb"}[name]
    d.polygon([(64,126),(46,101),(82,101)],paint,ink,4)
    d.ellipse((9,0,119,110),ink)
    d.ellipse((14,5,114,105),paint)
    d.ellipse((20,11,108,99),ink)
    if name=="available":
        d.polygon([(51,21),(77,21),(71,63),(57,63)],paint)
        d.ellipse((54,72,74,92),paint)
    elif name=="ready":
        d.line([(32,53),(55,75),(93,32)],paint,14,joint="curve")
    else:
        d.line([(33,74),(75,32)],paint,12)
        d.polygon([(52,29),(89,29),(89,66)],paint)
    badge.save(FX/(name+".png"))
    (FX/(name+".effect.toml")).write_text(f"""life = 0
[[part]]
kind = "billboard"
frames = ["fx/twinlight/{name}.ktx2"]
blend = ["src_alpha","inv_src_alpha"]
address = "clamp"
offset = [0,3.25,0]
life = 0
fade_in = 0.12
fade_out = 0.10
frame_rate = 0
[part.billboard]
width = 0.69
height = 0.69
board_count = 1
""")


def festival():
    halo = Image.new("RGBA",(256,256))
    pen = ImageDraw.Draw(halo)
    for radius,width,alpha in ((120,10,66),(117,4,242),(102,2,220),(84,3,112)):
        pen.ellipse((128-radius,128-radius,128+radius,128+radius),outline=(255,207,93,alpha),width=width)
    for j in range(24):
        a = tau*j/24
        def along(r):
            return (128+r*cos(a),128+r*sin(a))
        pen.line([along(48 if j%3==0 else 90),along(123)],(255,245,143,253),4)
    halo.save(FX/"peal.png")

    y,x = np.mgrid[-64:64,-64:64]
    glow = np.exp(-(x*x+y*y)/545)
    facets = (np.abs(x/45)**.5+np.abs(y/62)**.5<=1)
    mote = np.uint8(np.stack([255*glow**.15,226*glow**.19,133*glow**.2,
                             np.where(facets,255,188*glow)],axis=-1))
    Image.fromarray(mote).save(FX/"mote.png")
    parts = ["life = 2.15"]
    for delay in (0,.36):
        parts.append(f"""[[part]]
kind = "ground"
frames = ["fx/twinlight/peal.ktx2"]
blend = ["src_alpha","one"]
address = "clamp"
start_time = {delay}
life = 1.36
fade_in = 0.1
fade_out = 0.87
[part.ground]
size = [0.72,0.72]
grow = [2.85,2.85]
lift = 0.055""")
    for j in range(16):
        a = tau*j/16
        radius = .44+.15*(j%3)
        parts.append(f"""[[part]]
kind = "billboard"
frames = ["fx/twinlight/mote.ktx2"]
blend = ["src_alpha","one"]
address = "clamp"
offset = [{radius*cos(a):.4f},0.16,{radius*sin(a):.4f}]
velocity = [{.32*cos(a):.4f},{1.43+.26*(j%4):.3f},{.32*sin(a):.4f}]
start_time = {.04*j:.2f}
life = 1.42
fade_in = 0.12
fade_out = 0.48
[part.billboard]
width = 0.55
height = 0.78
board_count = 1""")
    (FX/"level.effect.toml").write_text("\n\n".join(parts)+"\n")


def chime():
    rate = 48000
    clock = np.arange(2*rate)/rate
    s = np.zeros_like(clock)
    for start,note in ((0,440),(.16,659.255),(.36,880)):
        t = np.maximum(0,clock-start)
        for partial,level,decay in ((1,1,2.9),(2.003,.4,4.8),(2.69,.13,6.1),(4.06,.07,10)):
            s += level*np.sin(tau*note*partial*t)*np.exp(-decay*t)*(1-np.exp(-330*t))
    s *= np.minimum(1,(clock[-1]-clock)*8)
    with wave.open(str(SOUND/"level.wav"),"wb") as out:
        out.setparams((1,2,rate,len(s),"NONE","not compressed"))
        out.writeframes(np.rint(s*(23500/np.max(abs(s)))).astype("<i2").tobytes())


if __name__=="__main__":
    for folder in (FX,SOUND):
        folder.mkdir(exist_ok=True,parents=True)
    for state in ("available","active","ready"):
        sign(state)
    festival()
    chime()
