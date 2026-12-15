"""Skin, unwrap and simplify sculpted surfaces with a shared texel scale per part."""
from dataclasses import dataclass, replace
from math import pi
import numpy as np
from assetlib import Mesh


def unit(a):
    return a/np.maximum(1.e-12,np.linalg.norm(a,axis=-1,keepdims=True))


@dataclass
class Patch:
    material: str
    xyz: np.ndarray
    rest: np.ndarray
    skin: object
    closed: bool
    ends: tuple
    detail: float
    limit: int
    hem_follow: float = 0
    split_robe: bool = False
    robe_thigh: int | None = None
    compact_tip: bool = False
    compact_root: bool = False
    taper_from: int = 2
    single_section: object = None
    convex_caps: bool = False
    root_anchors: dict | None = None

    def __post_init__(self):
        p=self.xyz
        # One horizontal coordinate per meridian, one vertical per contour.
        self.u=self.lengths(np.diff(p,axis=1),0)
        self.v=self.lengths(np.diff(p,axis=0),1)
        circumference=np.linalg.norm(np.diff(p,axis=1),axis=2)
        arcs=np.pad(np.cumsum(circumference,axis=1),((0,0),(1,0)))
        self.width=arcs[:,-1].max()
        # Taper the UV outline with each physical ring or lock. The crown
        # and the narrow joint ends keep the same grain size as the wide middle.
        self.ring_u=.5+(arcs-.5*arcs[:,-1:])/self.width
        # A closed sleeve has a seam down the back. Keeping its two seam edges
        # parallel avoids diagonal shear as the circumference changes. Open hair
        # panels can taper freely around their centre ridge.
        if self.closed and self.material not in {"palm","finger"}:
            self.width=self.u[-1]
            self.ring_u=np.broadcast_to(self.u/self.width,arcs.shape)
        self.height=self.v[-1]
        self.u/=self.u[-1]
        self.v/=self.height
        du=np.gradient(p,axis=1)
        if self.closed:
            du[:,0]=du[:,-1]=(p[:,1]-p[:,-2])*.5
        self.normals=unit(np.cross(du,np.gradient(p,axis=0)))
        self.nrow,self.ncol=np.array(p.shape[:2])-1

    @staticmethod
    def lengths(edges,axis):
        steps=np.linalg.norm(edges,axis=-1).mean(axis=axis)
        return np.r_[0,np.cumsum(np.maximum(steps,.00001))]

    def cuts(self,count,axis):
        # Preserve the most prominent contour changes as rings are removed.
        if axis==1:
            # Break both half-circles into balanced arcs; the centre meridian
            # carries the nasal bridge and prevents opposing cap edges collapsing.
            n=self.ncol
            if self.closed and count>=4:
                return np.r_[np.rint(np.linspace(0,n//2,count//2+1)),
                             np.rint(np.linspace(n//2,n,count-count//2+1))[1:]].astype(int)
            return np.rint(np.linspace(0,n,count+1)).astype(int)
        points=self.xyz
        param=self.v
        chosen=[0,len(param)-1]
        while len(chosen)<=count:
            best=(-1,None)
            for a,b in zip(chosen,chosen[1:]):
                if b<=a+1: continue
                f=((param[a+1:b]-param[a])/(param[b]-param[a]))[:,None,None]
                error=np.linalg.norm(points[a+1:b]-((1-f)*points[a]+f*points[b]),axis=2).max(axis=1)
                error+=.06*np.minimum(param[a+1:b]-param[a],param[b]-param[a+1:b])*self.height
                i=int(error.argmax())
                best=max(best,(error[i],a+i+1))
            chosen.append(best[1])
            chosen.sort()
        return np.array(chosen)

    def influences(self,point):
        x,y,z=point
        if self.robe_thigh is not None and y > .63:
            # Ease the front rise of the trousers into the pelvis. The
            # seat keeps following the thigh as the knee folds upward.
            rise = 2.05*(y-.63)*(1+8*z)
            return (1, self.robe_thigh), np.clip(1-rise, 0, 1)
        if self.material in {"skirt","skirtside","sashfall"}:
            if self.split_robe:
                thigh = 2 if x > 0 else 5
                if y < .63 and z >= 0:
                    # The front folds over the kneecap.
                    return (thigh, thigh+1), min(.75, .63-y)
                follow = .89 + .11*np.clip((.844-y)/.214, 0, 1)
                if z < 0:
                    # The back hangs from the pelvis. Blend in the calf
                    # across the knee and around the sides, so a raised
                    # heel carries the hem without pulling a sharp fold.
                    rear = min(1, -z/.155)
                    carry = .12 + .28*np.clip((.875-y)/.38, 0, 1)
                    follow *= 1-rear*(1-carry)
                    follow *= np.clip((.982-y)/.138, 0, 1)
                    heel = np.clip((.72-y)/.28, 0, 1)*min(1, -z/.08)
                    return (1, thigh, thigh+1), (1-follow, follow*(1-heel), follow*heel)
                return (1, thigh), follow*np.clip((.982-y)/.138, 0, 1)
            swing=np.clip((.93-y)/.27,0,1)*(.35+.50*min(1,abs(x)/.16))
            # Long panels need thigh support near the centre seam as the
            # hips descend. Leave the waistband and shorter panels alone.
            if self.hem_follow:
                swing=max(swing,self.hem_follow*np.clip((.81-y)/.24,0,1))
            return (1,2 if x>0 else 5),swing
        if self.material=="mantle":
            follow=np.clip((abs(x)-.142)/.11,0,1)*np.clip((1.46-y)/.09,0,1)
            return (9,12 if x>0 else 15),follow*.90
        return self.skin(y)

    def bounds(self):
        yield self.width,self.height
        for i,enabled in enumerate(self.ends):
            if enabled:
                ring=self.xyz[-1 if i else 0]
                # Separate planar charts for the two ends, including their seam vertices.
                _,_,basis=np.linalg.svd(ring[:-1]-ring[:-1].mean(0),full_matrices=False)
                q=ring@basis[:2].T
                yield tuple(np.maximum(np.ptp(q,axis=0),.001))


def layout(patches,size=512):
    # Pack strips, locks, palms and end discs at the same metres-per-texel ratio.
    rects=[(i,j,w,h) for i,p in enumerate(patches) for j,(w,h) in enumerate(p.bounds())]
    rects.sort(key=lambda r:-max(r[2:]))
    def fit(scale):
        free=[(0,0,size,size)]
        placed={}
        for i,j,w,h in rects:
            W,H=np.maximum(4,np.ceil(np.array([w,h])*scale).astype(int))+6
            choices=[]
            for n,(x,y,fw,fh) in enumerate(free):
                for rot,(rw,rh) in enumerate(((W,H),(H,W))):
                    if rw<=fw and rh<=fh:
                        choices.append((min(fw-rw,fh-rh),fw*fh-rw*rh,n,rot,rw,rh))
            if not choices: return None
            _,_,n,rot,rw,rh=min(choices)
            x,y,fw,fh=free.pop(n)
            placed[i,j]=(int(x+3),int(y+3),int(rw-6),int(rh-6),rot)
            if fw-rw>fh-rh:
                free.extend(((x+rw,y,fw-rw,fh),(x,y+rh,rw,fh-rh)))
            else:
                free.extend(((x+rw,y,fw-rw,rh),(x,y+rh,fw,fh-rh)))
        return placed
    lo,hi=0,15000
    for _ in range(19):
        mid=(lo+hi)/2
        if fit(mid): lo=mid
        else: hi=mid
    return fit(lo)


def resolutions(slots,lod,triangle_budget=None,minimums=None,*,patch_minimums=None):
    patches=[p for group in slots.values() for p in group if lod<=p.limit]
    target=(2992,1794,900,364)[lod] if triangle_budget is None else triangle_budget
    counts=[[1,3 if p.closed else 1] for p in patches]
    if lod==0:
        minimum={"ear":(3,6),"face":(13,28),"horn":(5,8),"strand":(4,3),
                 "plait":(6,6),"strap":(2,7),"toehide":(3,6),"nosepad":(3,10),"sash":(3,12)}
        for n,p in zip(counts,patches):
            r,c=minimum.get(p.material,(1,n[1]))
            n[:]=[min(r,p.nrow),max(n[1],min(c,p.ncol))]
    if minimums or patch_minimums:
        by_material=minimums or {}
        by_patch=patch_minimums or {}
        for n,p in zip(counts,patches):
            r,c=by_patch.get(id(p),by_material.get(p.material,(1,n[1])))
            n[0]=max(n[0],min(r,p.nrow))
            n[1]=max(n[1],min(c,p.ncol))
    def cost(p,r,c): return c*(2*r+sum(p.ends))
    total=sum(cost(p,*n) for p,n in zip(patches,counts))
    while True:
        best=None
        for i,(p,(r,c)) in enumerate(zip(patches,counts)):
            for axis,available,step,importance in (
                (0,r<p.nrow,2*c,p.height*.95/r),
                (1,c<p.ncol,2*r+sum(p.ends),p.width/c)):
                if not available or total+step>target: continue
                score=importance*p.detail/(1+.01*step)
                if best is None or score>best[0]: best=(score,i,axis,step)
        if best is None: break
        _,i,axis,step=best
        counts[i][axis]+=1
        total+=step
    return {id(p):n for p,n in zip(patches,counts)}


def atlas_uv(rect,s,t):
    x,y,w,h,rot=rect
    if rot: s,t=t,1-s
    return ((x+.5+s*(w-1))/512,(y+.5+t*(h-1))/512)


def assemble(patches,rects,resolution,*,compact=False,lod=0):
    mesh=Mesh()
    for i,p in enumerate(patches):
        if id(p) not in resolution: continue
        r,c=resolution[id(p)]
        if r==1 and lod>=2 and p.single_section is not None:
            p=replace(p,xyz=p.single_section(p.xyz.copy(),lod))
        if p.root_anchors and lod in p.root_anchors:
            # The coarsest flank may lie inside the hip pivot. Keep the
            # first ring seated on the trunk while the knee swings freely.
            trunk,center=p.root_anchors[lod]
            xyz=p.xyz.copy()
            xyz[0]+=center-xyz[0,:-1].mean(axis=0)
            p=replace(p,xyz=xyz)
        def influence(row,point):
            # The first ring also anchors wings, legs and feelers.
            # Their rest heights encode hinge weights, not row numbers.
            if row==0 and p.root_anchors and lod in p.root_anchors:
                return ((trunk,trunk),0.)
            return p.influences(point)
        rows=p.cuts(r,0)
        cols=p.cuts(c,1)
        start=len(mesh.positions)
        def vertex(row,col,normal,uv):
            joints,weight=influence(row,p.rest[row,col])
            return mesh.vertex(p.xyz[row,col],normal,uv,joints,weight)
        # On small distant animals the tiny end discs of a rounded
        # lobe can each be a single pole. Keep at least one wide ring
        # between them and use the strip UVs up to each tip.
        poles=False
        if compact and p.closed and all(p.ends) and r>=2:
            widths=np.linalg.norm(np.diff(p.xyz[[0,-1]],axis=1),axis=2).sum(axis=1)
            poles=widths.max()<.15*p.width
        # A tapered toe has an open root at the heel. Keep its broad
        # contact ring and close only the opposite end with a pole.
        # Thin appendages can taper into a joint instead. A single
        # root on a leg leaves the whole toe ring in ground contact.
        taper=compact and lod>=p.taper_from and r>=2
        # A flattened wing can close at both ends even if its root
        # section is too wide for the automatic lobe rule.
        if taper and p.compact_root and p.compact_tip:
            poles=True
        # At long range a buried shoulder can use one vertex. Keep
        # the opposite cap broad enough to meet the webbed toe.
        socket=(taper and p.compact_root and not p.compact_tip and all(p.ends)
                and p.root_anchors is not None and lod in p.root_anchors)
        root_pole=poles or socket or (taper and p.compact_root and not p.ends[1])
        # Keep the base disc of a tapered feeler or a tail with a
        # broad root. Only the tip collapses to a pole.
        cone=(compact and lod>=p.taper_from and (r==1 or p.convex_caps) and p.compact_tip
              and not p.compact_root and all(p.ends))
        tip_pole=poles or cone or (taper and p.compact_tip and not p.ends[0])
        rings=rows[int(root_pole):len(rows)-int(tip_pole)]
        for row in rings:
            for col in cols:
                vertex(row,col,p.normals[row,col],atlas_uv(rects[i,0],p.ring_u[row,col],p.v[row]))
        if root_pole or tip_pole:
            for end,enabled in enumerate((root_pole,tip_pole)):
                if not enabled: continue
                row=rows[-1] if end else rows[0]
                center=p.xyz[row,:-1].mean(axis=0)
                axis=unit(p.normals[row,:-1].mean(axis=0))
                joint,weight=influence(row,p.rest[row,:-1].mean(axis=0))
                uv=atlas_uv(rects[i,0],.5,p.v[row])
                tip=mesh.vertex(center,axis,uv,joint,weight)
                first=start+end*(len(rings)-1)*(c+1)
                for a in range(first,first+c):
                    mesh.indices.extend((tip,a,a+1) if end else (tip,a+1,a))
        for h in range(len(rings)-1):
            for k in range(c):
                a=start+h*(c+1)+k
                b=a+c+1
                mesh.indices.extend((a,a+1,b+1,a,b+1,b))
        if (root_pole or tip_pole) and not (cone or socket): continue
        j=0
        for end,enabled in enumerate(p.ends):
            if not enabled or (cone and end): continue
            j+=1
            if socket and not end: continue
            row=rows[-1] if end else 0
            ring=p.xyz[row,:-1]
            center=p.xyz[row,cols[:-1]].mean(0)
            _,_,basis=np.linalg.svd(ring-center,full_matrices=False)
            normal=basis[-1].copy()
            outward=center-p.xyz[rows[-2] if end else rows[1],:-1].mean(0)
            if normal@outward<0: normal*=-1
            planar=(p.xyz[row]-center)@basis[:2].T
            local=(planar-planar.min(0))/np.maximum(1.e-9,np.ptp(planar,axis=0))
            # A planar convex cap can use a fan anchored at the rim.
            # Omit the duplicate at the seam and keep the cap UV island.
            if socket or (compact and lod>=2 and p.convex_caps):
                rim=[vertex(row,k,normal,atlas_uv(rects[i,j],*local[k])) for k in cols[:-1]]
                for a,b in zip(rim[1:],rim[2:]):
                    mesh.indices.extend((rim[0],a,b) if end else (rim[0],b,a))
                continue
            joint,weight=influence(row,p.rest[row,cols[:-1]].mean(0))
            mid=mesh.vertex(center,normal,atlas_uv(rects[i,j],*local[cols[:-1]].mean(0)),joint,weight)
            rim=[vertex(row,k,normal,atlas_uv(rects[i,j],*local[k])) for k in cols]
            for a,b in zip(rim,rim[1:]):
                mesh.indices.extend((mid,a,b) if end else (mid,b,a))
    return mesh
