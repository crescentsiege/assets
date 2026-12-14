"""Six national service silhouettes fitted to the original player skeletons and A3 job clips."""
from dataclasses import dataclass, replace
from pathlib import Path
import sys
import tomllib
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'npc'))
import residents
import garments
import workwear
from proportions import Body
from assetlib import lod_thresholds
from sculpt import fixed
from tailor import Workshop, PACKAGE, RIG, resolutions
from counter import layers

@dataclass(frozen=True)
class ServiceBody(Body):
    job: str  # Supplies age shading to the original garment painter.


def panel(w,name,rows,joint,detail=4):
    w.patch(np.array(rows,dtype=float),name,fixed(joint),closed=False,detail=detail)


def fork(w,name,top,bottom,breadth,split):
    # Two hanging fronts follow the waist separately and swing free at the hem.
    for sign in (-1,1):
        rows=[]
        for y,width,opening,depth in ((bottom,breadth,split,.173),(.84,.182,.015,.197),
                                      (1.04,.16,.002,.154),(1.25,.16,0,.184),(top,.13,0,.158)):
            row=[]
            for u in np.linspace(0,1,8):
                x=opening+(width-opening)*u
                row.append((sign*x,y+.045*u*u,depth*(1-.47*u*u)+.006*np.cos(9*u)))
            rows.append(row if sign>0 else row[::-1])
        panel(w,name,rows,8)


def ledger(w):
    # A pair of board covers meet at the fold, with the lighter cut page block above.
    w.slot='upper'
    start = len(w.slots['upper'])
    for side in (-1,1):
        for cover in (True,False):
            rows=[]
            width=.151 if cover else .142
            for v in (0,.5,1):
                rows.append([(.342+side*u*width,.815+.245*v+.032*u,
                              .208-.119*v+.056*u+(.0 if cover else .010))
                             for u in (0,.5,1)])
            outward=(side>0) != cover
            panel(w,'ledger-hide' if cover else 'ledger-paper',rows if outward else rows[::-1],14)
    w.tube([(.342,.810,.208,.014,.014),(.342,1.068,.084,.014,.014)],8,'silver',fixed(14),3)
    # The clerk grips a leather loop riveted to the spine.
    w.tube([(.342,.838,.198,.019,.014),(.341,.832,.012,.019,.016),
            (.341,.898,.012,.019,.016),(.342,.965,.127,.019,.014)],
           8,'ledger-hide',fixed(14),4)
    workwear.fit_arm(w, start)



def dress(w,trade,lunar):
    base_job='guard' if trade=='herald' else trade
    workwear.dress(w,base_job)
    remove={'shield','shield-boss','helmet','collar-steel'} if trade=='herald' else {'velvet'}
    if trade=='banker' and lunar:remove.update({'chain','brass'})
    if trade=='smith' and lunar:remove.add('forge-apron')
    for patches in w.slots.values():
        patches[:]=[p for p in patches if p.material not in remove]
    w.slot='upper'
    if trade=='banker' and lunar:
        ledger(w)
    elif trade=='banker':
        w.loft([(1.25,0,.015,.209,.191),(1.36,0,0,.213,.172),(1.458,0,0,.123,.125)],
               20,'bronze',fixed(9),detail=4)
        for x in (-.132,-.067,0,.067,.132):
            z=.214-.32*abs(x)
            w.loft([(1.18,x,z,.021,.012),(1.275,x,z,.030,.014),(1.31,x,z,.022,.015)],
                   8,'tally',fixed(9),detail=3)
    elif trade=='smith' and lunar:
        fork(w,'split-hide',1.38,.41,.195,.045)
    elif trade=='smith':
        w.slot='hands'
        for i in range(3):
            x=.338-.010*i;y=.87+.06*i
            w.loft([(y,x,.032,.075,.080),(y+.025,x,.032,.082,.086),
                    (y+.076,x-.004,.028,.071,.073)],12,'tally',fixed(14),detail=4)
    elif lunar:
        fork(w,'herald-indigo',1.425,.33,.16,.071)
        w.loft([(1.274,0,-.008,.238,.191),(1.372,0,0,.267,.160),(1.465,0,0,.100,.117)],
               20,'silver-yoke',fixed(9),detail=3.5)
    else:
        def hem(a,v,pos):
            x,y,z=pos
            return x,y-.10*v*abs(np.sin(a))+.028*v*np.cos(a*5),z
        w.loft([(1.17,0,-.006,.286,.234),(1.36,0,-.004,.295,.202),(1.475,0,0,.114,.114)],
               24,'sun-mantle',fixed(9),deform=hem,detail=4)
        # Face the disc and its rays outwards on the chest, including at three-quarter view.
        for radius,z in ((.117,.225),(.080,.239)):
            w.tube([(0,1.296,z,.94*radius,radius),(0,1.296,z+.017,radius,radius)],
                   16,'bronze',fixed(9),detail=4)
        for a in np.arange(8)*np.pi/4:
            x,y=.137*np.cos(a),.137*np.sin(a)
            panel(w,'tally',[[(x*.80-.015,1.296+y*.80,.230),(x*.80+.015,1.296+y*.80,.231)],
                              [(x*1.23-.005,1.296+y*1.23,.222),(x*1.23+.005,1.296+y*1.23,.223)]],9)


def paint(person,lunar,body,p,s,t,rest,xyz,n):
    mat=p.material
    bases={'herald-indigo':(46,55,110),'sun-mantle':(143,46,40),'silver-yoke':(114,146,160),
           'split-hide':(105,66,43),'bronze':(175,119,57),'tally':(203,151,79),
           'silver':(162,188,196),'ledger-hide':(63,53,64),'ledger-paper':(221,208,166)}
    if mat not in bases:
        rgb=garments.paint(person,body,p,s,t,rest,xyz,n)
        if not lunar and body.job=='smith' and mat=='forge-apron':
            # Woven red waist binding and two narrow hem lines, with folds
            # picked up from the same leather and cloth light as the apron.
            height=rest[...,1]
            waist=np.abs(height-(1.01+.18*rest[...,0]))
            band=(waist<.052)|((height>.554)&(height<.584))|((height>.60)&(height<.613))
            tint=np.array((163,40,47))*(.8+.30*n[...,2]+.06*np.cos(s*30))[...,None]
            rgb=np.where(band[...,None],tint,rgb)
        if not lunar and mat=='tabard':
            rgb=rgb*np.array([1.65,1.04,.64])
        return rgb
    base=np.array(bases[mat])
    edge=np.minimum.reduce((s,1-s,t,1-t))
    value=.84+.13*n[...,1]+.12*n[...,2]
    if mat in ('bronze','tally','silver'):
        value+=.29*np.exp(-((s-.3)/.13)**2)+.23*np.exp(-((t-.91)/.06)**2)
        value-=.15*np.exp(-((t-.17)/.040)**2)
    elif mat=='ledger-paper':
        value-=.45*(np.cos(t*41)>.87)*((s>.15)&(s<.88))+.27*np.exp(-((s-.22)/.015)**2)
    else:
        value+=.09*np.sin(24*s+3*t)+.045*np.cos(53*s-5*t)-.16*np.exp(-((edge-.08)/.033)**2)
    rgb=base*value[...,None]
    if mat in ('herald-indigo','sun-mantle','silver-yoke','split-hide'):
        braid=np.exp(-((edge-.06)/.018)**2)+.58*np.exp(-((edge-.108)/.012)**2)
        rgb+=(np.array(person.trim)-rgb)*braid[...,None]
    return rgb


def build(row):
    town,trade,slug=row['zone'],row['trade'],row['slug']
    lunar=town=='stillmere'
    job='guard' if trade=='herald' else trade
    person=replace(residents.RESIDENTS[job],cloth=tuple(row['cloth']),trim=(190,205,200) if lunar else (223,175,97))
    attrs=vars(residents.BODIES[row['body']]).copy()
    attrs['hair_colour']=tuple(row['hair'])
    body=ServiceBody(**attrs,job=job)
    w=Workshop(body)
    dress(w,trade,lunar)
    patches=sum(w.slots.values(),[])
    for p in patches:
        if p.material in ('finger','toe','strand','plait','strap','accent','chain'):p.limit=1
        if p.material in ('tally','silver','brass','tie','hammer-shaft'):p.limit=min(2,p.limit)
    for group in w.slots.values():
        max(group,key=lambda p:p.width*p.height).limit=3
    rig=tuple((n,parent,tuple(body.bind(xyz,arm=i>=12))) for i,(n,parent,xyz) in enumerate(RIG))
    levels=[resolutions({'body':patches},max(i,1),int(1710*f),
                        {'face':(9,16) if i == 0 else (5,10),'nosepad':(2,6),'horn':(2,5)} if i<2 else {})
            for i,f in enumerate((1,.60,.30,.125))]
    prefix='npc/'+slug
    out=PACKAGE/prefix
    out.mkdir(exist_ok=True,parents=True)
    parts = layers(prefix, body, w.slots, rig, levels,
                   lambda *args: paint(person, lunar, *args), "livery")
    original=tomllib.loads((PACKAGE/'chr'/body.path/'base.cschr').read_text())
    (out/'resident.cschr').write_text(f'skeleton="{original["skeleton"]}"\ntimeline="npc/{job}/base.timeline.glb"\n'
        f'clips="npc/{job}/base.csclips"\ncollision="{prefix}/body.part.glb"\n[lod]\nthresholds={lod_thresholds(original["skeleton"])}\n[parts]\n{parts}')


if __name__=='__main__':
    for row in tomllib.loads((HERE/'people.toml').read_text())['resident']:
        if row['zone']==sys.argv[1]:build(row)
