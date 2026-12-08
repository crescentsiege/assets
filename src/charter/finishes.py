"""Limewash, dock boards and the parcel post's coiled brass coaching horn."""
from craft import *
from assetlib import Glb,material
from shapes import PLASTER
from land import ground

def plaster(path):
    y,x=np.mgrid[0:1:256j,0:1:256j]
    rng=np.random.default_rng(1301)
    soft=np.array(Image.fromarray(rng.integers(0,255,(12,14),dtype='uint8')).resize((256,256),Image.Resampling.BICUBIC))/255
    base=np.array([221,211,190])
    damp=np.exp(-((1-y)/(.13+.06*soft))**2)
    corners=np.exp(-(np.minimum(x,1-x)/.078)**2)*(.24+.76*y*y)
    colour=base-(.87+.18*soft)[...,None]*(damp[...,None]*[24,26,24]+corners[...,None]*[14,15,15])
    colour+=(rng.standard_normal(x.shape)*.63)[...,None]
    Image.fromarray(np.clip(colour,0,255).astype('uint8')).save(path)

def postal_horn():
    from PIL import ImageDraw
    ink=(236,202,135);base=(95,48,36)
    # Keep the same mounting and border as the charter seal.
    im=emblem(None,base,ink)
    d=ImageDraw.Draw(im)
    paths=[[(44,71),(77,90),(153,94),(170,132)],
           [(170,132),(198,194),(117,221),(85,181)],
           [(85,181),(52,137),(93,108),(122,110)],
           [(122,110),(160,112),(176,98),(199,67)]]
    parts=[]
    for segment in paths:
        a,b,c,e=np.asarray(segment,float)
        t=np.linspace(0,1,56,endpoint=False)[:,None]
        parts.append((1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*e)
    points=np.vstack([*parts,paths[-1][-1]])
    tangent=np.gradient(points,axis=0);tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    normal=np.column_stack((-tangent[:,1],tangent[:,0]))
    u=np.linspace(0,1,len(points));radius=3.7+5.6*u+18*np.clip((u-.79)/.21,0,1)**2
    def tube(start,end,colour,offset):
        left=points+normal*(radius*start+offset)[:,None];right=points+normal*(radius*end+offset)[:,None]
        d.polygon([tuple(p) for p in np.vstack([left,right[::-1]])],fill=colour)
    tube(-1.16,1.16,(76,44,27),1);tube(-1,1,(178,124,62),0)
    tube(-.76,.15,(219,164,84),0);tube(-.62,-.29,(249,212,143),0)
    def mouth(center,axis,across,long,deep,fill):
        t=np.linspace(0,2*math.pi,75)
        pts=center+np.cos(t)[:,None]*long*across+np.sin(t)[:,None]*deep*axis
        d.polygon([tuple(v) for v in pts],fill=fill)
    end=points[-1];v=tangent[-1];n=normal[-1]
    mouth(end,v,n,27,9,(246,209,132));mouth(end+.1*v,v,n,23,6,(83,49,30))
    mouth(end+1.5*n,v,n,15,3,(121,75,37))
    mouth(points[0],tangent[0],normal[0],8,3,(242,207,143))
    return im

class Frame(BuildingSurface):
    def simple_face(self,points,mat,coords=None):
        if mat!=PLASTER:super().simple_face(points,mat,coords)

class Lime(FullSheet):
    def face(self,points,mat,coords=None):
        a=np.array(points);axis=0 if np.ptp(a[:,0])>=np.ptp(a[:,2]) else 2
        low=a[:,axis].min();span=max(.01,np.ptp(a[:,axis]))
        uv=[(.015+.97*(p[axis]-low)/span,.035+.95*np.clip(1-(p[1]+.38)/3.4,0,1)) for p in points]
        self.simple_face(points,0,uv)

def coating(m,walls):
    for x,z,w,d in walls:m.box(x,-.65,z,w,3.67,d,0)
    for side in (-1,1):
        tri=[(-4.55,2.9,3.5*side),(4.55,2.9,3.5*side),(0,5.03,3.5*side)][::side]
        m.face(tri,0)
    yield
    for side in (-1,1):
        z=3.4*side
        m.face([(0,5.03,z),(4.55,2.9,z),(-4.55,2.9,z)][::side],0)
    yield

def dock_floor(m):
    # Each course samples one individual board from the ferry landing's diffuse.
    # The butts alternate in successive courses and the grain runs along the planks.
    base=float(ground(81,63))
    for row in range(22):
        z0=-3.06+.278*row;z1=z0+.272
        cuts=[-4,-1.32,1.36,4] if row%2==0 else [-4,-2.66,.02,2.7,4]
        for i,(l,r) in enumerate(zip(cuts,cuts[1:])):
            l+=.005;r-=.005
            pts=[(x,float(ground(81+x,63+z))-base+.066,z) for x,z in [(l,z1),(r,z1),(r,z0),(l,z0)]]
            board=(row+2*i)%5;v=(47*board+2)/256
            start=.03+.04*((row+3*i)%4);end=start+.78*(r-l)/2.69
            m.simple_face(pts,0,[(start,v+.166),(end,v+.166),(end,v),(start,v)])
            for j,k in ((0,1),(1,2)):
                a,b=pts[j],pts[k];c=(b[0],b[1]-.035,b[2]);e=(a[0],a[1]-.035,a[2])
                m.simple_face([a,b,c,e],0,[(start,v),(end,v),(end,v-.006),(start,v-.006)])
        if row in (18,21):yield

def shell(path,frame,collision,walls,timber):
    sections=[('Timber and stone',Frame(),frame,timber),
              ('Limewash',Lime(),lambda m:coating(m,walls),'obj/blocking/charter/limewash.ktx2'),
              ('Landing boards',FullSheet(),dock_floor,'terrain/sedge-ground/oak-landing.ktx2')]
    fitted_shape(path,sections,collision)
