"""Working silhouettes and garment painting for the six Bellwater residents."""
from dataclasses import dataclass, replace
from math import pi
import sys
import numpy as np
import residents
from proportions import Body
from sculpt import fixed
from pigments import colour

# Height, shoulder width, depth, extra waist breadth, and age in years.
FITS={"merchant":(.92,1.11,1.14,.21,52),"guard":(1.055,1.13,1.08,.02,38),
      "smith":(.96,1.07,1.10,.04,46),"healer":(.97,.95,.95,.01,67),
      "quest-giver":(1.04,.97,.93,0,33),"banker":(.95,1.01,1.12,.17,62)}
@dataclass(frozen=True)
class Fitting(Body):
    job:str
    def bind(self,points,arm=False):
        a=super().bind(points,arm)
        h,w,d,belly,age=FITS[self.job]
        y=a[...,1].copy()
        waist=np.exp(-((y-1.05)/.20)**2)
        a[...,0]*=w+belly*waist
        a[...,1]*=h
        a[...,2]*=d+belly*waist
        a[...,2]+=(age-33)*.0008*np.clip((y-1.08)/.42,0,1)
        return a
def fit(key,body):
    return Fitting(**vars(body),job=key)

def fit_arm(w, start):
    """Match the reach of the sleeve and palm, without the tunic waist taper."""
    group = w.slots["upper"]
    for i in range(start, len(group)):
        panel = group[i]
        group[i] = replace(panel, xyz=w.b.bind(panel.rest, arm=True))


SCOUT_GRIP = .74


def grip_frame(w, side, scale):
    """Fit a cylindrical grip to the knuckles in the hand’s local frame."""
    from surfaces import unit

    hands = w.slots["hands"]
    palm, = [p for p in hands if p.material == "palm" and side*p.xyz[0,0,0] > 0]
    fingers = [i for i,p in enumerate(hands) if p.material == "finger" and side*p.xyz[0,0,0] > 0]
    # Lay the haft across the knuckles. Keep the little finger at the
    # butt end and curl the thumb back over the first two fingers.
    if w.b.job == "quest-giver":
        # Tip the top of the grip forward, keeping the bell outside
        # the thigh on the backswing.
        along = unit(np.array([0., .22, 1.]))
        centre = palm.xyz[0,:-1].mean(0) + (-.002, .021, -.008)
    else:
        roots = np.array([hands[i].xyz[-1,:-1].mean(0) for i in fingers[:4]])
        along = unit(roots[0]-roots[-1])
        centre = roots.mean(0)
    inside = -side*unit(np.cross(along, palm.xyz[0,:-1].mean(0)-palm.xyz[-1,:-1].mean(0)))
    down = -side*np.cross(inside, along)
    grip = centre + (.031*scale)*inside + (.009*scale)*down
    axes = np.stack([along, inside, down])

    return grip, axes, fingers


def curl_hand(w, side, scale):
    from surfaces import unit

    hands = w.slots["hands"]
    grip, axes, fingers = grip_frame(w, side, scale)
    along, inside, down = axes

    for j,i in enumerate(fingers):
        digit = hands[i]
        if j == 4:
            path = grip + scale*np.array([[.026,.033,.006], [.056,.041,-.011],
                                    [.061,.022,-.034], [.035,-.017,-.063]]) @ axes
        else:
            offset = (.060-.040*j)*scale*along
            path = grip + offset + scale*np.array([[.034,.013], [-.002,.052],
                                             [-.031,-.010]]) @ axes[1:]
            if w.b.job == "quest-giver" and j == 3:
                # Keep the little finger seated while the fingertips turn.
                path[-1] = digit.xyz[-1,:-1].mean(0)
        tangent = unit(np.gradient(path,axis=0))
        rim = unit(np.cross(tangent, down if j==4 else along))
        normal = np.cross(rim,tangent)
        angles = np.linspace(-pi,pi,digit.xyz.shape[1])
        radii = scale*np.array([.015,.019,.021,.024] if j==4 else [.013,.018,.020])
        xyz = path[:,None] + radii[:,None,None]*(rim[:,None]*np.sin(angles)[:,None]
                                               +normal[:,None]*np.cos(angles)[:,None])
        hands[i] = replace(digit, xyz=xyz)

    return grip, axes


def hold_bolt(w):
    from surfaces import Patch

    # Roll the cloth beyond the thumb. Leave a narrow bare spindle
    # across the palm so that the sleeve clears the roll as she turns.
    grip, (along, inside, down) = curl_hand(w, 1, .65)
    angle = np.linspace(-pi, pi, 13)[:,None]
    rim = np.cos(angle)*inside + np.sin(angle)*down
    for name, start, end, radius in (("spindle", -.072, .094, .016),
                                      ("bolt", .079, .358, .058)):
        xyz = np.array([grip + x*along + radius*rim for x in (start, end)])
        w.slots["upper"].append(Patch(name, xyz, xyz, fixed(14), True,
                                      (True, True), 2, 3))


def hold_hammer(w):
    from surfaces import unit

    grip, axes = curl_hand(w, -1, 1.)
    along, inside, down = axes
    tools = w.slots["upper"]
    shaft, = [p for p in tools if p.material == "hammer-shaft"]
    # Swing the head and shaft together in the hand's bind frame.
    butt, centre, end = shaft.xyz[:,:-1].mean(axis=1)
    axis = unit(end-centre)
    side = unit(np.cross(axis,down))
    basis = np.stack([axis,side,np.cross(side,axis)])
    for i,p in enumerate(tools):
        if p.material == "hammer-head":
            tools[i] = replace(p, xyz=grip + (p.xyz-centre) @ basis.T @ axes)
        elif p.material == "hammer-shaft":
            angles = np.linspace(-pi,pi,p.xyz.shape[1])
            ring = np.cos(angles)[:,None]*inside - np.sin(angles)[:,None]*down
            lengths = [-np.linalg.norm(butt-centre), 0, np.linalg.norm(end-centre)]
            xyz = np.array([grip+x*along+r*ring for x,r in zip(lengths,(.025,.024,.026))])
            tools[i] = replace(p, xyz=xyz)


def shield_grip(w):
    # The folded leather sits in the fitted palm. Bury the two ends
    # inside the shield, clear of its painted front even at a distance.
    from surfaces import Patch
    palm, = (p for p in w.slots["hands"] if p.material == "palm" and p.xyz[0,0,0] > 0)
    centre = palm.xyz[:,:-1].mean(axis=(0,1))
    arc = np.linspace(-pi, pi, 13)
    rows = []
    for x, z, angle, radius in [(-.087,.147,-90,.029), (-.087,.049,-90,.023),
                                 (-.079,.024,-45,.022), (-.060,.016,0,.022),
                                 (.060,.016,0,.022), (.079,.024,45,.022),
                                 (.087,.049,90,.023), (.087,.147,90,.029)]:
        bend = np.radians(angle)
        rim = radius*np.cos(arc)
        rows.append(np.stack((x + rim*np.sin(bend), radius*np.sin(arc),
                              z - rim*np.cos(bend)), axis=-1))
    xyz = centre + rows
    w.slots["upper"].append(Patch("shield-grip", xyz, xyz, fixed(14), True,
                                  (False, False), 1, 3))


def dress(w,key):
    def tube(name,joint,rows,n=12,detail=2,limit=3):
        w.tube(rows,n,name,fixed(joint),detail,limit)
    def loft(name,joint,rows,n=16,detail=2,limit=3):
        w.loft(rows,n,name,fixed(joint),detail=detail,limit=limit)
    def ribbon(name,joint,spine,width,detail=3):
        rows=[]
        for i,(x,y,z) in enumerate(spine):
            before=spine[max(0,i-1)];after=spine[min(len(spine)-1,i+1)]
            dx,dy=after[0]-before[0],after[1]-before[1]
            norm=max(.001,np.hypot(dx,dy));width_x=width*dy/norm;width_y=-width*dx/norm
            rows.append([(x+u*width_x,y+u*width_y,z+.004*(1-u*u)) for u in (-1,0,1)])
        w.patch(np.asarray(rows),name,fixed(joint),closed=False,detail=detail)
    def apron(name,top,bottom,breadth):
        # A half-wrap apron is cut around the hips. At chest height the bib follows
        # the bodice and its side edges turn back, so there is no floating front plane.
        rows=[]
        for y,rx,rz,angle in [(bottom,breadth,.128,1.54),(.82,breadth*1.07,.161,1.56),
                               (.94,.182,.146,1.52),(1.045,.159,.109,1.28),
                               (1.16,.161,.126,.96),(1.265,.184,.151,.72),(top,.183,.133,.62)]:
            row=[]
            for u in np.linspace(-1,1,19):
                a=angle*u
                fold=.004*np.cos(u*3*pi)*(1-.5*abs(u))
                row.append(((rx+fold)*np.sin(a),y+.008*u*u,(rz+fold)*np.cos(a)+.003))
            rows.append(row)
        w.patch(np.asarray(rows),name,fixed(8),closed=False,detail=3.9)
        loft("waist-belt",1,[(.974,0,0,.170,.139),(.991,0,0,.170,.139),(1.013,0,0,.163,.127)],16,1.7)
    w.slot="upper"
    if key in {"guard","smith"}: w.slots["upper"][:]=[p for p in w.slots["upper"] if p.material not in {"mantle","sash","sashfall"}]
    if key=="merchant":
        apron("market-apron",1.30,.59,.185)
        for side in (-1,1):ribbon("leather",9,[(side*.10,1.28,.185),(side*.12,1.43,.082),(side*.12,1.44,-.055),(side*.14,1.16,-.14)],.014)
        loft("purse",1,[(.73,-.193,.080,.047,.045),(.78,-.215,.086,.092,.075),(.89,-.202,.083,.10,.079),(.95,-.188,.069,.055,.046)])
        loft("purse-flap",1,[(.86,-.213,.113,.099,.062),(.928,-.195,.098,.103,.074)],12)
        ribbon("leather",9,[(.16,1.43,.054),(.10,1.34,.129),(-.12,1.02,.106),(-.19,.91,.101)],.019)
    elif key=="guard":
        loft("collar-steel",9,[(1.34,0,-.004,.182,.132),(1.396,0,-.008,.150,.119),(1.48,0,-.014,.095,.087),(1.505,0,-.022,.098,.082)],20,3)
        loft("shield",14,[(.55,.385,.15,.016,.019),(.66,.39,.151,.132,.041),(.87,.39,.151,.218,.061),(1.23,.39,.15,.216,.058),(1.32,.39,.15,.155,.035)],20,4)
        loft("shield-boss",14,[(.89,.39,.209,.034,.024),(.98,.39,.225,.089,.054),(1.06,.39,.213,.040,.030)],12,2)
    elif key=="smith":
        apron("forge-apron",1.39,.52,.190)
        for i in (-1,1):ribbon("soot-leather",9,[(i*.094,1.35,.203),(i*.13,1.44,.086),(i*.14,1.44,-.07),(i*.16,1.11,-.161)],.018)
        tube("hammer-shaft",17,[(-.276,.796,-.046,.022,.023),(-.335,.854,.036,.025,.021),(-.520,1.092,.156,.024,.022)])
        tube("hammer-head",17,[(-.623,1.021,.149,.062,.060),(-.60,1.04,.15,.068,.063),(-.520,1.092,.156,.067,.060),(-.45,1.142,.164,.041,.041),(-.425,1.159,.170,.022,.016)],8,4)
        w.slot="hands"
        loft("gauntlet",14,[(.78,.333,.025,.049,.051),(.84,.335,.025,.068,.065),(.92,.33,.021,.066,.066),(1.01,.317,.014,.081,.077)],14,3)
        tube("gauntlet",14,[(.295,.90,.04,.026,.027),(.271,.84,.083,.026,.022)])
    elif key=="healer":
        ribbon("herb-strap",9,[(.16,1.42,.061),(.11,1.31,.172),(-.074,1.088,.175),(-.193,.91,.17)],.025)
        loft("herb-bag",1,[(.68,-.202,.065,.060,.06),(.74,-.219,.09,.104,.086),(.93,-.204,.096,.113,.084),(.97,-.202,.092,.101,.08)],14,3)
        for j in range(5):
            x=-.24+j*.021
            tube("herbs",1,[(x,.929,.13,.011,.014),(x+.015*(j-2),1.057+.014*(j%3),.122,.022,.015),(x+.028*(j-2),1.10+.015*(j%3),.114,.003,.004)],8,1.6,1)
        # Turn the cuff back under the wrist, then round the forearm.
        # The two shallow side notches leave the palm free when it bends.
        start = len(w.slots["upper"])
        for sleeve in [p for p in w.slots["upper"] if p.material == "sleeve"]:
            side = np.sign(sleeve.rest[0, 0, 0])
            def notch(a, v, pos):
                x, y, z = pos
                return x, y + .046 * np.sin(a)**6 * v**3, z
            w.loft([(.947,side*.330, .003,.032,.031),
                    (.928,side*.332, .003,.082,.079),
                    (.966,side*.328, .003,.089,.081),
                    (1.036,side*.314,.003,.073,.069),
                    (1.11,side*.295,-.004,.056,.058),
                    (1.155,side*.288,-.006,.037,.039)],
                   14,"split-sleeve",sleeve.skin,deform=notch,caps=(False,False),detail=4.1)
        fit_arm(w, start)
    elif key=="quest-giver":
        ribbon("map-strap",9,[(-.14,1.44,.062),(-.12,1.36,.162),(.03,1.12,.18),(.16,.938,.167)],.024)
        a=np.array([-.275,1.00,-.17]);b=np.array([.265,1.49,-.19])
        def roll(name,positions,radius):
            tube(name,9,[(*((1-t)*a+t*b),radius,radius) for t in positions],16,3)
        roll("chart",[0,.12,.88,1],.075)
        for t in (.14,.81):roll("map-tie",[t,t+.051],.082)
        tube("chart",14,[(.338,.90,.024,.038,.038),(.35,.91,.22,.039,.039)])
        # The scout and bell keeper use the same gloves. Set both
        # props on the same axis, with the roll in the curled fingers.
        chart = w.slots["upper"][-1]
        grip, (along, inside, down) = curl_hand(w, 1, SCOUT_GRIP)
        angle = np.linspace(-pi, pi, chart.xyz.shape[1])[:,None]
        rim = np.cos(angle)*inside + np.sin(angle)*down
        xyz = np.array([grip + x*along + .020*rim for x in (-.105, .134)])
        w.slots["upper"][-1] = replace(chart, xyz=xyz)
    else:
        apron("tabard",1.41,.34,.119)
        tube("chain",1,[(.084,.996,.057,.017,.016),(.145,.987,.142,.015,.015),(.222,.915,.196,.014,.014)])
        arc=np.linspace(0,2*pi,19)
        tube("brass",1,[(.222+.052*np.cos(a),.86+.060*np.sin(a),.196,.010,.009) for a in arc],8,3)
        for i in range(3):
            x=.186+.034*i;y=.817-.019*(i%2)
            tube("brass",1,[(x,y,.195,.010,.009),(x+.014*(i-1),y-.103,.199,.010,.009)])
            tube("brass",1,[(x+.014*(i-1),y-.096,.199,.012,.012),(x+.028+.014*(i-1),y-.096,.199,.013,.012)])
    w.slot="hair"
    if key=="merchant":
        # Clear the hair at the brow and crown. Tuck the tie under the back edge.
        loft("kerchief",11,[(1.726,0,-.014,.128,.139),(1.765,0,-.014,.134,.147),
                            (1.842,0,-.018,.097,.105)],18,1.76)
        tube("kerchief",11,[(.057,1.75,-.080,.035,.029),(.095,1.64,-.15,.052,.026),(.116,1.54,-.166,.016,.012)])
    elif key=="guard":
        loft("helmet",11,[(1.674,0,0,.131,.137),(1.718,0,0,.152,.155),(1.747,0,0,.125,.131),(1.817,0,-.018,.091,.081),(1.846,0,-.018,.02,.021)],20,3)
    elif key=="banker":
        loft("velvet",11,[(1.70,0,0,.110,.126),(1.74,.012,-.013,.142,.141),(1.79,.022,-.008,.143,.122),(1.82,.020,0,.081,.072)],18)

    # Keep the distance meshes within the size band. Buckles, fingers and
    # individual locks merge into the nearest larger surface at the far LOD.
    important={"market-apron","forge-apron","tabard","shield","chart","split-sleeve","gauntlet","purse","herb-bag","helmet","velvet","kerchief","hammer-head","hammer-shaft","collar-steel"}
    for patches in w.slots.values():
        main=max(patches,key=lambda p:p.width*p.height)
        for p in patches:
            if p is not main and p.material not in important and p.material not in {"sleeve","linen","denim","boot","shin","palm","face","horn","skirt","bodice"}:
                p.limit=min(2,p.limit)

    if key == "guard":
        shield_grip(w)
    elif key == "smith":
        hold_hammer(w)
    elif key == "merchant":
        hold_bolt(w)


def paint(person,body,p,s,t,rest,xyz,n):
    mat=p.material; x,y,z=np.moveaxis(rest,-1,0)
    if mat in {"face","ear","neck","nosepad","horn","finger","palm","plait","strand","fur","tie","toe","welt","boot","foot","shin","toehide","bootlip","anklet","strap"}:
        rgb=colour(body,p,s,t,rest,xyz,n)
        if mat=="face" and FITS[body.job][4]>=50:
            creases=np.exp(-((abs(x)-.051)/.030)**2)*np.maximum(0,z/.11)*(np.exp(-((y-1.635+.11*abs(x))/.0028)**2)+.63*np.exp(-((y-1.709+.09*abs(x))/.0023)**2))
            rgb=rgb*(1-.16*creases[...,None])
        return rgb
    def mix(a,b,k):return np.asarray(a)+(np.asarray(b)-np.asarray(a))*np.asarray(k)[...,None]
    shade=.87+.105*n[...,1]+.13*n[...,2]-.07*np.maximum(-n[...,1],0)
    hems=np.minimum(t,1-t);edge=np.minimum(s,1-s)
    if mat == "shield-grip":
        wrap = .5 + .5*np.cos(2*pi*(s+16*t))
        leather = mix((70,35,22), (138,72,36), .24 + .64*wrap)
        brass = mix((152,88,39), (255,201,102), .5+.45*n[...,1])
        return mix(leather, brass, (hems < .20) | (abs(hems-.33) < .025))*shade[...,None]
    metal=mat in {"brass","chain","collar-steel","helmet","hammer-head","shield-boss"}
    leather=mat in {"purse","purse-flap","herb-bag","leather","herb-strap","soot-leather","forge-apron","gauntlet","map-strap","waist-belt"}
    if metal:
        base=(188,140,62) if mat in {"brass","chain","shield-boss"} else (99,109,110)
        rgb=mix(base,(231,209,162),.55*np.exp(-((s-.32-.08*t)/.095)**2)+.32*(hems<.07))
        if mat == "helmet":
            # Leave a dark rolled lip below the brass band. Two ribs cross
            # on the crown so the red lacquer shows from the back as well.
            band = np.abs(y-1.712)
            rib = np.minimum(abs(x),abs(z+.01))
            red = mix((71,12,15),(196,45,32),.48+.32*n[...,1]+.19*np.cos(64*x))
            angle = np.arctan2(x,z+.01)
            relief = y-1.746-.021*np.abs(np.sin(2*angle))
            red = mix(red,(242,166,66),.8*np.exp(-(relief/.0035)**2))
            rgb = mix(rgb,red,np.clip((y-1.714)*130,0,1))
            inset = np.minimum(band-.018,np.maximum(rib-.018,1.709-y))
            rgb = mix(rgb,(69,36,25),np.clip((.005-inset)*240,0,1))
            gilt = mix((125,69,28),(255,209,113),.49+.47*np.cos(127*inset))
            rgb = mix(rgb,gilt,np.clip((-inset-.003)*240,0,1))
            rivet = np.cos(12*np.arctan2(x,z))
            stud = np.clip((rivet-.75)*6,0,1)*np.exp(-((y-1.713)/.009)**2)
            rgb = mix(rgb,(255,241,184),stud)
    elif mat=="shield":
        # Carry the red pennant's four-point star around Tavi's brass boss.
        # Lay it out in the shield plane so it reads on either side of the rim.
        u = np.abs(x-.39)
        v = (y-.98)/np.where(y>.98,.286,.345)
        wing = np.interp(np.abs(v), [0,.19,1], [.177,.086,0])
        field = mix((152,29,25),(213,62,37),.53+.19*np.cos(43*x)+.21*v)
        rgb = mix(field,(255,221,123),np.clip((wing-u)*130+.5,0,1)*(np.abs(v)<1))
        core = u/.055 + np.abs(v)/.61
        rgb = mix(rgb,(255,234,193),np.clip((1-core)*10,0,1))
        # Follow the tapered outline. Leave a dark pinstripe inside the gilt.
        width = np.interp(y,[.55,.66,.87,1.23,1.32],[.016,.132,.218,.216,.155])
        edge = np.minimum(width-u,1.32-y)
        rgb = mix(rgb,(71,28,21),np.clip((.032-edge)*140,0,1))
        rgb = mix(rgb,(248,192,94),np.clip((.022-edge)*160,0,1))
    elif mat=="chart":
        rgb=mix((220,196,135),(119,80,42),.24*(np.cos(54*s)> .85)+.20*(hems<.06))
    elif mat=="herbs":rgb=mix((38,76,52),(145,159,84),.7*t+.18*(edge<.12))
    elif mat in {"hammer-shaft","spindle"}:rgb=mix((89,61,43),(164,115,62),.42*s+.12*np.cos(27*s))
    else:
        base=person.cloth
        if mat in {"skirt","denim","linen","skirtside"}:base=np.asarray(person.cloth)*.64
        if mat in {"market-apron","split-sleeve","kerchief"}:base=(173,155,114) if mat!="kerchief" else (153,83,57)
        if mat=="tabard":base=(66,58,101)
        if mat in {"bolt","map-tie","sash","sashfall"}:base=person.trim
        if leather:base=(119,74,48) if mat!="herb-bag" else (126,87,44)
        # Folds fan from the tie or elbow. Taper each tuck into the surrounding fabric.
        fold=np.zeros_like(s)
        for a,end in ((.13,.31),(.31,.42),(.62,.54),(.84,.73)):
            centre=a+(end-a)*t+.026*np.sin(pi*t)
            width=.018+.028*(1-t)
            fold+=(-.22*np.exp(-((s-centre)/width)**2)+.12*np.exp(-((s-centre-width*1.4)/(width*1.5))**2))*(.35+.65*np.sin(pi*t))
        rib=(np.sin(431*s)*np.cos(317*t))*(.013 if leather else .019)
        hem=np.exp(-((hems-.056)/.017)**2)
        seam=np.exp(-((edge-.045)/.009)**2)
        wear=np.clip(.8-hems*6,0,1)*(.4+.32*np.cos(12*s)+.14*np.sin(27*s))
        rgb=mix(base,person.trim,.46*hem+.24*seam+.18*wear)
        rgb=mix(rgb,(205,181,136),.42*(seam+hem)*(np.sin(177*t+154*s)>.23))
        if mat=="forge-apron":shade-=.24*np.exp(-((x-.046)/.094)**2-((y-.83)/.18)**2)
        shade+=fold+rib
    return rgb*shade[...,None]

if __name__=="__main__":
    residents.build(sys.argv[1],sys.modules[__name__])
