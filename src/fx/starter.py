"""Author Bellwater's eight starter skill families in metres and seconds (FXF-040)."""
from pathlib import Path
import sys,json,math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
ROOT=Path(__file__).resolve().parents[2]
# Each entry gives the gameplay stage, shape, drawing plane, width, life and height above the attachment.
SKILLS={
 "warrior":{"gate-step":[("release","gate","ground",1.55,.68,0),("guard","buckler","billboard",.73,1.2,.12)],
            "rim-strike":[("release","edge","billboard",.77,.35,0),("hit","fan","billboard",1.39,.52,0)]},
 "rogue":{"slipthorn":[("release","thorns","billboard",.92,.46,.04),("hit","cross","billboard",.62,.38,0)],
          "reedshot":[("cast","fletch","billboard",.50,.42,0),("projectile","quill","billboard",.58,.75,0),("hit","feathers","billboard",.96,.55,0)]},
 "mage":{"glasswake":[("cast","bead","billboard",.58,.72,0),("projectile","prism","billboard",.69,.86,0),("hit","shards","billboard",1.30,.63,0)],
         "cinder-ring":[("cast","coal","billboard",.52,.59,0),("target","embers","ground",1.83,.96,0)]},
 "priest":{"hearth-mend":[("cast","wick","billboard",.54,.62,0),("target","petals","billboard",.97,1.16,.20)],
           "quiet-ward":[("cast","seal","billboard",.57,.57,0),("ward","ward","ground",1.58,2.0,0),("crown","seal","billboard",.72,.88,1.50)]}}
PALETTES={"warrior":("#bf853f","#fff0ba"),"rogue":("#70ab99","#e5f0ce"),"mage":("#64a7ce","#ddfaff"),"priest":("#e49f62","#fff3c2")}
def glyph(shape,colour,frame):
    # Draw with a soft outer bloom and an opaque calligraphic core.
    n=512;im=Image.new("RGBA",(n,n));d=ImageDraw.Draw(im);mid=256
    accent,core=colour
    def pt(x,y):return (round(mid+x*213),round(mid+y*213))
    def line(points,width=2,color=core):d.line([pt(*q) for q in points],fill=color,width=max(2,int(width*4)),joint="curve")
    def poly(points,c=accent):d.polygon([pt(*q) for q in points],fill=c)
    def polar(a,r):return (math.cos(a)*r,math.sin(a)*r)
    def arc(r,a,b,width=2,c=core):
        line([polar(v,r) for v in np.linspace(a,b,52)],width,c)
    def diamond(x,y,w,h):
        poly([(x,y-h),(x+w,y),(x,y+h),(x-w,y)]);poly([(x,y-h),(x+w,y),(x,y+.2*h)],core)
    phase=frame/3;pi=math.pi
    if shape in {"gate","ward","embers","buckler","seal"}:
        count={"gate":2,"ward":6,"embers":9,"buckler":3,"seal":4}[shape]
        for j in range(count):
            a=(j/count)*2*pi-.33+phase*.11
            span=2*pi/count
            arc(.81,a,a+.81*span,2.7,accent);arc(.72,a+.08*span,a+.72*span,1.1)
            pos=polar(a,.81);diamond(*pos,.036,.067)
            if shape=="embers":
                outer=polar(a+.25*span,.92);poly([polar(a,.73),outer,polar(a+.45*span,.72)],core)
        if shape in {"seal","ward"}:
            for j in range(4):
                a=j*pi/2
                line([polar(a,.57),polar(a+.36,.30),polar(a+pi/2,.57)],1.7,accent)
            diamond(0,0,.09,.15)
        if shape=="buckler":
            line([(-.38,-.39),(.38,-.39),(.32,.12),(0,.47),(-.32,.12),(-.38,-.39)],2.8)
        if shape=="gate":line([(-.53,.24),(0,-.32),(.53,.24)],3)
    elif shape in {"edge","fan","cross","thorns"}:
        count={"edge":1,"fan":5,"cross":2,"thorns":2}[shape]
        for j in range(count):
            pts=[]
            for u in np.linspace(0,1,28):
                if shape=="fan": x=-.49+u*(.96+.17*j); y=.61-u*(1.45-.22*j)-.23*math.sin(pi*u)
                else:
                    x=-.9+1.8*u;y=.58-1.04*u-.40*math.sin(pi*u)
                    if j%2:y=-y+.10
                pts.append((x,y))
            poly(pts+[(x,y+(.08+.025*phase)*math.sin(pi*i/(len(pts)-1))) for i,(x,y) in reversed(list(enumerate(pts)))])
            line(pts,1.4)
            if shape=="thorns":
                for i in (7,12,19):x,y=pts[i];poly([(x,y),(x+.035,y-.14),(x+.10,y)])
    elif shape in {"fletch","quill","feathers"}:
        count=3 if shape=="feathers" else 1
        for j in range(count):
            a=-.76+(j-(count-1)/2)*.73
            p=np.array([math.cos(a),math.sin(a)]);v=np.array([-p[1],p[0]])
            def f(x,y):return tuple(x*p+y*v)
            line([f(-.83,0),f(.85,0)],1.7)
            for i in range(6):
                x=-.76+i*.155;w=.27*(1-i/8)
                poly([f(x,0),f(x-.095,w),f(x+.14,w*.64),f(x+.19,0)])
                poly([f(x,0),f(x-.09,-w),f(x+.14,-w*.58),f(x+.19,0)],core)
    elif shape in {"bead","prism","coal","shards"}:
        count=7 if shape=="shards" else 1
        for j in range(count):
            a=2*pi*j/count+.24;dist=.34+.18*((j*3)%4)/3 if count>1 else 0
            x,y=polar(a,dist);size=.24 if count>1 else .73
            angles=np.array([-.50*pi,-.18*pi,.49*pi,.87*pi])*1.+(.63*a if count>1 else 0)
            pts=[(x+size*math.cos(b)*.72,y+size*math.sin(b)) for b in angles]
            poly(pts);poly([pts[0],pts[1],(x,y),pts[3]],core);line([pts[0],(x,y),pts[2]],1.5)
        if shape in {"bead","coal"}:arc(.79,-pi*.81,pi*.45,1.2,accent)
    elif shape in {"wick","petals"}:
        for j in range(5 if shape=="petals" else 3):
            a=j*2*pi/(5 if shape=="petals" else 3)-pi/2
            p=np.array(polar(a,1));v=np.array([-p[1],p[0]])
            pts=[p*.13,p*.43+v*.18,p*.83,p*.47-v*.19]
            poly(pts);line([p*.13,p*.50,p*.77],1.5)
        diamond(0,0,.12,.15)
    else:diamond(0,0,.19,.79)
    glow=im.filter(ImageFilter.GaussianBlur(10));glow.alpha_composite(im)
    return glow.resize((128,128),Image.Resampling.LANCZOS)
def val(v):return json.dumps(v)
def bundle(prefix,stage,shape,kind,width,duration,offset,skill):
    common=[f'life = {duration:.4f}','', '[[part]]',f'kind = "{kind}"','address = "clamp"',
            f'life = {duration*.48:.4f}',f'fade_in = {duration*.16:.4f}',f'fade_out = {duration*.36:.4f}',
            f'offset = [0, {offset}, 0]',f'frames = {{ pattern = "{prefix}/{shape}-#.ktx2", count = 4 }}',
            f'frame_rate = {5/duration:.4f}','loop_frames = true']
    if kind=="ground":common+=['[part.ground]',f'size = [{.73*width:.3f}, {.73*width:.3f}]',f'grow = [{.43*width/duration:.3f}, {.43*width/duration:.3f}]','lift = 0.035']
    else:common+=['[part.billboard]','board_count = 1',f'width = {width:.3f}',f'height = {width:.3f}',f'grow = [{width*.18:.3f}, {width*.18:.3f}]']
    gather=stage=="cast"; upwards=skill in {"quiet-ward","hearth-mend","cinder-ring"}
    speed=.65 if gather or upwards else 1.6
    common+=['','[[part]]','kind = "particle"',f'life = {duration*.43:.3f}',f'fade_out = {duration*.45:.3f}',
             f'frames = ["{prefix}/mote-0.ktx2"]','address = "clamp"','[part.particle]',
             f'max_particles = {16 if gather else 24}',f'emit = "{ "gather" if gather else "spread" }"',
             f'burst = {3 if gather else 5}',f'emit_interval = {duration*.16:.4f}','size_min = 0.032','size_max = 0.105',
             f'life_min = {duration*.17:.4f}',f'life_max = {duration*.45:.4f}',
             'box_min = [-0.22, -0.03, -0.16]','box_max = [0.22, 0.20, 0.16]','gather_point = [0,0.08,0]',
             f'emit_direction = {val([0,1,.08] if upwards or gather else [.33,.58,.48])}',f'spread = {72 if upwards else 115}',
             f'speed = {speed}',f'gravity = {-0.35 if upwards else .86}','texture_spin = 1.1',
             'keys = ["#eaddb900","#fff8ddff","#eac88dc0","#a59b8b00"]']
    return '\n'.join(common)+'\n'
def build(role):
    dest=ROOT/'package/fx/starter'/role;dest.mkdir(parents=True,exist_ok=True)
    for skill,stages in SKILLS[role].items():
        palette=("#e16c38","#ffdb87") if skill=="cinder-ring" else PALETTES[role]
        for stage,shape,kind,w,duration,y in stages:
            for i in range(4):glyph(shape,palette,i).save(dest/f'{shape}-{i}.png')
            prefix=f'fx/starter/{role}'
            (dest/f'{skill}-{stage}.effect.toml').write_text(bundle(prefix,stage,shape,kind,w,duration,y,skill))
    glyph("mote",PALETTES[role],0).save(dest/'mote-0.png')
if __name__=="__main__":build(sys.argv[1])
