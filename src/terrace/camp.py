"""The survey equipment, float moorings and warning frame of the old outlet."""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from terrace.banks import ROOT,P
sys.path.insert(0,str(ROOT/'src/sedge'))
from fittings import Shipyard,export,spar,OAK,IRON,ROPE,BRONZE,PAINT,SLATE
SIZES={'sounding-tent':(5.7,4.5,4.8),'datum-pair':(2.4,2.85,1.2),'float-cradle':(2.3,1.75,1.25),
       'wire-mast':(2.4,4.55,1.25),'proof-anvil':(2.0,1.2,1.3),'warning-frame':(4.9,5.1,1.55)}
from stitch import fit, weather


def parts(m,k):
    if k=='sounding-tent':
        w=2.68;z=2.36
        for side in (-1,1):
            a=side*w
            cloth=[(a,1.87,-z),(a,1.87,z),(0,4.04,z),(0,4.04,-z)]
            if side>0:cloth.reverse()
            m.simple_face(cloth,PAINT)
            m.simple_face([(x,y-.025,zz) for x,y,zz in reversed(cloth)],PAINT)
            m.box(a,0,0,.12,1.9,2*z,ROPE)
        m.box(0,0,-z,2*w,1.9,.12,ROPE);yield
        for zz in (-z,z):
            for xx in (-w,w):spar(m,(xx,1.87,zz),(0,4.07,zz),.085,OAK,6)
            m.box(0,-.18,zz,.15,4.43,.15,OAK)
        yield
    elif k=='datum-pair':
        for x,h in ((-.68,2.06),(.66,2.65)):
            m.loft([(-.25,x,0,.53,.53),(.34,x,0,.47,.47),(h,x,0,.27,.27),(h+.13,x,0,.21,.21)],8,SLATE)
            m.box(x,h*.5,.24,.37,h*.46,.085,PAINT)
        yield
        for i in range(7):
            for x in (-.68,.66):m.box(x,.76+i*.16,.34,.22 if i%3 else .37,.042,.06,BRONZE)
        yield
    elif k=='float-cradle':
        for x in (-.85,.85):m.box(x,-.25,0,.18,1.63,1.20,OAK)
        m.box(0,.45,0,2.22,.17,1.05,OAK)
        m.loft([(.66,0,0,.29,.30),(.82,0,0,.47,.48),(1.15,0,0,.44,.46),(1.40,0,0,.17,.18)],12,PAINT);yield
        for y in (.84,1.09):m.loft([(y,0,0,.47,.49),(y+.07,0,0,.46,.48)],12,BRONZE)
        m.box(0,1.4,0,.060,.44,.06,IRON);yield
    elif k=='wire-mast':
        m.loft([(-.28,0,0,.54,.53),(.46,0,0,.49,.45),(.57,0,0,.29,.29)],8,SLATE)
        m.box(0,.45,0,.25,3.76,.26,OAK);m.box(0,3.91,0,2.17,.19,.23,OAK);yield
        for x in (-.86,.86):
            spar(m,(x,3.92,0),(x*.35,.54,0),.034,BRONZE,5)
            m.loft([(3.97,x,0,.12,.12),(4.22,x,0,.14,.14),(4.38,x,0,.065,.065)],8,PAINT)
        yield
    elif k=='proof-anvil':
        m.loft([(-.25,0,0,.85,.64),(.52,0,0,.71,.57),(.63,0,0,.55,.48)],8,SLATE)
        m.box(0,.66,0,1.06,.34,.62,IRON);m.loft([(1.0,0,0,1.0,.49),(1.17,0,0,1.05,.48)],6,IRON);yield
        for x in (-.42,.42):m.box(x,.50,0,.14,.19,1.04,BRONZE)
        yield
    else:
        for x in (-1.96,1.96):
            m.loft([(-.40,x,0,.62,.67),(.52,x,0,.56,.60),(.68,x,0,.34,.38)],8,SLATE)
            m.box(x,.62,0,.38,3.87,.4,OAK)
        m.box(0,4.24,0,4.78,.43,.55,OAK)
        m.loft([(1.91,0,0,.91,.91),(2.05,0,0,.97,.97),(2.32,0,0,.68,.68),(3.22,0,0,.49,.49),(3.47,0,0,.19,.19)],16,BRONZE);yield
        spar(m,(0,3.44,0),(0,4.44,0),.095,IRON)
        for x in (-1.93,1.93):spar(m,(x,3.05,0),(x*.46,4.24,0),.13,OAK,6)
        m.loft([(1.74,0,0,.18,.18),(2.13,0,0,.10,.10)],8,IRON);yield
def pennant(m,x,y,z,length,drop):
    """A split tail hangs away from the staff, showing the wind over the water."""
    def panel(points,slot):
        m.simple_face(points,slot)
        m.simple_face(points[::-1],slot)
    def point(t,h):
        return x+t*length,y-drop*h-.15*t,z+.13*math.sin(t*5)
    for a,b,cloth in ((0,.18,BRONZE),(.18,.46,PAINT),(.46,.54,ROPE),(.54,.7,PAINT)):
        panel([point(a,0),point(b,0),point(b,1),point(a,1)],cloth)
    for h in (0,1):
        panel([point(.7,h),point(1,h),point(.7,.5)],PAINT)


def dial(m,x,y,z,r):
    """Rivet a double-sided tide dial to the beam."""
    for depth,size,slot in ((.13,r,BRONZE),(.16,.83*r,IRON),(.18,.67*r,ROPE)):
        spar(m,(x,y,z-depth),(x,y,z+depth),size,slot,16)
    for side in (-1,1):
        face = z+side*.19
        for i in range(9):
            s = i*.48-.35
            def tick(k):
                return x-r*k*math.cos(s),y+r*k*math.sin(s),face
            spar(m,tick(.48 if i%2==0 else .56),tick(.69),r*.033,IRON,5)
        spar(m,(x,y,face),(x+r*.36,y+r*.24,face),r*.062,PAINT,6)


def hood(m,w,d,h,rise):
    for side in (-1,1):
        def tile(a,b,slot):
            p = [(x,h+rise*(1-t),side*d*t) for x,t in ((a,0),(b,0),(b,1),(a,1))]
            m.simple_face(p,slot)
            m.simple_face([(x,y-.064,z) for x,y,z in reversed(p)],slot)
        tile(-w,w,PAINT)
        m.box(0,h-.16,side*d,2*w,.19,.14,BRONZE)
        for i in range(7):
            x = w*(i-3)/3
            spar(m,(x,h+rise+.03,0),(x,h,side*d),.062,OAK,5)
    m.box(0,h+rise,0,2*w+.11,.12,.14,BRONZE)


def rig(m,k):
    yield from parts(m,k)
    if k=='sounding-tent':
        # Both gables have a rain fly. The approach from the waygate looks
        # down the long side, so break up that face with taut canvas bands.
        for side in (-1,1):
            for z in (-2.28,-1.95,0,1.95,2.28):
                spar(m,(0,4.11,z),(side*2.77,1.88,z),.075,BRONZE,5)
            m.box(side*2.69,1.62,0,.16,.34,4.83,PAINT)
            for i in range(-3,4):
                m.box(side*2.7,-.38,i*.74,.18,2.27,.1,OAK)
            z = side*2.49
            m.box(0,1.83,z,5.42,.22,.16,OAK)
            for x in (-1.92,-1.17,1.17,1.92):
                m.box(x,-.16,z,.71,1.99,.12,PAINT)
            m.box(0,3.9,z,.16,1.57,.16,OAK)
            pennant(m,0,5.37,z,1.73*side,.85)
        yield
        for s in (-1,1):
            dial(m,0,2.76,2.5*s,.64)
    elif k=='datum-pair':
        for x,h in ((-.68,2.06),(.66,2.65)):
            m.box(x,h,0,.18,4.33-h,.18,OAK)
            spar(m,(x,h+.13,0),(x,.2+h,0),.32,BRONZE)
        m.box(0,4.14,0,2.74,.21,.26,OAK)
        hood(m,1.54,.84,4.36,.47)
        yield
        dial(m,0,3.35,0,.79)
    elif k=='float-cradle':
        for x in (-.98,.98):
            m.box(x,-1.08,0,.19,5.19,.2,OAK)
            spar(m,(x,2.82,0),(x*.27,4,0),.091,OAK)
        m.box(0,3.87,0,2.57,.22,.21,BRONZE)
        hood(m,1.48,.82,4.24,.61)
        yield
        for x in (-.3,.3):
            spar(m,(x,3.88,0),(0,1.79,0),.037,ROPE)
        pennant(m,.98,3.83,0,1.72,1.29)
    elif k=='wire-mast':
        m.box(0,3.72,0,.16,2.79,.16,OAK)
        for x in (-.93,.93):
            spar(m,(x,4.16,0),(0,5.04,0),.069,BRONZE)
        m.box(0,5.91,0,3.1,.15,.19,IRON)
        pennant(m,0,6.42,0,2.59,1.13)
        yield
        for side in (-1,1):
            x = side*1.43
            m.box(x,4.43,0,.045,1.44,.05,ROPE)
            m.loft([(4.16,x,0,.26,.26),(4.53,x,0,.17,.17),(4.61,x,0,.07,.07)],9,BRONZE)
        dial(m,0,3.47,.21,.49)
    elif k=='warning-frame':
        hood(m,2.82,1.12,4.97,1.13)
        for x in (-1.96,1.96):
            m.box(x,4.44,0,.22,2.54,.21,OAK)
            pennant(m,x,6.89,0,x*.84,.91)
            m.box(x,1.08,0,.52,.27,.55,PAINT)
            m.box(x,3.72,0,.53,.36,.55,BRONZE)
        yield
        for y,r in ((2.09,.93),(2.42,.69),(3.13,.53)):
            m.loft([(y,0,0,r,r),(y+.08,0,0,r-.03,r-.03)],16,IRON)
    else:
        for x in (-.81,.81):
            m.box(x,-.34,-.53,.15,2.46,.15,OAK)
        m.box(0,2,-.53,1.84,.13,.23,BRONZE)
        for x in (-.53,0,.53):
            m.box(x,1.31,-.53,.19,.69,.08,IRON)
    yield
    yield from fit(m,k)


def build():
    d=P/'obj/blocking/terrace'
    d.mkdir(exist_ok=True,parents=True)
    weather().save(d/'camp.png')
    for k,(w,h,l) in SIZES.items():export('terrace',k,lambda m:rig(m,k),lambda m:m.box(0,-.25,0,w,h+.25,l,0),'obj/blocking/terrace/camp.ktx2',Shipyard(),always_lods=True)
if __name__=='__main__':build()
