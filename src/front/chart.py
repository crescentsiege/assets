"""An original field chart of the surveyed front, HUD-151 world orientation."""
import numpy as np
from PIL import Image, ImageDraw
from front_basin import P,heights,weights,PATHS,COURTS,HALF,PADS

def finder_pin(radius):
    """A fixed survey pin with a glint above its foot, drawn at 4x."""
    tile = Image.new("RGBA", (80, 80))
    pen = ImageDraw.Draw(tile)
    # Keep the lower point centred between the last two texels.
    pen.polygon([(9, 37), (70, 37), (41, 79), (38, 79)], fill="#20202d")
    pen.ellipse((7, 2, 72, 66), fill="#20202d")
    pen.polygon([(16, 37), (63, 37), (40, 72), (39, 72)], fill="#ffedb2")
    pen.ellipse((12, 7, 67, 61), fill="#ffedb2")
    pen.ellipse((17, 12, 62, 56), fill="#bb2638")
    pen.polygon([(40,34-radius), (44,29), (39+radius,34), (44,39),
                 (40,34+radius), (35,39), (40-radius,34), (35,29)],
                fill="#fff4d4")
    return tile.resize((32, 32), Image.Resampling.LANCZOS)


def build():
    out=P/'ui/front';out.mkdir(parents=True,exist_ok=True)
    z,x=np.mgrid[:1024,:1024]/2
    h=heights(x,z)
    dye=weights(x,z)@np.array([(181,181,139),(222,203,158),(186,149,111),(162,165,137)])
    dye+=np.random.default_rng(7654).normal(0,1.6,h.shape)[...,None]
    dye-=np.exp(-((np.mod(h,1.7)-.85)/.11)**2)[...,None]*[23,25,20]
    dz,dx=np.gradient(h)
    dye*=np.clip(1+.14*dx+.08*dz,.84,1.13)[...,None]
    ink=np.array([70,124,130])
    water=np.clip((5.6-h)/.9,0,1)[...,None]
    im=Image.fromarray(np.uint8((dye*(1-water)+ink*water).clip(0,255)))
    d=ImageDraw.Draw(im)
    for colour,width in [('#8b795b',7),('#e3d1a4',4)]:
        for path in PATHS:d.line([(2*a,2*b) for a,b in path],fill=colour,width=width,joint='curve')
    for name,(cx,cz) in COURTS.items():
        hw,hh=HALF[name];a,b,c,e=2*(cx-hw),2*(cz-hh),2*(cx+hw),2*(cz+hh)
        for xx in (a,c):
            for start,stop in ((b,2*cz-11),(2*cz+11,e)):d.line((xx,start,xx,stop),fill='#58574a',width=5)
            for yy in (b,e):d.ellipse((xx-5,yy-5,xx+5,yy+5),fill='#656455',outline='#e0cd9c',width=2)
        for yy in (b,e):
            for left,right in ((a,2*cx-13),(2*cx+13,c)):d.line((left,yy,right,yy),fill='#58574a',width=5)
    # The HUD supplies ownership and the localised names as dynamic overlays.
    for nation,(cx,cz) in PADS.items():
        a,b=cx*2,cz*2
        d.ellipse((a-11,b-11,a+11,b+11),fill=('#545a79','#995244')[nation-1],outline='#f1d89f',width=2)
        if nation==1:
            d.ellipse((a-6,b-6,a+6,b+6),fill='#ede6c8');d.ellipse((a-2,b-8,a+8,b+2),fill='#545a79')
        else:d.ellipse((a-5,b-5,a+5,b+5),fill='#edd18e')
    im.save(out/'upper-weir.png')
    # Neutral bar, silver crescent and sun-disc remain legible over contour ink.
    marks=Image.new('RGBA',(96,32))
    pen=ImageDraw.Draw(marks)
    for left,base in [(0,'#82725c'),(32,'#39436c'),(64,'#9e4140')]:
        pen.polygon([(left+16,1),(left+30,8),(left+29,23),(left+16,31),(left+3,23),(left+2,8)],
                    fill=base,outline='#f0ddac',width=2)
    pen.rectangle((7,13,25,18),fill='#e7ddc5')
    pen.ellipse((38,6,57,25),fill='#efe6ba');pen.ellipse((44,4,61,20),fill='#39436c')
    for i in range(8):
        a=i*np.pi/4
        pen.line((80+8*np.cos(a),16+8*np.sin(a),80+11*np.cos(a),16+11*np.sin(a)),fill='#ffe1a0',width=2)
    pen.ellipse((74,10,86,22),fill='#ffe1a0')
    marks.save(out/'owners.png')
    for index, radius in enumerate((9, 14, 19)):
        finder_pin(radius).save(out / f"finder-{index}.png")

if __name__=='__main__':build()
