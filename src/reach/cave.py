"""A vaulted slate cleft with a traversable mouth and a dark, narrowing recess."""
from math import pi,cos,sin
from PIL import Image,ImageEnhance
from shapes import *

def arch(m,detail):
    sections=((3.1,2.34,3.28,0.),(1.30,2.56,3.47,.10),(-1.7,2.18,3.25,-.27),
              (-4.42,1.68,2.73,-.58),(-6.5,1.17,2.05,-.78))
    def pt(row,i,outside):
        z,w,h,shift=sections[row];a=i*pi/10
        w+=(1.76+.25*sin(2*a+row)) if outside else .10*sin(3*a+row)
        h+=1.45+.39*sin(3*a+.4*row) if outside else 0
        return (shift+cos(a)*w,-.43+sin(a)*h,z+.33*sin(3*a+.63*row))
    for i in range(10):
        m.face([pt(0,i,0),pt(0,i,1),pt(0,i+1,1),pt(0,i+1,0)],STONE)
        for j in range(4):
            m.face([pt(j,i,0),pt(j,i+1,0),pt(j+1,i+1,0),pt(j+1,i,0)],(BARK,LEAF,NEEDLE,NEEDLE)[j])
            m.face([pt(j,i,1),pt(j+1,i,1),pt(j+1,i+1,1),pt(j,i+1,1)],STONE)
        m.face([(-.78,-.44,-6.8),pt(4,i,0),pt(4,i+1,0)],NEEDLE)
    if detail:
        for x,z,w,h in ((3.61,1.20,2.12,3.12),(-3.98,.6,2.03,3.67),(4.42,-1.8,2.48,4.5),
                         (-4.86,-2.60,2.34,3.38),(1.78,-4.73,2.16,4.73),(-2.84,-5.16,2.48,4.21)):
            m.loft([(-.55,x,z,w*.91,w*.83),(.42,x,z,w,w*.92),
                    (h*.63,x-.18,z,w*.82,w*.74),(h,x+.26,z-.3,w*.44,w*.43)],7,WOOD)

def cleft(m):
    arch(m,True)
    yield
    for i in (1,2,3,6,8,9):
        a=i*pi/10
        x=2.65*cos(a); y=3.16*sin(a)
        m.loft([(y-.24,x,2.98,.06,.11),(y+.08,x+.03,3.05,.20,.19),
                (y+.51,x+.07,2.91,.30,.26)],6,STONE)
        yield
    for i in range(9):
        x=(1 if i%2 else -1)*(2.10+.21*(i%3));z=3.15-.91*i
        m.loft([(-.28,x,z,.43,.39),(.14,x,z,.48,.32),(.29,x-.07,z+.1,.24,.21)],6,BARK)
    yield

def build():
    dest=PACKAGE/"obj/blocking/cave"
    dest.mkdir(parents=True,exist_ok=True)
    atlas=Image.new("RGB",(768,768))
    for i,factor in enumerate((1.04,.89,.78,.66,1.07,.67,.57,.35,.16)):
        name="slate-rock" if i%3!=1 else "scree-rock"
        tile=Image.open(PACKAGE/f"terrain/tiles/{name}.png").convert("RGB")
        tile=ImageEnhance.Brightness(tile).enhance(factor)
        atlas.paste(tile,(256*(i%3),256*(i//3)))
    atlas.resize((512,512),Image.Resampling.LANCZOS).save(dest/"slate-vault.png")
    export("cave","slate-cleft",cleft,lambda m:arch(m,False),texture="obj/blocking/cave/slate-vault.ktx2")
if __name__=="__main__":build()
