"""Three little river prints, in chased brass and coloured enamel."""
from math import cos, pi, sin
import numpy as np
from PIL import Image, ImageDraw


class Print:
    scale = 3
    ink = "#112631"
    brass = "#ca8841"
    gold = "#f6cd7b"
    gleam = "#fff4c0"

    def __init__(self, number, zenith, horizon, water):
        self.rng = np.random.default_rng(3251+number)
        self.number = number
        s = self.scale
        z,x = np.mgrid[:256*s,:256*s]/s
        def ramp(colour, end, t):
            t = np.clip(t,0,1)[...,None]
            return colour*(1-t)+end*t
        sky = ramp(zenith,horizon,(z-28)/126)
        pool = ramp(water,zenith,(z-152)/69)
        field = np.where((z<152)[...,None],sky,pool)
        self.image = Image.fromarray(np.uint8(field))
        self.pen = ImageDraw.Draw(self.image)
        for i in range(46):
            u,v = self.rng.uniform((26,28),(230,118))
            self.dot(u,v,.5+i%3*.21,self.gold)
        for i in range(3):
            ridge = [(u,133+8*i+9*sin(.043*u+i)+3*cos(.121*u)+2*sin(u*.272-i))
                     for u in range(0,257,2)]
            self.fill([(0,153),*[(u,min(152,v)) for u,v in ridge],(256,153)],
                      tuple(int(a*(.55-.16*i)) for a in horizon))
        for i in range(212):
            u,v = self.rng.uniform((20,154),(232,230))
            width = self.rng.uniform(1,14)
            glow = abs(128-u)<(v-135)*.48
            self.line([(u,v),(u+width,v)],self.gold if glow else self.ink,.53+.28*(i%3))

    def points(self,seq):
        return [(round(x*self.scale),round(y*self.scale)) for x,y in seq]

    def line(self,seq,colour,width=1):
        self.pen.line(self.points(seq),colour,round(width*self.scale),joint="curve")

    def fill(self,seq,colour):
        self.pen.polygon(self.points(seq),colour)

    def dot(self,x,y,r,colour):
        self.pen.ellipse(self.points([(x-r,y-r),(x+r,y+r)]),colour)

    def star(self,x,y,r):
        self.fill([(x+s*cos(i*pi/4),y+s*sin(i*pi/4)*1.45)
                   for i in range(8) for s in [r if i%2==0 else r*.27]],self.gleam)

    def finish(self):
        s = self.scale
        # The four corners each carry a small folded leaf. A row of
        # bright bosses on the lower rail repeats the number of stars.
        for margin,rim,col in [(0,0,self.ink),(6,11,self.brass),(9,10,self.gold),
                               (11,9,self.ink),(16,8,self.brass),(18,7,self.ink)]:
            width = (6 if not margin else 2 if margin!=11 else 5)*s
            self.pen.rounded_rectangle((margin*s,margin*s,(256-margin)*s-1,(256-margin)*s-1),
                                       rim*s,outline=col,width=width)
        for x in (1,-1):
            for y in (1,-1):
                def corner(u,v):
                    return 128+x*(128-u),128+y*(128-v)
                self.fill([corner(u,v) for u,v in [(12,12),(54,12),(26,24),(12,54)]],self.ink)
                self.line([corner(u,v) for u,v in [(14,49),(23,23),(49,14)]],self.gold,1.6)
                self.dot(*corner(19,19),6,self.brass)
                self.dot(*corner(18,18),3,self.gleam)
                self.fill([corner(u,v) for u,v in [(26,26),(40,30),(44,44),(30,40)]],self.gold)
                self.line([corner(26,26),corner(44,44)],self.brass,2)
        self.fill([(81,238),(98,219),(158,219),(175,238)],self.ink)
        self.line([(70,238),(81,238),(98,219),(158,219),(175,238),(186,238)],self.gold,2)
        if self.number==0:
            self.dot(128,232,5,"#69c2b9")
        for j in range(self.number):
            x = 128+16*(j-(self.number-1)/2)
            self.star(x,232,6)
        noise = self.rng.normal(0,6,(256*s,256*s,1))
        image = Image.fromarray(np.uint8(np.clip(np.asarray(self.image)+noise,0,255)))
        return image.resize((256,256),Image.Resampling.LANCZOS)


def reed():
    p = Print(1,[12,48,54],[179,210,151],[58,132,120])
    p.dot(158,85,44,"#b6ddab")
    p.dot(158,85,39,p.gleam)
    p.dot(170,78,34,"#33736c")
    p.star(168,80,9)
    for x,y in ((68,63),(200,128),(112,42),(53,100)):
        p.star(x,y,4)
    for i in range(12):
        x = p.rng.uniform(46,201)
        tip = x+p.rng.uniform(-44,46)
        p.fill([(x-10,219),(x+6,215),(tip,159+p.rng.uniform(-11,32)),(x,197)],"#19534a")
    for a,b,c,h in [(108,102,55,48),(111,110,138,60),(123,141,205,102)]:
        def bend(t):
            return a*(1-t)**2+2*b*t*(1-t)+c*t*t,211+(h-211)*t
        stem = [bend(t) for t in np.linspace(0,1,45)]
        p.line(stem,p.ink,8)
        p.line(stem,p.gold,4)
        for t in (.79,.86,.93):
            x,y = bend(t)
            for side in (-1,1):
                tip = bend(t+.09)[0]+11*side
                leaf = [(x,y+4),(x+10*side,y-4),(tip,y-21),(x,y-7)]
                p.fill(leaf,p.brass if side==1 else p.gold)
                p.line([leaf[0],leaf[2]],p.gleam,1.5)
    for x,y,dx,h in [(103,185,-56,69),(119,200,71,47),(97,207,-55,39),(127,173,46,77)]:
        def leaf(t,side):
            return x+dx*t*t+side*7*sin(pi*t),y-h*t
        ts = np.linspace(0,1,24)
        p.fill([leaf(t,-1) for t in ts]+[leaf(t,1) for t in ts[::-1]],p.gold)
        p.line([leaf(t,0) for t in ts],p.brass,1.8)
    p.line([(61,209),(93,209),(110,205),(167,205),(187,207)],p.gleam,2)
    return p.finish()


def lantern():
    p = Print(2,[55,28,52],[235,115,63],[136,65,61])
    for i in range(28):
        a = i*pi/14
        p.line([(128+cos(a)*d,124+sin(a)*d) for d in (54,84 if i%2 else 94)],p.gold,1.3)
    for x,y in ((51,83),(196,60),(209,141),(54,174),(78,47),(188,184)):
        p.star(x,y,5)
    p.dot(128,123,72,"#b74d38")
    p.dot(128,123,64,"#ed8136")
    p.dot(128,123,57,p.gold)
    p.dot(128,55,20,p.ink)
    p.dot(128,55,16,p.gold)
    p.dot(128,55,12,"#67333c")
    p.fill([(61,92),(85,78),(113,53),(143,53),(172,78),(195,92),
            (195,101),(61,101)],p.ink)
    p.fill([(86,85),(116,60),(140,60),(170,85)],p.brass)
    p.fill([(90,85),(119,60),(127,60),(112,85)],p.gold)
    p.line([(67,93),(189,93)],p.gleam,3)
    p.fill([(75,98),(181,98),(165,179),(91,179)],p.ink)
    p.fill([(87,103),(169,103),(155,170),(101,170)],"#f0732e")
    p.fill([(92,104),(103,104),(115,166),(106,166)],p.gold)
    p.fill([(154,105),(163,105),(151,166),(142,166)],p.gold)
    p.fill([(128,165),(111,151),(108,135),(115,140),(127,109),(141,128),
            (146,148),(137,161)],p.gleam)
    p.fill([(128,165),(122,152),(128,140),(135,153)],"#ffa335")
    for x in (-1,1):
        p.line([(128+49*x,103),(128+34*x,175)],p.gold,2)
    p.fill([(95,174),(161,174),(178,193),(178,201),(78,201),(78,193)],p.ink)
    p.line([(95,179),(161,179)],p.brass,4)
    p.line([(84,193),(172,193)],p.gold,3)
    return p.finish()


def floodgate():
    p = Print(3,[26,37,74],[162,146,189],[57,122,154])
    p.dot(128,86,52,"#d59772")
    p.dot(128,86,47,p.gold)
    p.dot(128,86,40,p.gleam)
    for x,y in ((47,94),(64,62),(198,70),(168,37),(207,107)):
        p.star(x,y,4)
    # The paddles rise to different heights over three silver wakes.
    for i,top in enumerate((144,126,138)):
        x = 58+47*i
        p.fill([(x,98),(x+43,98),(x+43,top),(x,top)],p.ink)
        for y in range(105,top,8):
            p.line([(x+3,y),(x+37,y)],"#52658c",4)
        p.fill([(x,top),(x+42,top),(x+50,189),(x-12,192)],"#467da2")
        for j in range(10):
            px = x+4*j
            y = top+p.rng.uniform(1,8)
            p.line([(px,y),(px,156),(px+3*j-13,182+p.rng.uniform(-4,12))],
                   ("#8cd9dc","#d7edef","#244265")[j%3],1+j%3)
        p.line([(x,top),(x+40,top)],p.brass,3)
    for i in range(4):
        x = 57.5+47*i
        p.fill([(x-14,177),(x-9,93),(x+9,93),(x+14,177)],p.ink)
        p.line([(x-6,104),(x-9,168)],p.brass,3)
        for y in range(109,175,15):
            p.line([(x-6,y),(x+7,y)],"#52618a",2)
        p.fill([(x-12,99),(x-12,77),(x,58),(x+12,77),(x+12,99)],p.ink)
        p.line([(x-13,78),(x,58),(x+14,78)],p.gold,3)
        p.line([(x,79),(x,91)],p.gleam,5)
    p.line([(31,99),(226,99)],p.ink,15)
    p.line([(31,93),(226,93)],p.gold,3)
    p.line([(38,102),(218,102)],p.brass,2)
    for i in range(48):
        x,y = p.rng.uniform((40,172),(218,197))
        p.line([(x-5,y+2),(x,y),(x+5,y+1)],p.gleam if i%2 else "#92cbdf",1.75)
    return p.finish()


def tide():
    """The same back on all three picks, with no hint of the result."""
    p=Print(0,[12,38,53],[54,113,110],[24,77,94])
    p.fill([(15,15),(241,15),(241,241),(15,241)],"#123949")
    for i in range(-2,10):
        for j in range(-1,9):
            x,y=32*i+(j%2)*16,32*j
            p.line([(x,y),(x+16,y+32),(x+32,y)],"#266069",1.7)
            p.dot(x,y+20,1.8,p.brass)
    for x in (1,-1):
        for y in (1,-1):
            p.line([(128+x*a,128+y*b) for a,b in ((0,105),(60,67),(67,60),(105,0))],p.gold,3)
    p.dot(128,123,86,p.ink)
    p.dot(128,123,82,p.brass)
    p.dot(128,123,78,"#135253")
    for i in range(24):
        a=i*pi/12
        p.fill([(128+cos(a+v)*r,123+sin(a+v)*r)
                for r,v in ((58,-.10),(77 if i%2==0 else 69,0),(58,.10))],
               p.gold if i%2==0 else p.brass)
    p.dot(128,123,58,p.gold)
    p.dot(128,123,55,p.ink)
    p.dot(125,114,38,p.gleam)
    p.dot(137,104,34,p.ink)
    p.star(137,104,17)
    for i in range(3):
        p.line([(x,147+6*i+4*sin(x*.1+i*.43)) for x in range(89+i*5,167-i*5)],
               "#69c2b9" if i!=1 else p.gold,3)
    return p.finish()
