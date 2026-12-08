"""Anatomical section planes, hair locks, tailoring patterns and footwear lasts."""
from math import cos, pi, sin
import numpy as np
from sculpt import at, boots, fixed, hands, hinge, torso
from surfaces import Patch, unit


def bell(x,centre,radius):
    return np.exp(-((x-centre)/radius)**2)


class Workshop:
    def __init__(self,body):
        self.b=body
        self.slots={k:[] for k in ("upper","lower","head","hair","hands","feet")}
        for self.slot,build in (("head",head),("hair",hair),("upper",upper),("lower",lower),
                                ("hands",lambda w: hands(w,"base")),("feet",footwear)):
            build(self)

    def patch(self,rest,name,skin,closed=True,ends=(False,False),detail=1,limit=3):
        b=self.b
        a=rest.copy()
        x,y,z=np.moveaxis(rest,-1,0)
        arm=name in {"sleeve","palm","finger","wrist"}
        if self.slot=="upper" and not arm:
            chest=bell(y,1.32,.17)
            a[...,0]*=1+(.27 if b.male else 0)*chest+(.18 if b.beast else 0)*chest
            a[...,2]*=1+(.33 if b.male else 0)*chest+(.30 if b.beast else 0)*chest
            if b.male:
                a[...,2]-=.036*bell(abs(x),.076,.049)*bell(y,1.283,.055)*np.clip(z/.08,0,1)
            a[...,0]*=1+(.14 if b.male else 0)*bell(y,1.075,.14)-(.25 if b.elf else 0)*bell(y,1.07,.16)
            if b.beast:
                front=np.clip(z/.065,0,1)
                # Two broad muscle planes end at a shallow sternum and a high axilla.
                pec=bell(abs(x),.109,.073)*bell(y,1.317,.053)
                sternum=bell(x,0,.034)*bell(y,1.323,.083)
                under=bell(y,1.263+.070*abs(x),.019)
                a[...,2]+=front*(.054*pec-.037*sternum-.023*under)
                a[...,2]+=.030*bell(y,1.38,.11)*np.clip(-z/.06,0,1)
                a[...,1]+=.020*bell(abs(x),.200,.065)*bell(y,1.39,.085)
        if name=="sleeve":
            centre=np.interp(y,[.912,1.03,1.155,1.30,1.36,1.417],[.334,.314,.288,.247,.212,.154])
            bulk=(.30 if b.male else 0)+(.39 if b.beast else 0)
            a[...,0]+=(x-np.sign(x)*centre)*bulk
            a[...,2]+=z*bulk
            if b.beast:
                cap=bell(y,1.345,.066)
                a[...,0]+=np.sign(x)*.031*cap
                a[...,1]+=.025*cap
        if self.slot=="hands":
            scale=1+(.32 if b.male else 0)+(.43 if b.beast else 0)
            a[...,0]=np.sign(x)*.334+(x-np.sign(x)*.334)*scale
            a[...,1]=.92+(y-.92)*scale
            a[...,2]*=scale
        if self.slot=="lower" and b.male:
            a[...,0]*=1-.16*bell(y,.855,.16)
        if self.slot=="lower" and b.beast:
            # Keep the shin and knee landmarks. Remove ease at the seat and
            # taper into the substantial upper leg before the waist seam.
            seat=bell(y,.855,.126)
            a[...,0]*=1-.16*seat
            a[...,2]*=1-.13*seat
        if self.slot in {"head","hair"}:
            # Seat the mandible close to the clavicle. Elves have a smaller cranium.
            if name!="neck":
                factor=.84 if b.elf else 1
                a[...,0]*=factor
                a[...,2]*=factor
                a[...,1]=1.493+(y-1.528)*factor-(.023 if b.elf else 0)
                if b.beast:
                    a[...,1]-=.023
                    a[...,2]+=.066
            if name=="neck":
                # The throat ends underneath the chin. The nape continues
                # behind the jaw to meet the occiput, including on the small elf skull.
                high=np.clip((y-1.44)/.084,0,1)
                front=np.clip((z+.029)/.105,0,1)
                a[...,1]-=(.043 if b.elf else .026)*front*high
                a[...,2]-=(.031 if b.elf else .021)*high
                if b.beast:
                    a[...,2]+=.066*np.clip((y-1.40)/.12,0,1)
        if name=="finger":
            digit=sum(p.material=="finger" for p in self.slots[self.slot])%5
            if digit in (2,3): limit=2
        if name in {"strap","accent"}: limit=2
        xyz=b.bind(a,arm)
        self.slots[self.slot].append(Patch(name,xyz,rest,skin,closed,ends,detail,limit))

    def loft(self,rows,sides,island,skin,deform=None,caps=(True,True),detail=1,limit=3):
        rings=[]
        for y,cx,cz,rx,rz in rows:
            v=(rows[-1][0]-y)/max(.00001,rows[-1][0]-rows[0][0])
            ring=[]
            # Keep a meridian on the nose, chin and breastbone.
            for a in np.linspace(-pi,pi,2*((sides+1)//2)+1):
                pt=(cx+rx*sin(a),y,cz+rz*cos(a))
                ring.append(deform(a,v,pt) if deform else pt)
            rings.append(ring)
        self.patch(np.array(rings),island,skin,ends=caps,detail=detail,limit=limit)

    def tube(self,rows,sides,name,skin,detail=1,limit=3,flute=0):
        # Cross sections follow the axis through bends in horns, plaits and toes.
        rows=np.asarray(rows)
        tangent=unit(np.gradient(rows[:,:3],axis=0))
        along=np.broadcast_to((1.,0.,0.),tangent.shape)
        if abs(tangent@along[0]).max()>.94:
            along=np.broadcast_to((0.,0.,1.),tangent.shape)
        right=unit(along-tangent*(along*tangent).sum(1)[:,None])
        forward=np.cross(right,tangent)
        angles=np.linspace(-pi,pi,sides+1)[None,:]
        ridges=1+flute*np.cos(3*angles+np.arange(len(rows))[:,None]*1.54)
        rings=rows[:,None,:3]+ridges[:,:,None]*(
            right[:,None,:]*rows[:,None,3:4]*np.sin(angles)[:,:,None]+
            forward[:,None,:]*rows[:,None,4:5]*np.cos(angles)[:,:,None])
        self.patch(rings,name,skin,ends=(True,True),detail=detail,limit=limit)


def head(w):
    b=w.b
    neck=(1.40 if b.beast else 1.22 if b.male else 1.05)
    w.loft([(1.398,0,-.014,.085*neck,.068*neck),(1.449,0,-.006,.063*neck,.062*neck),
            (1.48,0,.004,.053*neck,.057*neck),(1.524,0,.012,.054*neck,.060*neck),
            (1.550,0,.005,.046*neck,.045*neck),(1.575,0,.003,.033*neck,.029*neck)],
           14,"neck",hinge(10,11,1.48,.041),caps=(False,False))
    # Height, width, front plane and occipital plane. The muzzle has an upper
    # bridge, a projecting nose pad, a mouth break and a separate lower jaw plane.
    levels=[
        (1.528,.033,.079,-.012,.122), (1.548,.061,.092,-.052,.166),
        (1.573,.079,.090,-.069,.209), (1.582,.081,.095,-.076,.217),
        (1.591,.082,.089,-.080,.223), (1.606,.085,.091,-.087,.232),
        (1.621,.087,.091,-.094,.236), (1.635,.092,.089,-.099,.222),
        (1.650,.095,.088,-.104,.190), (1.664,.092,.091,-.109,.160),
        (1.679,.094,.099,-.111,.138), (1.709,.097,.098,-.115,.117),
        (1.745,.094,.091,-.110,.101), (1.774,.079,.079,-.096,.079),
        (1.793,.051,.053,-.065,.052), (1.810,.012,.019,-.026,.023)]
    rows=[]
    for y,width,front,back,snout in levels:
        if b.beast:
            front=snout
            width*=1.13
            back-=.022
        else:
            # The lips and chin are one continuous convex section.
            if 1.548<=y<=1.606:
                front=np.interp(y,[1.548,1.573,1.582,1.591,1.606],[.095,.100,.101,.101,.096])
            if b.male:
                width*=1+.17*bell(y,1.565,.05)
        rows.append((y,0,(front+back)/2,width,(front-back)/2))
    def planes(a,v,pt):
        x,y,z=pt
        f=max(0,cos(a))
        cheek=bell(abs(x),.060,.024)*bell(y,1.640,.024)
        brow=bell(abs(x),.040,.030)*bell(y,1.678-.006*abs(x)/.07,.009)
        eye=bell(abs(x),.038,.023)*bell(y,1.662,.012)
        if b.beast:
            # Pull the sides of the muzzle back under the zygomatic arch.
            z-=.115*bell(y,1.616,.059)*(1-bell(x,0,.042))*f
            z+=.024*bell(x,0,.023)*bell(y,1.657,.031)*f
            z+=f*(.029*cheek+.026*brow-.018*eye)
        else:
            nose=.026*bell(x,0,.020)*bell(y,1.623,.015)+.023*bell(x,0,.017)*bell(y,1.645,.034)
            nose+=.013*bell(abs(x),.018,.010)*bell(y,1.620,.010)
            z+=f*(nose+.021*cheek+.022*brow-.014*eye)
        y+=.020*(1-f)*bell(y,1.55,.030)
        return x,y,z
    w.loft(rows,36,"face",fixed(11),planes,detail=2.7)
    if b.beast:
        w.loft([(1.610,0,.227,.019,.012),(1.617,0,.235,.032,.016),
                (1.625,0,.234,.036,.018),(1.632,0,.227,.032,.017),
                (1.636,0,.215,.024,.014)],16,"nosepad",fixed(11),detail=1.65)
    for s in (-1,1):
        # Folded pinna with a buried attachment, raised helix and recessed bowl.
        if b.elf or b.beast:
            outline=[(.079,1.612,.003),(.091,1.620,.010),(.110,1.643,.002),
                     (.144,1.682,-.040),(.174,1.714,-.073),(.145,1.657,-.054),
                     (.112,1.632,-.037),(.096,1.612,-.026)]
        else:
            outline=[(.079,1.608,.002),(.086,1.616,.010),(.092,1.638,.013),
                     (.096,1.652,.006),(.103,1.662,-.010),(.103,1.654,-.027),
                     (.102,1.635,-.032),(.095,1.614,-.024),(.085,1.605,-.012)]
        center=np.array((.087,1.635,-.012))
        shell=[]
        for radius,lift in ((.82,-.021),(1,0),(.84,.004),(.48,-.006),(.09,-.008)):
            ring=center+radius*(np.array(outline+[outline[0]])-center)
            ring[:,0]=(ring[:,0]+lift)*s
            shell.append(ring)
        shell=np.array(shell)
        normal=np.cross(shell[2,2]-shell[2,1],shell[3,1]-shell[1,1])
        if normal[0]*s<0: shell=shell[:,::-1]
        w.patch(shell,"ear",fixed(11),ends=(False,True),detail=1.4)
        if b.beast:
            spread=1 if b.male else .79
            w.tube([(s*.068,1.701,-.034,.046,.052),(s*.089,1.731,-.038,.057,.054),
                    (s*.131*spread,1.759,-.046,.048,.046),(s*.175*spread,1.775,-.061,.040,.036),
                    (s*.205*spread,1.807,-.088,.031,.028),(s*.219*spread,1.852,-.117,.021,.020),
                    (s*.213*spread,1.879,-.147,.014,.012),(s*.186*spread,1.904,-.168,.003,.003)],
                   14,"horn",fixed(11),1.45,flute=.05)


def hair(w):
    b=w.b
    cut=b.hair_cut
    # Carved, overlapping panels part at the crown and taper independently at
    # the hairline. Each lock has a convex ridge and an irregular free end.
    if b.beast:
        # A sagittal fur crest leaves both horn bases and the frontal bone bare.
        for i in range(7):
            t=i/6
            z=.073-.214*t
            height=1.726+.065*sin(pi*t)
            w.tube([(.002*sin(i),height-.016,z,.039,.042),
                    (.006*cos(i),height+.022,z-.007,.039,.032),
                    (.010*sin(i),height+.058,z-.030,.025,.023),
                    (.010*sin(i),height+.079-.018*t,z-.058,.003,.004)],
                   8,"fur",fixed(11),1.15,limit=2 if i%2 else 3)
    else:
        locks=12 if cut in {"crop","brush"} else 10
        for i in range(locks):
            origin=2*pi*i/locks
            front,side=cos(origin),sin(origin)
            # The part, recession at the temples and nape length are individual
            # to each cut. Long cuts sweep away from the eyes and fall behind the ear.
            if cut in {"braid","knot"}:
                end=1.17+.86*(1-front)/2+.14*abs(side)
                curl,part=(.53 if cut=="braid" else -.64),.26
            elif cut in {"cascade","queue"}:
                end=1.19+1.00*(1-front)/2+.32*abs(side)
                curl,part=.62,(.45 if cut=="cascade" else -.38)
            else:
                end=1.14+.53*(1-front)/2-.10*abs(side)
                curl,part=0,(-.52 if cut=="brush" else .33)
            end+=.065*sin(i*2.6)
            rings=[]
            for t in np.linspace(1,0,10):
                row=[]
                for u in np.linspace(-1,1,7):
                    azimuth=origin+u*(pi/locks)*(1.59-.38*t**4)
                    a=azimuth+(curl*sin(azimuth)+part)*sin((1-t)*pi*.76)
                    polar=.007+t*(end-.14*u*u*t**3+.070*u*t)
                    ridge=(1-u*u)*(.008 if cut in {"crop","brush"} else .016)*sin(pi*t*.91)
                    rad=sin(polar)
                    row.append(((.108+ridge)*rad*sin(a)+.014*(1-t)**2,
                                1.666+(.152+ridge)*cos(polar),-.012+(.131+ridge)*rad*cos(a)))
                rings.append(row)
            w.patch(np.array(rings),"strand",fixed(11),False,detail=1.15)
        if cut in {"braid","knot","cascade","queue"}:
            for side in (-1,1):
                length=.26 if cut=="cascade" else .21 if cut=="queue" else .15 if cut=="braid" else .105
                w.tube([(side*.093,1.67-length,-.010,.003,.004),
                        (side*.103,1.70-length,.021,.015,.014),
                        (side*.097,1.654,.036,.021,.020),
                        (side*.084,1.700,.063,.026,.020),
                        (side*.053,1.747,.068,.025,.019),
                        (side*.025,1.778,.045,.013,.015)],9,"strand",fixed(11),1.03)
    if cut in {"braid","queue","cascade","knot","mane","crest"}:
        if cut in {"braid","queue"}:
            length=.42 if cut=="queue" else .33
            rows=[]
            for i,t in enumerate(np.linspace(0,1,12)):
                radius=.010+.034*sin(pi*t*.86)
                rows.append((.057*(1-t)**1.4+.009*sin(i*1.7),1.68-length*(1-t),
                             -.117-.052*sin(pi*t),radius,radius*.87))
            if cut=="braid":
                for strand in range(3):
                    plait=[]
                    for j,(x,y,z,r,depth) in enumerate(rows):
                        twist=2*pi*(strand/3+2.15*j/(len(rows)-1))
                        plait.append((x+.60*r*cos(twist),y,z+.60*depth*sin(twist),.71*r,.71*depth))
                    w.tube(plait,8,"plait",fixed(11),1.38,flute=.065)
            else:
                w.tube(rows,11,"plait",fixed(11),1.15,flute=.09)
            x,y,z,r,d=rows[1]
            w.loft([(y-.006,x,z,r*1.28,d*1.28),(y+.008,x,z,r*1.30,d*1.30)],
                   10,"tie",fixed(11),caps=(False,False),limit=2)
        elif cut=="knot":
            for i in range(3):
                a=i*2*pi/3
                w.tube([(.018*sin(a),1.683,-.105,.024,.020),(.040*sin(a),1.709,-.147,.037,.035),
                        (.042*cos(a),1.750,-.155,.041,.042),(.022*cos(a),1.779,-.123,.022,.020)],
                       8,"plait",fixed(11),.9)
        else:
            count=5 if cut=="cascade" else 3
            for i in range(count):
                s=2*i/(count-1)-1
                tip=(1.23 if cut=="cascade" else 1.34 if cut=="mane" else 1.51)+.062*abs(s)
                w.tube([(s*.120,tip,-.123+.081*s*s,.005,.006),
                        (s*.115,tip+.062,-.143+.075*s*s,.032,.023),
                        (s*.089,1.53,-.131+.074*s*s,.046,.028),
                        (s*.085,1.636,-.106+.044*s*s,.044,.030),
                        (s*.075,1.71,-.069,.026,.025)],9,"strand",fixed(11),.96)
    if cut=="brush":
        for i in range(5):
            x=(i-2)*.028
            w.tube([(x,1.742,.043,.020,.022),(x+.011,1.775,.026,.026,.026),
                    (x+.020,1.809-.009*abs(i-2),-.008,.009,.009)],7,"strand",fixed(11),.8)


def upper(w):
    b=w.b
    torso(w,"base")
    if b.cloth<2: return
    # A single draped shell crosses the sternum diagonally and hangs lower
    # down the left arm. The hem rolls under and the upper edge hugs the neck.
    rows=[]
    for t in (0,.045,.12,.29,.48,.69,.87,1):
        ring=[]
        for a in np.linspace(-pi,pi,29):
            low=1.288-.115*sin(a)-.042*cos(a)
            y=low*(1-t)+1.462*t
            radius=np.interp(y,[1.08,1.23,1.34,1.38,1.42,1.462],[.17,.205,.235,.245,.174,.078])
            radius+=.088*max(sin(a),0)**2*(1-t)
            depth=np.interp(y,[1.08,1.22,1.28,1.34,1.38,1.42,1.462],[.111,.141,.161,.153,.132,.110,.074])
            pleat=.009*sin(6*a+1.1*t)*(1-t)+.006*bell(t,.055,.043)
            ring.append(((radius+pleat)*sin(a),y,(depth+pleat)*cos(a)))
        rows.append(ring)
    w.patch(np.array(rows),"mantle",hinge(8,9,1.19,.13),detail=1.6)
    # Turn the collar in to the actual neck. The beastfolk upper back rises
    # behind its forward head, so the inner edge must follow the skin itself.
    mantle=w.slots["upper"][-1]
    neck=w.slots["head"][0]
    def join(rim,throat):
        count=len(rim)
        angles=np.linspace(0,1,count)
        neck_ring=np.stack([np.interp(angles,np.linspace(0,1,len(throat)),axis) for axis in throat.T],axis=1)
        center=neck_ring[:-1].mean(0)
        inside=center+.83*(neck_ring-center)
        outside=rim.copy()
        outside[:,1]-=.003
        middle=.54*outside+.46*inside
        middle[:,1]+=.009
        return np.stack((outside,middle,inside))
    collar=Patch("collar",join(mantle.xyz[-1],neck.xyz[1]),join(mantle.rest[-1],neck.rest[1]),
                 fixed(9),True,(False,False),1.15,3)
    w.slots["upper"].append(collar)
    # A thick folded sash follows the iliac crest down one hip.
    def sash(a,v,pt):
        x,y,z=pt
        return x,y-.049*sin(a)+.005*sin(3*a),z
    w.loft(at([(.932,.183,.123),(.945,.186,.125),(.964,.183,.124),
               (.980,.176,.121),(1.009,.166,.114)]),20,"sash",fixed(1),sash,caps=(False,False))


def lower(w):
    b=w.b
    solar=b.cloth>=2
    for side,thigh,knee,ankle in ((1,2,3,4),(-1,5,6,7)):
        def skin(y, ankle=ankle, knee=knee, thigh=thigh):
            return hinge(ankle,knee,.255,.07)(y) if y<.4 else hinge(knee,thigh,.54,.085)(y)
        bulk=1.54 if b.beast else .83 if b.elf else 1.03
        rows=[(.219,.109,-.017,.047,.055),(.298,.113,-.027,.055,.066),(.365,.113,-.034,.065,.080),
              (.464,.108,-.005,.056,.061),(.505,.106,.014,.057,.062),(.554,.105,.015,.059,.069),
              (.607,.104,0,.073,.081),(.685,.100,-.004,.089,.102),(.762,.097,-.006,.097,.116),
              (.862,.089,-.013,.100,.121),(.943,.084,-.012,.090,.108)]
        if solar:
            # Gather the trousers inside the top binding. The shin wraps have
            # their own uninterrupted silhouette down to the ankle straps.
            rows=[(.365,.113,-.030,.051,.061),(.391,.112,-.028,.056,.066),
                  (.424,.110,-.014,.061,.070),*rows[3:]]
        profile=[]
        for y,cx,cz,rx,rz in rows:
            width=1+(bulk-1)*bell(y,.36,.17)+(.22 if solar else 0)*bell(y,.68,.135)
            if b.beast:
                width-=.14*bell(y,.714,.117)
            profile.append((y,side*cx,cz,rx*width,rz*width))
        def gather(a,v,pt):
            x,y,z=pt
            fold=.0065*sin(5*a+v*7)*bell(y,.61,.14) if solar else 0
            return x+fold*sin(a),y,z+fold*cos(a)
        w.loft(profile,18,"linen" if solar else "denim",skin,gather,caps=(False,False))
    def hem(a,v,pt):
        x,y,z=pt
        return x,y+v*(.014*cos(4*a)-(.042*sin(a) if solar else 0)),z
    bottom=.822 if b.male else .79
    if b.beast: bottom=.858
    w.loft(at([(bottom,.203,.144),(bottom+.025,.205,.151),(.915,.183,.138),
               (.963,.163,.116),(.995,.149,.104)]),18,"skirt",fixed(1),hem,caps=(False,False))
    if b.elf or solar:
        for side in (-1,1):
            grid=[]
            for v in np.linspace(1,0,7):
                row=[]
                for u in np.linspace(0,1,6):
                    if b.elf:
                        x=side*(.020+.158*u+.030*v)
                        y=.934-v*(.29+.12*(1-u))
                        z=-.143+.067*u*u-.053*v+.013*sin(pi*u*3)*v
                    else:
                        x=side*(.013+.125*u)+.026*v
                        y=.969-v*(.266+.066*(side>0)-.064*u)
                        z=.145-.039*u*u+.012*v+.009*sin(pi*u*3)*v
                    row.append((x,y,z))
                if (side>0)==b.elf: row.reverse()
                grid.append(row)
            w.patch(np.array(grid),"sashfall" if solar and side==1 else "skirtside",fixed(1),False,detail=.9)


def footwear(w):
    b=w.b
    if b.cloth<2:
        boots(w,"base")
        for s,j in ((1,4),(-1,7)):
            height=.423 if b.elf else .363
            rows=[(.300,s*.114,-.019,.065,.072),(height-.029,s*.114,-.021,.073,.078),
                  (height-.012,s*.114,-.020,.076,.081),(height,s*.114,-.020,.071,.078)]
            w.loft(rows,12,"bootlip",hinge(j,j-1,.245,.09),caps=(False,False))
        return
    for s,j in ((1,4),(-1,7)):
        width=1.34 if b.beast else 1
        def fan(a,v,pt):
            x,y,z=pt
            return x+s*.106*max(z,0),y,z
        shin=[(.081,.107,-.006,.044,.062),(.138,.109,-.013,.044,.057),
              (.210,.111,-.023,.051,.065),(.291,.113,-.029,.060,.076),(.356,.113,-.034,.071,.085),
              (.401,.111,-.024,.066,.078)]
        w.loft([(y,s*x,z,rx*width,rz*(1.20 if b.beast else 1)) for y,x,z,rx,rz in shin],
               14,"shin",hinge(j,j-1,.24,.10),caps=(False,False))
        def sole(a,v,pt):
            x,y,z=fan(a,v,pt)
            # Broad, lightly squared footbed supports the outer toes.
            x=s*.109+(x-s*.109)*(abs(sin(a))+.04)**(-.25)*(1+.29*max(0,cos(a)))
            z=.076+reach+(z-.076-reach)*(abs(cos(a))+.04)**(-.22)
            return x,y,z
        reach=.032 if b.beast else 0
        w.loft([(.012,s*.109,.066+reach,.058*width,.129+reach),(.022,s*.109,.067+reach,.064*width,.136+reach),
                (.037,s*.109,.067+reach,.064*width,.135+reach)],
               16,"welt",fixed(j),sole)
        w.loft([(.036,s*.109,.055,.060*width,.126),(.064,s*.109,.057,.064*width,.131),
                (.094,s*.109,.025,.052*width,.093),(.135,s*.107,-.005,.041*width,.054)],
               14,"foot",fixed(j),fan,caps=(False,False))
        # Toes project beyond the vamp and leave daylight between their ends.
        count=3 if b.beast else 5
        for k,t in enumerate(np.linspace(-1,1,count)):
            length=(.226 if b.beast else .199)-.015*abs(t)-.008*t
            cx=s*(.119+.039*width*t)
            r=.025 if b.beast else .012
            w.tube([(cx,.061,.116,r*.81,.018),(cx+s*t*.008,.064,.156,r,.024),
                    (cx+s*t*.020,.059,length-.012,r*.83,.017),
                    (cx+s*t*.023,.053,length,r*.44,.009)],8,"toehide",fixed(j),.85,limit=3 if b.beast and k!=1 else 2)
        w.loft([(.126,s*.109,-.010,.049*width,.063),(.148,s*.109,-.010,.048*width,.061),
                (.161,s*.109,-.010,.048*width,.060)],14,"anklet",fixed(j),caps=(False,False))
        for z in (.061,.140):
            grid=[]
            for t in np.linspace(-1,1,4):
                row=[]
                for a in np.linspace(-pi/2,pi/2,13):
                    rise=.090 if z<.1 else .069
                    row.append((s*.112+.067*width*sin(a)+s*z*.09,.038+rise*max(0,cos(a))**.78,
                                z+.012*t+.018*sin(a)*(1 if z<.1 else -1)))
                grid.append(row[::-1])
            w.patch(np.array(grid),"strap",fixed(j),False,detail=.85)
