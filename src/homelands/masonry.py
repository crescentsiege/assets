"""Painted limestone and canyon ashlar kits. Doors and standards face local +Z."""
import math
import sys
from PIL import Image, ImageDraw
import numpy as np
from land import ROOT, P

sys.path.insert(0,str(ROOT/'src/reach'))
from shapes import Surface, export

STONE, ROOF, METAL, WOOD, BANNER, DOOR, LIGHT, TRIM = range(8)
SIZES={'bank':(12,9), 'forge':(10,8), 'herald':(8,6), 'gate':(10,4),
       'landing':(7,5), 'bind-stone':(1.2,1.1), 'awning':(6,4), 'parapet':(5,1)}
LEAF, BED = 8, 9

class Masonry(Surface):
    @staticmethod
    def map_uv(mat,u,v):
        if mat == BED:
            return ((3+.015+.97*u)/4, (1+.56+.43*v)/2)
        if mat == TRIM:
            v *= .54
        if mat == LEAF:
            return ((1+.03+.94*u)/4, (1+.865+.125*v)/2)
        if mat == DOOR:
            v *= .84
        return ((mat%4+.015+.97*u)/4,(mat//4+.008+.984*v)/2)
    def face(self,points,mat,coords=None):
        if mat in (STONE, ROOF) and len(points)==4:
            return super().face(points,mat,coords)
        self.simple_face(points,mat,coords)


def base_atlas(town):
    """The Weir arrivals and home towns start from the same stonework."""
    lunar=town=='stillmere'
    bases=([(202,204,184),(73,97,111),(173,191,192),(91,76,59),(56,65,109),(58,64,69),(222,186,117),(168,173,155)] if lunar else
           [(197,148,105),(155,74,49),(175,121,59),(94,66,49),(142,51,47),(64,52,48),(238,149,62),(148,96,70)])
    rng=np.random.default_rng(447+int(lunar))
    atlas=Image.new('RGB',(512,512));y,x=np.mgrid[:256,:128]
    for k,base in enumerate(bases):
        base=np.array(base);shade=.96+.07*(1-y/256)+rng.normal(0,.018,y.shape)
        if k==WOOD:shade+=.09*np.cos(x*.42)+.04*np.cos(x*.88+y*.018)
        if k==METAL:shade+=.18*np.cos(x/20+y/67)
        if k==BANNER:shade+=.12*np.cos(x/8+.4*np.sin(y/60))
        im=Image.fromarray(np.uint8(np.clip(shade[...,None]*base,0,255)));d=ImageDraw.Draw(im)
        color=lambda mult:tuple(np.uint8(np.clip(base*mult,0,255)))
        if k in (STONE,ROOF,TRIM):
            ht={STONE:34,ROOF:23,TRIM:51}[k]
            for row,b in enumerate(range(-ht,256,ht)):
                for a in range(-64+(29 if row%2 else 0),128,58):
                    tint=rng.uniform(.92,1.04);d.rounded_rectangle((a,b,a+57,b+ht-1),2,fill=color(tint),outline=color(.80))
                    d.line((a+2,b+2,a+52,b+2),fill=color(tint*1.07))
                    for _ in range(23):
                        u=a+int(rng.integers(3,52));v=b+int(rng.integers(3,ht-2))
                        d.line((u,v,u+int(rng.integers(1,6)),v),fill=color(tint*rng.uniform(.92,1.05)))
        if k in (DOOR,LIGHT):
            d.rounded_rectangle((6,4,121,253),radius=20,outline=color(.49),width=5)
            for a in range(16,120,15):d.line((a,18,a,251),fill=color(.69),width=2)
            for b in (50,162,229):d.rectangle((4,b,123,b+4),fill=color(.65))
        if k==BANNER:
            ink=(235,230,184) if lunar else (246,192,99)
            for a in (6,11,116,121):d.line((a,0,a,255),fill=ink,width=2)
            if lunar:
                d.ellipse((24,66,98,146),fill=ink);d.ellipse((39,54,104,131),fill=color(.98))
            else:
                d.ellipse((42,85,86,129),fill=ink)
                for a in np.arange(12)*math.pi/6:
                    d.line((64+27*math.cos(a),107+27*math.sin(a),64+39*math.cos(a),107+39*math.sin(a)),fill=ink,width=3)
            d.line((6,191,64,226,122,191),fill=ink,width=3)
        if k == TRIM and not lunar:
            for b in range(140,256):
                for a in range(128):
                    phase=(b+1.6*math.sin(a*.061)+.7*math.cos(a*.22))%34
                    pigment=np.array((193,137,99)) if phase<17 else np.array((208,155,110))
                    light=.96+.14*math.exp(-((phase-18)/1.6)**2)-.10*math.exp(-((phase-4)/1.4)**2)
                    im.putpixel((a,b),tuple(np.uint8(pigment*(light+rng.normal(0,.018)))))
        if k == DOOR:
            for b in range(219,256):
                for a in range(128):
                    rib = .91+.14*np.cos(a*.103)+.22*np.exp(-((a-64)/5)**2)
                    im.putpixel((a,b),tuple(np.uint8(np.array((104,141,111))*rib)))
        atlas.paste(im,(k%4*128,k//4*256))
    return atlas


def atlas(town,out):
    atlas=base_atlas(town)
    if town=="stillmere":
        from arcade import decorate
        decorate(atlas)
    else:
        from brickwork import age
        age(atlas)
    atlas.save(out)


def wall(m,x,y,z,w,h,d,mat=STONE):m.box(x,y,z,w,h,d,mat)


def arch(m,x,y,z,r,depth,thick,mat=TRIM):
    for a,b in zip(np.linspace(0,math.pi,12)[:-1],np.linspace(0,math.pi,12)[1:]):
        def point(t,rad,dz):return (x+rad*math.cos(t),y+rad*math.sin(t),z+dz)
        for ends in [[(a,r,depth),(a,r+thick,depth),(b,r+thick,depth),(b,r,depth)],
                     [(b,r,0),(b,r+thick,0),(a,r+thick,0),(a,r,0)],
                     [(a,r,0),(a,r,depth),(b,r,depth),(b,r,0)],
                     [(b,r+thick,0),(b,r+thick,depth),(a,r+thick,depth),(a,r+thick,0)]]:
            m.simple_face([point(*e) for e in ends],mat)


def canopy(m,x,y,z,w,d,h,mat=ROOF):
    # Hipped roof with a sharp ridge; folded cloth canopies use the same cut.
    a,b=w/2,d/2; ridge=max(.35,a-b*.53)
    pts=[(x-a,y,z+b),(x+a,y,z+b),(x+a,y,z-b),(x-a,y,z-b)]
    l=(x-ridge,y+h,z);r=(x+ridge,y+h,z)
    for face in ([pts[0],pts[1],r,l],[pts[1],pts[2],r],[pts[2],pts[3],l,r],[pts[3],pts[0],l]):
        m.face(face,mat)
        m.simple_face(list(reversed(face)),mat)
    m.simple_face(list(reversed(pts)),WOOD)


def pennant(m,x,y,z,w,h):
    pts=[(x-w/2,y,z),(x+w/2,y,z),(x+w*.45,y-h*.80,z+.12),(x,y-h,z+.18),(x-w*.46,y-h*.82,z+.12)]
    uv=[(0,0),(1,0),(.96,.84),(.5,1),(.04,.85)]
    for poly,coords in ((pts,uv),(pts[::-1],uv[::-1])):m.simple_face(poly,BANNER,coords)


def col(m,x,z,y,h,r,mat=TRIM):
    m.loft([(y,x,z,r*1.25,r*1.25),(y+.25,x,z,r,r),(y+h-.25,x,z,r*.80,r*.80),
            (y+h,x,z,r*1.28,r*1.28)],8,mat)


def planted_agave(m,x,z,scale):
    m.loft([(-.16,x,z,.8*scale,.8*scale),(.53*scale,x,z,1.05*scale,1.05*scale),
            (.67*scale,x,z,1.08*scale,1.08*scale)],10,TRIM)
    agave_leaves(m,x,z,scale,.58*scale)


def agave_leaves(m,x,z,scale,base):
    for ring,(count,length,height) in enumerate(((11,1.35,1.08),(7,.83,1.53))):
        for index in range(count):
            angle = 2*math.pi*index/count + .31*ring
            co,si = math.cos(angle),math.sin(angle)
            def point(radius,side,y):
                return (x+scale*(co*radius-si*side),base+scale*y,z+scale*(si*radius+co*side))
            stem=point(.02,0,0);tip=point(length,0,height)
            left=point(.44,-.18,.48);right=point(.44,.18,.48);rib=point(.49,0,.40)
            for face in ((stem,left,rib),(left,tip,rib),(rib,tip,right),(stem,rib,right)):
                for side in (face,face[::-1]):m.simple_face(side,LEAF)


def shapes(m,town,k):
    yield from shell(m,town,k)
    if town=="stillmere" and k!="bind-stone":
        from arcade import arcade
        arcade(m,k)
        yield
    elif town=="embercut" and k!="bind-stone":
        from brickwork import street
        street(m,k)
        yield


def facing(m):
    """Return the cut sandstone into the solid core at both ends."""
    xs = (-2.47,-1.76,.08,1.49,2.47)
    # Each bedding seam is one row shared by the two adjoining courses.
    # The ends follow the entire profile, including the projecting lip.
    rows = []
    for i in range(6):
        for fraction,depth in ((0,.54),(.21,.69),(.75,.77)):
            y = -5.50+.94*(i+fraction)
            rows.append([(x,y+.061*math.sin(x*1.4+i),
                          -depth-.061*math.sin(x*1.6+i*.76)) for x in xs])
    rows.append([(x,.14,-.56) for x in xs])

    def back(p):
        return (p[0],p[1],-.32)

    for lower,upper in zip(rows,rows[1:]):
        for j in range(4):
            face = [lower[j+1],lower[j],upper[j],upper[j+1]]
            m.simple_face(face,BED)
            m.simple_face([back(p) for p in reversed(face)],BED)
        for j in (0,4):
            a,b = lower[j],upper[j]
            side = [a,b,back(b),back(a)]
            m.simple_face(side if j==4 else side[::-1],BED)
    for row in (rows[0],rows[-1]):
        for a,b in zip(row,row[1:]):
            cap = [b,a,back(a),back(b)]
            m.simple_face(cap if row is rows[-1] else cap[::-1],BED)


def stall_frame(m):
    for x in (-2.65,2.65):
        for z in (-1.68,1.68):col(m,x,z,-.2,3.25,.16,WOOD)
    canopy(m,0,3.03,0,6.4,4.6,1.24,BANNER);yield
    wall(m,0,1.03,0,4,.22,1.5,WOOD)
    for x in (-1.55,1.55):wall(m,x,0,0,.22,1.04,1.3,WOOD)
    wall(m,0,-.25,-1.53,5.35,2.92,.36,STONE)


def shell(m,town,k):
    lunar=town=='stillmere';w,d=SIZES[k]
    if k in ('bank','forge'):
        h=5.3 if k=='bank' else 4.0
        wall(m,0,-3.15,0,w+.6,3.75,d+.6,TRIM);wall(m,0,.55,0,w,h,d)
        wall(m,0,h+.53,0,w+.52,.34,d+.52,TRIM)
        canopy(m,0,h+.86,0,w+1.3,d+1.2,2.9 if lunar else 1.05)
        if k=='forge':
            wall(m,-w*.30,h,-d*.22,1.9,4.35,1.7,TRIM)
            wall(m,-w*.30,h+4.1,-d*.22,2.15,.68,1.94,METAL)
        else:
            m.loft([(h+.7,0,0,2.9,2.8),(h+3.0,0,0,2.7,2.6),(h+3.40,0,0,2.85,2.78)],12,TRIM)
            m.loft([(h+3.38,0,0,2.93,2.85),(h+4.8,0,0,2.2,2.1),(h+5.83,0,0,.26,.26)],12,METAL if lunar else ROOF)
        yield
        # A dressed threshold and two risers form the apron for scales or tools.
        wall(m,0,-.52,d*.5+.75,w+.7,.62,3.15,STONE)
        wall(m,0,-.26,d*.5+2.58,w*.68,.29,.62,TRIM)
        wall(m,0,.08,d/2+.045,2.2,3,.18,DOOR)
        for x in (-w*.36,w*.36):
            wall(m,x,1.18,d/2+.05,1.4,2.0,.18,LIGHT)
            for off in (-.79,.79):wall(m,x+off,1.06,d/2+.19,.16,2.3,.2,TRIM)
            wall(m,x,3.17,d/2+.12,1.9,.24,.42,TRIM)
        for x in (-1.37,1.37):col(m,x,d*.5+.6,0,2.9,.27)
        arch(m,0,2.90,d*.5+.37,1.1,.46,.52)
        if k=='forge':
            canopy(m,w*.28,2.75,d*.5+1.2,w*.58,3.1,.85,BANNER)
            for x in (0,w*.53):col(m,x,d*.5+2.5,0,2.78,.12,WOOD)
        else:
            for x in (-w*.52,w*.52):
                for zz in (-d*.47,d*.47):wall(m,x,0,zz,.65,h+.82,.66,TRIM)
                pennant(m,x*.79,h+.37,d/2+.29,.84,1.84)
        # Narrow recessed windows and cut-stone sills break up the side streets.
        for side in (-1,1):
            for zz in (-d*.28,d*.18):
                wall(m,side*(w*.5+.04),1.42,zz,.14,1.70,1.05,DOOR)
                wall(m,side*(w*.5+.13),1.28,zz,.31,.18,1.38,TRIM)
                wall(m,side*(w*.5+.13),3.09,zz,.30,.18,1.34,TRIM)
        wall(m,0,.11,d*.5+.57,3.9,.24,1.2,TRIM)
        if not lunar:planted_agave(m,-w*.43,d*.5+1.1,.92)
        yield
    elif k in ('herald','gate'):
        sep=3.72 if k=='gate' else 2.95
        for x in (-sep,sep):
            wall(m,x,-.75,0,1.85,1.3,d*.90,TRIM)
            wall(m,x,.55,0,1.43,4.72,d*.77)
            wall(m,x,5.2,0,2.02,.65,d,TRIM)
            m.loft([(5.81,x,0,1.07,1.15),(7,x,0,.48,.5),(7.6,x,0,.08,.08)],8,METAL)
        arch(m,0,4.35,-.72,sep-.65,1.44,.74)
        yield
        for x in (-sep,sep):pennant(m,x,5.55,d*.5+.05,1.21,3.4)
        if lunar:
            # A crescent with tapered horns, raised above the centre keystone.
            height=4.35+sep+.77
            for a,b in zip(np.linspace(.66,5.62,18)[:-1],np.linspace(.66,5.62,18)[1:]):
                def rim(t,inside):
                    amount=.48*math.sin((t-.66)*math.pi/(5.62-.66)) if inside else 0
                    return ((1.28-amount)*math.cos(t),height+1.18+(1.28-amount)*math.sin(t),.10)
                poly=[rim(a,False),rim(b,False),rim(b,True),rim(a,True)]
                if a==.66:poly=poly[:3]
                if abs(b-5.62)<1e-6:poly=[poly[0],poly[1],poly[-1]]
                for v in (poly,poly[::-1]):m.simple_face(v,METAL)
        else:
            for dz in (-.09,.09):
                angles=np.arange(16)*math.pi/8
                pts=[(1.05*math.cos(t),8.9+1.05*math.sin(t),dz) for t in angles]
                if dz<0:pts.reverse()
                m.simple_face(pts,METAL,[(.5+x/2.5,.5-(y-8.9)/2.5) for x,y,z in pts])
                for t in angles[::2]:
                    verts=[(r*math.cos(t+offset),8.9+r*math.sin(t+offset),dz) for r,offset in [(1.07,-.13),(1.66,0),(1.07,.13)]]
                    m.simple_face(verts if dz>0 else verts[::-1],METAL)
        yield
    elif k=='landing':
        if lunar:
            # Twin stone arches span the mill inlet. Their soffits stay above water.
            wall(m,0,-.27,0,16,.38,4.6,STONE)
            for x in (-6.7,0,6.7):
                wall(m,x,-2.65,0,1.35,2.6,4.8,TRIM)
            for x in (-3.35,3.35):
                for side in (-2.27,1.98):arch(m,x,-2.5,side,2.45,.3,.45)
            yield
            for z in (-2.22,2.22):
                wall(m,0,.1,z,16,.62,.37,STONE)
                wall(m,0,.72,z,16.2,.15,.46,TRIM)
                for x in (-7.6,0,7.6):wall(m,x,-.14,z,.58,1.26,.61,TRIM)
        else:
            m.loft([(-.64,0,0,3.35,2.75),(.55,0,0,3.35,2.75),(.84,0,0,2.95,2.4)],12,TRIM);yield
            for x in (-2.45,2.45):
                for z in (-1.60,1.60):col(m,x,z,.8,3.3,.27)
            canopy(m,0,4.03,0,6.6,5.4,1.1,ROOF)
            from cistern import basin
            basin(m)
            for x in (-3.1,3.1):planted_agave(m,x,1.8,.75)
        yield
    elif k=='awning':
        yield from stall_frame(m)
        for x in (-1.5,-.6,.65,1.36):m.loft([(1.25,x,0,.28,.28),(1.75,x,0,.38,.38),(1.90,x,0,.23,.23)],8,TRIM)
        pennant(m,2.4,3.1,1.59,.66,1.14)
        yield
    elif k=='bind-stone':
        m.loft([(-.48,0,0,.78,.74),(.29,0,0,.70,.69),(.61,0,0,.46,.44),(2.6,0,0,.37,.37),(3.15,0,0,.13,.13)],8,STONE);yield
        pennant(m,0,2.44,.48,.64,1.3);wall(m,0,.55,0,1.15,.15,1.1,METAL);yield
    else:
        wall(m,0,-5.5,0,5,5.60,1,STONE)
        wall(m,0,.1,0,5.10,.25,1.22,TRIM)
        for x in (-2.21,2.21):wall(m,x,-5.3,.43,.63,5.8,.46,TRIM)
        if not lunar:
            facing(m)
        yield
        wall(m,0,.18,.43,4.8,.12,.45,TRIM)
        yield


def hull(m,k,town):
    w,d=SIZES[k]
    if k in ('gate','herald'):
        sep=3.72 if k=='gate' else 2.95
        for x in (-sep,sep):m.box(x,-.7,0,2,7,d,TRIM)
    elif k=='landing' and town=='stillmere':
        m.box(0,-.27,0,16,.38,4.6,TRIM)
        for z in (-2.22,2.22):m.box(0,.1,z,16,.77,.4,TRIM)
    elif k=='parapet':m.box(0,-5.5,0,5,6,1.22,TRIM)
    elif k=='landing':m.box(0,-.7,0,w,1.05,d,TRIM)
    else:m.box(0,-.7,0,w,{'bank':7,'forge':5,'awning':3.4,'parapet':2,'bind-stone':3.3}[k],d,TRIM)


def wash_stones(mesh):
    # Split blocks have broad, light-catching beds and unequal broken ends.
    for x,z,width,depth,height,skew in ((0,0,1.48,.87,1.32,.35),(-1.42,.35,.83,.65,.70,-.18),
                                        (.97,.79,.55,.44,.42,.13)):
        rings=[]
        for v,radius in ((-.22,.79),(.22,1),(.68,.89),(1,.57)):
            ring=[]
            for i in range(7):
                a=2*math.pi*i/7+.15
                uneven=1+.105*math.sin(3*a+skew)
                ring.append((x+width*math.cos(a)*radius*uneven+skew*v,
                             height*(v+.11*math.cos(a)*v),z+depth*math.sin(a)*radius*uneven))
            rings.append(ring)
        for lower,upper in zip(rings,rings[1:]):
            for i in range(7):
                j=(i+1)%7
                mesh.simple_face([lower[j],lower[i],upper[i],upper[j]],BED)
        top=rings[-1]
        centre=tuple(sum(p[k] for p in top)/len(top) for k in range(3))
        for i in range(7):mesh.simple_face([centre,top[(i+1)%7],top[i]],BED)
    yield
    agave_leaves(mesh,-1.38,-.53,.64,0)
    yield


def build(town):
    folder=P/'obj/blocking'/town;folder.mkdir(exist_ok=True,parents=True)
    atlas(town,folder/'stonework.png')
    for k in SIZES:
        if town=="embercut" and k=="bind-stone":continue  # The court reuses the Copper haul beacon.
        export(town,k,lambda m:shapes(m,town,k),lambda m:hull(m,k,town),
               f'obj/blocking/{town}/stonework.ktx2',Masonry(),always_lods=True)

    if town=='embercut':
        export(town,'wash-stones',wash_stones,lambda m:m.box(-.31,-.18,.08,3.55,1.31,1.57,TRIM),
               'obj/blocking/embercut/stonework.ktx2',Masonry(),always_lods=True)
