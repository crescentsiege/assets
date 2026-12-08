"""Sculpt and paint the hand plugs of one starter kit."""
from pathlib import Path
from math import cos,sin,pi
import sys
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from assetlib import Mesh,Glb,material,PACKAGE
from arsenal import SETS,folder

LEATHER=(.01,.24)
BRASS=(.26,.49)
STEEL=(.51,.74)
ENAMEL=(.76,.99)

def paint(path,solar,form):
    src=Image.open(Path(__file__).resolve().parents[1]/"melee/study.png").convert("RGB")
    w,h=src.size
    img=np.zeros((256,256,3),np.uint8)
    y,x=np.mgrid[:256,:64]
    u=x/63
    v=y/255
    for i,tint in enumerate(((82,46,36) if solar else (54,58,80),
                             (168,108,55) if solar else (141,158,165),
                             (180,138,82) if solar else (145,171,185),
                             (151,48,30) if solar else (36,94,103))):
        c=i%2*w//2;r=i//2*h//2
        tile=src.crop((c+6,r+6,c+w//2-6,r+h//2-6)).resize((64,256),Image.Resampling.LANCZOS)
        light=np.array(tile).mean(axis=2)/160
        value=.67+.41*light
        if i==0:
            seam=(v*14+u*.63)%1
            value+=.10*np.exp(-((seam-.22)/.07)**2)-.25*np.exp(-((seam-.07)/.06)**2)
        if i==2:
            value+=.26*np.cos(4*pi*u)+.28*np.exp(-((u-.52)/.05)**2)
        if i==3:
            if form in {"reed","willow","reedstaff"}:
                value+=.15*np.cos(29*u+.60*np.sin(12*v))-.11*np.cos(45*u)
            else:
                value+=.13*np.cos(6*pi*u+3*np.sin(v*7))
        img[:,64*i:64*(i+1)]=np.clip(np.array(tint)*value[...,None],0,255)
    Image.fromarray(img).save(path)

def shaft(m,lo,hi,r,band=LEATHER):
    m.rings([(lo,0,0,r*.84,r*.84),(lo+.020,0,0,r,r),
             (hi-.024,0,0,r*.92,r*.92),(hi,0,0,r*1.12,r*1.12)],8,band)

def blade(m,form):
    profiles={
        "sabre":[(.07,0,.046),(.21,-.007,.036),(.50,.012,.040),(.75,.070,.054),(.89,.127,.029),(.99,.164,.002)],
        "ridge":[(.11,0,.050),(.23,0,.067),(.30,0,.043),(.71,0,.048),(1.08,0,.038),(1.31,0,.002)],
        "cleaver":[(.09,0,.036),(.23,0,.043),(.42,.015,.068),(.61,.039,.101),(.74,.082,.077),(.84,.143,.006)],
        "falchion":[(.12,0,.039),(.37,-.011,.046),(.72,.018,.058),(1.00,.059,.084),(1.12,.103,.057),(1.25,.166,.003)],
        "thorn":[(.06,0,.041),(.12,-.007,.047),(.20,-.012,.026),(.33,.009,.030),(.46,.044,.002)],
        "hook":[(.06,0,.036),(.19,0,.032),(.29,.018,.035),(.39,.059,.045),(.42,.108,.036),(.38,.149,.003)]}
    profile=profiles[form]
    big=form in {"ridge","falchion"}
    shaft(m,-.28 if big else -.105,.085,.024 if big else .021)
    m.rings([(-.32 if big else -.15,0,0,.012,.013),(-.28 if big else -.12,0,0,.038,.033),
             (-.25 if big else -.094,0,0,.025,.024)],8,BRASS)
    span=.155 if big else .070 if form in {"thorn","hook"} else .115
    for side in (-1,1):
        m.rings([(.045,side*.028,0,.036,.024),(.074,side*.57*span,0,.052,.023),
                 (.099,side*.90*span,0,.028,.014),(.128,side*span,0,.010,.007)],6,BRASS)
    m.rings([(y,x,0,width,max(.002,.017*(1-y/(profile[-1][0]+.12)))) for y,x,width in profile],6,STEEL)
    return (.10,profile[-1][0])

def bow(m,form):
    length=.80 if form=="willow" else .64
    for sign in (-1,1):
        points=[(0,0,.025,.028),(.20,.005,.040,.026),(.53,.068,.042,.022),
                (.80,.152,.030,.017),(.92,.188,.023,.013),(1,.162,.011,.009)]
        if form=="horn":points=[(y,x*1.24+( .035 if y==.53 else 0),w*1.17,z) for y,x,w,z in points]
        rows=[(sign*y*length,x,0,w,z) for y,x,w,z in points]
        m.rings(sorted(rows),7,ENAMEL if form=="willow" else BRASS)
    end=.162 if form=="willow" else .162*1.24
    m.rings([(-length,end,0,.0035,.0035),(length,end,0,.0035,.0035)],4,LEATHER)
    shaft(m,-.105,.105,.033)
    return None

def shield(m,form):
    shape={"reed":(.265,.40,12),"disc":(.33,.33,20),"votive":(.245,.32,12),"ward":(.28,.31,8)}
    width,height,sides=shape[form]
    # Concentric sections build a crowned face, an outer rolled rim and a recessed back.
    sections=[(.07,-.035),(.95,-.027),(1,0),(.985,.026),(.90,.025),(.86,.018),(.30,.077),(.23,.098),(.08,.118)]
    starts=[]
    for i,(rad,depth) in enumerate(sections):
        start=len(m.positions);starts.append(start)
        band=BRASS if i in (2,3,4,7,8) else ENAMEL
        for j in range(sides+1):
            a=j*2*pi/sides
            taper=1-.60*max(0,-cos(a)) if form in {"reed","votive"} else 1
            x=sin(a)*rad*width*taper;y=cos(a)*rad*height
            m.vertex((x,y,depth),np.array((sin(a)*.19,cos(a)*.19,1 if i>1 else -1))/np.sqrt(1+.19**2),
                     (band[0]+(band[1]-band[0])*(.5+.49*x/width),.5-.49*y/height))
        if i:
            for j in range(sides):
                a=starts[-2]+j;b=start+j
                m.indices.extend((a,b,b+1,a,b+1,a+1))
    for i in (0,-1):
        center=m.vertex((0,0,sections[i][1]),(0,0,-1 if i==0 else 1),(.38,.51))
        for j in range(sides):
            a=starts[i]+j
            m.indices.extend((center,a,a+1) if i==0 else (center,a+1,a))
    return None

def focus(m,form):
    staff=form in {"reedstaff","kiln"}
    low=-.69 if staff else -.13
    high=.69 if staff else .38
    shaft(m,low,high,.031 if staff else .026,ENAMEL if staff else LEATHER)
    shaft(m,-.09,.095,.034)
    m.rings([(high-.025,0,0,.032,.034),(high+.030,0,0,.065,.063),
             (high+.055,0,0,.038,.036)],8,BRASS)
    if form=="reedstaff":
        for sign in (-1,1):
            m.rings([(high+.03,0,0,.03,.024),(high+.13,sign*.075,0,.034,.026),
                     (high+.25,sign*.10,0,.031,.022),(high+.36,sign*.057,0,.010,.012)],6,BRASS)
    else:
        n={"kiln":4,"bell":4,"flute":4}[form]
        for i in range(n):
            a=2*pi*i/n
            points=[(.036,.030,.022),(.082,.078,.031),(.188,.116,.026),(.238,.072,.018),(.274,.022,.014)]
            if form=="bell":points=[(.030,.090,.023),(.065,.122,.026),(.105,.095,.025),(.205,.051,.015)]
            m.rings([(high+y,r*cos(a),r*sin(a),w,w) for y,r,w in points],4,BRASS if form!="flute" else STEEL)
    tip=high+(.31 if staff else .23)
    m.rings([(high+.046,0,0,.026,.026),(high+.11,0,0,.067,.066),
             (tip-.055,0,0,.052,.049),(tip,0,0,.008,.008)],6,ENAMEL)
    return (high,tip)

def build(key):
    body,arms=SETS[key]
    solar=body.startswith("solar")
    for arm in arms:
        base=folder(key,arm)
        output=PACKAGE/base
        output.mkdir(parents=True,exist_ok=True)
        mesh=Mesh()
        sculpt={"bow":bow,"shield":shield,"staff":focus,"mace":focus}.get(arm.stance,blade)
        trail=sculpt(mesh,arm.form)
        glb=Glb()
        texture=f"{base}/{arm.name}.ktx2"
        material(glb,texture)
        glb.doc.update(nodes=[{"mesh":0}],scenes=[{"nodes":[0]}],scene=0,meshes=[{"primitives":[mesh.primitive(glb)]}])
        glb.write(output/(arm.name+".glb"))
        paint(output/(arm.name+".png"),solar,arm.form)
        sides=[arm.side] if arm.stance!="dagger" else ["right","left"]
        for side in sides:
            postfix="-left" if arm.stance=="dagger" and side=="left" else ""
            joint="r" if side=="right" else "l"
            # The grip sits below the wrist landmark in the palm.
            offset=[-.012 if side=="right" else .012,-.081,.016]
            rotation=[.70710678,0,0,.70710678]
            if arm.stance=="shield":
                offset=[.048,-.077,.043]
                rotation=[.45,-.52,-.40,.60588778]
            plug=f'mesh = "{base}/{arm.name}.glb"\njoint = "hand_{joint}"\noffset = {offset}\nrotation = {rotation}\n\n[material]\ntexture = "{texture}"\ncolour_op = "texture"\n'
            if trail:
                colour=[249,160,71,202] if solar else [153,205,239,202]
                plug+=f'\n[trail]\nsteps = 9\npoint_a = {trail[0]:.4f}\npoint_b = {trail[1]:.4f}\ncolour = {colour}\n'
            (output/(arm.name+postfix+".csplug")).write_text(plug)
    original=(PACKAGE/"chr"/body/key/"worn.cschr").read_text()
    dest=PACKAGE/"chr"/body/key/"equipped";dest.mkdir(exist_ok=True)
    for arm in arms:
        mounts={arm.side:f"{folder(key,arm)}/{arm.name}.csplug"}
        if arm.stance=="shield":
            main=arms[0];mounts['right']=f"{folder(key,main)}/{main.name}.csplug"
        if arm.stance=="dagger":
            mounts['left']=f"{folder(key,arm)}/{arm.name}-left.csplug"
        extra="\n[plugs]\n"+"".join(f'{k} = "{v}"\n' for k,v in mounts.items())
        equipped=original+extra
        if arm.stance in {"two_handed","staff","bow"}:
            import tomllib
            from grips import fit
            binding=tomllib.loads(equipped)
            path=dest/(arm.stance+".timeline.glb")
            fit(PACKAGE,binding,arm,path)
            equipped=equipped.replace(binding["timeline"],path.relative_to(PACKAGE).as_posix())
        (dest/(arm.stance+".cschr")).write_text(equipped)

if __name__=="__main__":
    build(sys.argv[1])
