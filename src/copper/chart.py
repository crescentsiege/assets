"""Survey of the settling works and four tokens used by the pump crew."""
from sluices import P,ROOT,ground,pan_edge,QUAY,GATE,LOW,HAUL
import sys,numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,str(ROOT/'src/sedge'));from lettering import ink
TOKENS=('sound-rod','orange-residue','pump-spindle','keel-scute')
def build():
    folder=P/'ui/copper';folder.mkdir(exist_ok=True,parents=True)
    z,x=np.mgrid[:512,:512]/2;h=ground(x,z);edge=pan_edge(x,z)
    paper=np.array([213,194,154])*(1+.022*np.cos(x/31))[...,None]
    paper-=(((h%2)<.055)&(edge>4))[...,None]*np.array([30,24,19])
    dry=np.clip(edge+.5,0,1)[...,None];rgb=paper*dry+np.array([111,151,146])*(1-dry)
    im=Image.fromarray(np.uint8(rgb+np.random.default_rng(611).normal(0,.9,x.shape)[...,None]));d=ImageDraw.Draw(im)
    for route,tint in ((LOW,'#ebc995'),(HAUL,'#a5ba92')):
        pts=[(2*a,2*b) for a,b in route];d.line(pts,fill='#6c5342',width=7,joint='curve');d.line(pts,fill=tint,width=3)
    for x,z,tx,ty,label in [(33,45,17,62,'Ore Quay'),(67,68,121,114,'First Launder'),(84,91,92,196,'Settling Pan'),
                            (133,99,277,166,'Pump Shed'),(162,178,303,327,'Nest Shelf'),(208,181,345,386,'Splitter')]:
        d.line((2*x,2*z,tx+4,ty+4),fill='#6b4b36',width=2);d.ellipse((2*x-4,2*z-4,2*x+4,2*z+4),fill='#80492f')
        ink(d,(tx,ty),label,8,'#513d30','#e4d2af')
    ink(d,(28,438),'Copper Sluices',19,'#513d30');d.line((28,474,92,474),fill='#503e35',width=3)
    d.text((100,467),'32 m',fill='#503e35');d.rectangle((6,6,505,505),outline='#7d684e',width=2);im.save(folder/'pan-survey.png')
    for i,key in enumerate(TOKENS):
        im=Image.new('RGBA',(128,128));d=ImageDraw.Draw(im)
        d.rounded_rectangle((3,3,124,124),14,fill='#293a39',outline='#bd9469',width=5)
        if i==0:
            d.line((28,104,91,25),fill='#d3ab72',width=15);d.line((27,93,52,110),fill='#976a48',width=9)
            for j in range(5):d.line((42+j*9,85-j*11,49+j*9,88-j*11),fill='#51483a',width=4)
        elif i==1:
            d.polygon([(22,85),(36,43),(71,25),(101,55),(94,93),(49,105)],fill='#ac603c',outline='#ddac69',width=4)
            for j in range(15):a,b=np.random.default_rng(63+j).integers([39,48],[77,84]);d.ellipse((a,b,a+6,b+4),fill='#d68b50')
        elif i==2:
            d.line((34,102,91,28),fill='#d49f69',width=14)
            for a,b in ((34,102),(46,87),(77,48),(91,28)):d.line((a-10,b-8,a+10,b+8),fill='#c17f4c',width=10)
        else:
            d.polygon([(20,84),(42,35),(78,22),(106,78),(84,101),(46,107)],fill='#9e7554',outline='#d1a479',width=5)
            d.line([(34,85),(68,46),(93,80)],fill='#c29563',width=8)
        im.resize((32,32),Image.Resampling.LANCZOS).save(folder/(key+'.png'))
if __name__=='__main__':build()
