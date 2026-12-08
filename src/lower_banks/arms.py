"""Forged towpath fittings. The Lunar ferrule carries a gauge, the Solar guard a rope eye."""
from pathlib import Path
from math import pi, cos, sin
import sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from assetlib import Mesh,Glb,material,PACKAGE

FAMILIES=('blade','shield','greatblade','dagger','bow','staff','mace')
ARMS=(('notch-hanger','lock-board','rivet-shear','splice-knife','water-yew','float-stave','gauge-mallet'),
      ('eye-hanger','rope-buckler','haul-cleaver','sail-hook','rush-horn','sun-float','capstan-mace'))
GRIP=(.008,.241)
TRIM=(.258,.49)
EDGE=(.510,.743)
PAINT=(.759,.992)

def shaft(m,low,high,radius,band,sides=8):
    m.rings([(low,0,0,radius*.84,radius*.84),(low+.018,0,0,radius,radius),
             (high-.018,0,0,radius,radius),(high,0,0,radius*.84,radius*.84)],sides,band)

def eye(m,x,y,z,r,tube):
    # An open ferrule shows sky through the bow of the rivet.
    start=len(m.positions);n,k=10,4
    for i in range(n+1):
        a=i*2*pi/n
        for j in range(k+1):
            b=j*2*pi/k; radial=r+tube*cos(b)
            norm=(cos(a)*cos(b),sin(a)*cos(b),sin(b))
            m.vertex((x+radial*cos(a),y+radial*sin(a),z+tube*sin(b)),norm,(.27+.21*j/k,i/n))
    for i in range(n):
        for j in range(k):
            a=start+i*(k+1)+j;b=a+k+1
            m.indices.extend((a,b,b+1,a,b+1,a+1))

def steel(m,form,solar):
    length={'blade':.83,'greatblade':1.23,'dagger':.39}[form]
    width={'blade':.043,'greatblade':.066,'dagger':.032}[form]
    grip=-.27 if form=='greatblade' else -.108
    shaft(m,grip,.064,.024 if form=='greatblade' else .020,GRIP)
    span=width*(2.7 if solar else 2.3)
    m.rings([(.041,0,0,span*.74,.024),(.064,0,0,span,.029),
             (.091,.008,0,span*(.72 if solar else .46),.020)],8,TRIM)
    points=[(.08,0,.80),(.16,0,1),(.34,-.009,.69),(.65,.006,.83),(.84,.026,1.12),(1,.083,.02)]
    if solar:
        points=[(.08,0,.73),(.19,-.012,.93),(.42,0,.73),(.71,.034,1.26),(.91,.086,1.04),(1,.142,.03)]
    sweep=.67 if form=='dagger' else .86 if form=='greatblade' else 1
    m.rings([(max(.085,h*length),dx*sweep,0,max(.002,w*width),max(.001,.017*(1.07-h))) for h,dx,w in points],6,EDGE)
    eye(m,span*.83,.085,0,.035 if solar else .023,.008)
    m.rings([(grip-.03,0,0,.021,.018),(grip-.012,0,0,.033,.027),(grip+.011,0,0,.022,.020)],8,TRIM)
    return (.09,length)

def board(m,solar):
    sides=12 if solar else 8; starts=[]
    for i,(scale,depth) in enumerate(((.16,-.057),(.91,-.033),(1,-.007),(.98,.027),(.86,.034),(.35,.070),(.24,.108),(.08,.13))):
        starts.append(len(m.positions))
        for j in range(sides+1):
            a=2*pi*j/sides
            width=.313 if solar else .252
            xx=width*sin(a)*scale*(1 if solar else 1-.4*max(0,-cos(a)))
            yy=(.325 if solar else .419)*cos(a)*scale
            band=TRIM if i in (2,3,6,7) else PAINT
            normal=np.array([sin(a)*.45,cos(a)*.45,1 if i>=2 else -1])
            m.vertex((xx,yy,depth),normal/np.linalg.norm(normal),(band[0]+(band[1]-band[0])*j/sides,scale))
    for a,b in zip(starts,starts[1:]):
        for j in range(sides):m.indices.extend((a+j,b+j,a+j+1,a+j+1,b+j,b+j+1))
    for start,depth in ((starts[0],-.057),(starts[-1],.131)):
        center=m.vertex((0,0,depth),(0,0,1 if depth>0 else -1),(.37,.5))
        for j in range(sides):m.indices.extend((start+j,center,start+j+1))
    eye(m,0,.16,.058,.065 if solar else .045,.011)
    return None

def arch(m,solar):
    length=.72 if solar else .80
    for sign in (-1,1):
        sections=[(0,0,.024),(.27,.014,.041),(.52,.069,.047),(.77,.139,.034),(.91,.189,.024),(1,.162,.008)]
        m.rings(sorted((sign*h*length,dx*(1.24 if solar else 1),0,w,.013+w*.23) for h,dx,w in sections),7,PAINT)
    x=.162*(1.24 if solar else 1)
    m.rings([(-length,x,0,.003,.003),(length,x,0,.003,.003)],4,GRIP)
    shaft(m,-.104,.104,.031,GRIP)
    eye(m,.034,.14,0,.025,.006)
    return None

def weight(m,form,solar):
    staff=form=='staff'
    lo,hi=(-.66,.87) if staff else (-.13,.46)
    shaft(m,lo,hi,.023 if staff else .027,PAINT,6)
    shaft(m,-.09,.106,.032,GRIP)
    m.rings([(hi-.075,0,0,.032,.032),(hi-.03,0,0,.064,.051),(hi+.015,0,0,.043,.040)],8,TRIM)
    if staff:
        eye(m,0,hi+.091,0,.093 if solar else .073,.020)
        m.rings([(hi+.043,0,0,.013,.014),(hi+.11,0,0,.037,.032),(hi+.158,0,0,.008,.01)],6,PAINT)
    else:
        for i in range(5 if solar else 4):
            a=2*pi*i/(5 if solar else 4)
            m.rings([(hi+h,cos(a)*r,sin(a)*r,w,w*.77) for h,r,w in [(-.095,.035,.022),(-.012,.079,.044),(.089,.081,.039),(.116,.037,.020)]],4,EDGE)
        eye(m,0,hi+.129,0,.033,.01)
    return (hi-.10,hi+.16)

def atlas(path,solar,family):
    y,x=np.mgrid[:256,:64];u=x/63;v=y/255
    ranges=((92,66,45),(170,118,64),(178,156,117),(156,106,58)) if solar else ((61,52,46),(148,163,170),(170,187,193),(51,74,92))
    arr=[]
    for i,base in enumerate(ranges):
        fold=((v*15+.46*u)%1)
        grain=.022*np.sin(73*u+3*np.sin(19*v))+.016*np.cos(159*v+5*u)
        light=.89+.11*np.cos((u-.30)*pi*2)+grain
        if i==0:light+=.15*np.exp(-((fold-.24)/.08)**2)-.28*np.exp(-((fold-.07)/.055)**2)
        if i in (1,2):light+=.27*np.exp(-((u-.32)/.065)**2)-.12*np.exp(-((u-.76)/.12)**2)
        if i==3:light+=.095*np.cos(14*u)+.24*(np.abs((v*12)%1-.2)<.035)*(u<(.42 if family!='shield' else .65))
        arr.append(np.uint8(np.clip(np.array(base)*light[...,None],0,255)))
    Image.fromarray(np.concatenate(arr,axis=1)).save(path)

def build(arms=ARMS, issue="towpath", finish=None, painter=atlas):
    for nation,names in enumerate(arms):
        for family,name in zip(FAMILIES,names):
            folder='item/'+{'bow':'bows','shield':'shields'}.get(family,'melee')+'/'+issue
            dest=PACKAGE/folder;dest.mkdir(parents=True,exist_ok=True)
            m=Mesh()
            if family=='bow':trail=arch(m,nation)
            elif family=='shield':trail=board(m,nation)
            elif family in ('staff','mace'):trail=weight(m,family,nation)
            else:trail=steel(m,family,nation)
            if finish:finish(m,family,nation)
            assert 50<=len(m.indices)//3<=400,(name,len(m.indices)//3)
            tex=f'{folder}/{name}.ktx2';mesh=f'{folder}/{name}.glb'
            g=Glb();material(g,tex);g.doc.update(nodes=[{'mesh':0}],scenes=[{'nodes':[0]}],scene=0,meshes=[{'primitives':[m.primitive(g)]}]);g.write(PACKAGE/mesh)
            painter(dest/(name+'.png'),nation,family)
            for side in (('r','l') if family=='dagger' else ('l',) if family in ('shield','bow') else ('r',)):
                normal=family!='shield'
                offset=([.012 if side=='l' else -.012,-.081,.016] if normal else [.048,-.077,.043])
                rot=[.70710678,0,0,.70710678] if normal else [.45,-.52,-.40,.60588778]
                text=f'mesh = "{mesh}"\njoint = "hand_{side}"\noffset = {offset}\nrotation = {rot}\n\n[material]\ntexture = "{tex}"\ncolour_op = "texture"\n'
                if trail:text+=f'\n[trail]\nsteps = 9\npoint_a = {trail[0]:.4f}\npoint_b = {trail[1]:.4f}\ncolour = {[246,178,92,196] if nation else [174,215,225,192]}\n'
                key=name+('-left' if family=='dagger' and side=='l' else '')
                (dest/(key+'.csplug')).write_text(text)
if __name__=='__main__':build()
