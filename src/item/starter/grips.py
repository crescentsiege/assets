"""Fit the supporting palm to the authored grip while retaining torso motion and swing timing."""
from pathlib import Path
from math import sin,cos,pi
import json,struct,tomllib
import numpy as np

def unit(v):
    return v/max(float(np.linalg.norm(v)),1e-12)

def matrix(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                     [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                     [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])

def quaternion(m):
    # Use the largest diagonal component for stable conversion near a half-turn.
    a=np.array([1+2*m[i,i]-np.trace(m) for i in range(3)]+[1+np.trace(m)])
    i=int(a.argmax());q=np.zeros(4);q[i]=np.sqrt(max(0,a[i]))/2;d=4*q[i]
    if i==3:
        q[:3]=[(m[2,1]-m[1,2])/d,(m[0,2]-m[2,0])/d,(m[1,0]-m[0,1])/d]
    else:
        j,k=(i+1)%3,(i+2)%3
        q[j]=(m[j,i]+m[i,j])/d
        q[k]=(m[k,i]+m[i,k])/d
        q[3]=(m[k,j]-m[j,k])/d
    return unit(q)

def swing(before,after):
    a,b=unit(before),unit(after)
    v=np.cross(a,b);c=float(a@b)
    if c<-.999999:
        axis=unit(np.cross(a,np.eye(3)[abs(a).argmin()]))
        return 2*np.outer(axis,axis)-np.eye(3)
    k=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
    return np.eye(3)+k+k@k/(1+c)

def glb(path):
    data=bytearray(path.read_bytes())
    n,=struct.unpack_from("<I",data,12)
    return data,json.loads(data[20:20+n]),n+28

def channels(data,doc,offset):
    animation=doc["animations"][0];result={}
    for ch in animation["channels"]:
        if ch["target"]["path"]!="rotation":continue
        sampler=animation["samplers"][ch["sampler"]]
        accessor=doc["accessors"][sampler["output"]]
        view=doc["bufferViews"][accessor["bufferView"]]
        result[ch["target"]["node"]]=np.ndarray((accessor["count"],4),dtype="<f4",buffer=data,
           offset=offset+view.get("byteOffset",0)+accessor.get("byteOffset",0))
    return result

class ArmChain:
    def __init__(self,start,bind,tracks,frame):
        self.start=start
        self.shoulder,self.upper,self.fore=bind[start:start+3]
        self.lengths=np.linalg.norm(self.upper),np.linalg.norm(self.fore)
        self.reach=sum(self.lengths)-.003
        self.local=[matrix(tracks[i][frame]) for i in range(start,start+3)]
        self.elbow_rotation=self.local[0]@self.local[1]
        self.hand_rotation=self.elbow_rotation@self.local[2]
        self.wrist=self.shoulder+self.local[0]@self.upper+self.elbow_rotation@self.fore
        self.grip=np.array([.012 if start==12 else -.012,-.081,.016])

    def pose(self,wrist,hand):
        ray=wrist-self.shoulder
        distance=np.linalg.norm(ray)
        direction=unit(ray)
        upper,lower=self.lengths
        along=(upper*upper-lower*lower+distance*distance)/(2*distance)
        out=np.array([1 if self.start==12 else -1,-.56,-.37])
        pole=unit(out-direction*(out@direction))
        elbow=self.shoulder+direction*along+pole*np.sqrt(max(0,upper**2-along**2))
        first=swing(self.local[0]@self.upper,elbow-self.shoulder)@self.local[0]
        second=swing(self.elbow_rotation@self.fore,wrist-elbow)@self.elbow_rotation
        return first,first.T@second,second.T@hand

def constrained(point,center,radius):
    ray=point-center;d=np.linalg.norm(ray)
    return center+ray*min(1,radius/max(d,1e-12))

def fit_frame(bind,tracks,frame,stance,form,phase,action):
    left=stance=="bow"
    lead=ArmChain(12 if left else 15,bind,tracks,frame)
    support=ArmChain(15 if left else 12,bind,tracks,frame)
    lead_rotation=lead.hand_rotation
    other_rotation=support.hand_rotation
    plug=matrix([.70710678,0,0,.70710678])
    goal=lead.wrist.copy()
    goal[0]*=.23 if left else .30
    if left:
        drawing=sin(pi*phase)**2 if action=="shoot" else .27
        # Local +X points from the bow grip toward the centre of the string.
        toward=unit(np.array([-.81,.13,-.56]))
        up=unit(np.array([.03,1,.10])-toward*(toward@np.array([.03,1,.10])))
        item=np.column_stack((toward,up,np.cross(toward,up)))
        lead_rotation=item@plug.T
        string=.162 if form=="willow" else .162*1.24
        contact=np.array([string,0,0])
        goal=np.array([.105+.056*drawing,.058+.036*drawing,.273+.092*drawing])
        if action=="shoot" and phase>.59:
            # On release the drawing fingers travel back, then settle onto the string.
            contact[0]+=.12*sin(pi*(phase-.59)/.41)
    else:
        contact=np.array([0,-.178 if stance=="two_handed" else .29,0])
    lead_offset=lead_rotation@lead.grip
    difference=lead_offset+lead_rotation@plug@contact-other_rotation@support.grip
    # The second wrist has a fixed offset from the first. Find the common
    # reachable volume before solving each arm's elbow, including broad rigs.
    for _ in range(22):
        goal=constrained(goal,lead.shoulder,lead.reach)
        goal=constrained(goal,support.shoulder-difference,support.reach)
    for arm,wrist,hand in ((lead,goal,lead_rotation),(support,goal+difference,other_rotation)):
        if np.linalg.norm(wrist-arm.shoulder)>arm.reach+.001:raise ValueError("Grip outside arm reach")
        for j,rotation in enumerate(arm.pose(wrist,hand),start=arm.start):
            q=quaternion(rotation)
            if q@tracks[j][frame]<0:q=-q
            tracks[j][frame]=q

def fit(package,desc,arm,dest):
    data,anim,offset=glb(package/desc["timeline"])
    _,rig,_=glb(package/desc["skeleton"])
    bind=np.array([n.get("translation",(0,0,0)) for n in rig["nodes"]])
    tracks=channels(data,anim,offset)
    clips=tomllib.loads((package/desc["clips"]).read_text())["clip"]
    suffix="_"+arm.stance
    for c in clips:
        if not c["name"].endswith(suffix):continue
        start,end=c["start"],c["end"]
        action=c["name"].removesuffix(suffix)
        for f in range(start,end+1):
            fit_frame(bind,tracks,f,arm.stance,arm.form,(f-start)/max(1,end-start),action)
    dest.write_bytes(data)
