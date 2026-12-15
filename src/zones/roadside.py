"""Small work yards and paths from the field roads to their markers."""
from math import cos, sin, hypot
import numpy as np
from .hunting import FIELDS, noise, track_distance
from .groves import restrictions, reserve


def stops(zone):
    """Use the same three stations at each bend as hunting.markers."""
    route=FIELDS[zone]["road"]
    for i,(x,z) in enumerate(route[2:-1]):
        for j,(dx,dz) in enumerate(((-15,8),(11,-9),(-9,17))):
            yield i,j,x+dx,z+dz,x,z


def plant(zone,rows,walk,ground,palette,*,rows_per_side=5):
    from verges import place
    # Match Bellwater's half-metre footprint clearance in check_launch.
    margin=.51 if zone=="reach" else .34
    region=FIELDS[zone]
    rng=np.random.default_rng(region["seed"]*1713)
    avoid=list(restrictions(zone))
    blocked=~walk.copy()
    # Keep the carriage road, approaches to every door and the server's
    # spawn rectangles clear. Only the actual hulls change the walk grid.
    for a,b,r,s in avoid:
        blocked[max(0,int(b)-3):int(s)+4,max(0,int(a)-3):int(r)+4]=True
    for i,j,x,z,_,_ in stops(zone):
        blocked[z-3:z+3,x-3:x+3]=True
        angle=np.deg2rad(i*31+j*72)
        dx,dz=sin(angle),cos(angle)
        b,a=np.mgrid[-17:18,-17:18]+.5
        forward=a*dx+b*dz
        side=a*dz-b*dx
        blocked[z-17:z+18,x-17:x+18] |= (abs(side)<3.6)&(forward>=0)&(forward<=16)

    def draw(theme):
        folder,choices=palette[theme]
        return folder,str(rng.choice(choices))

    occupied=[]
    for i,j,x,z,_,_ in stops(zone):
        yaw=(i*31+j*72)%360
        a=np.deg2rad(yaw)
        c,s=cos(a),sin(a)
        def point(side,depth):
            return round(x+side*c+depth*s,2),round(z-side*s+depth*c,2)
        def scatter(theme,u,v,heading,scale):
            folder,name=draw(theme)
            if theme=="chips" and zone in ("chalkbank","sedge","fen","copper"):
                # A full fan under each working face gives way to isolated
                # fragments towards the carriage track. Keep the station's
                # original random sequence for every other placement.
                from .waygates import ground as surface
                r = hypot(u-x,v-z)
                band = int(r>4.6)+int(r>6.4)+int(r>8.4)
                variant = (round(u*100)+3*round(v*100))%4
                factor = (.31,.29,.28,.26)[band]
                place(rows,lambda a,b:surface(zone,a,b)-.012,"decor/"+zone+"-spalls",
                      f"fan-{band}-{variant}",u,v,heading,round(scale*factor,4))
                return
            place(rows,ground,folder,name,u,v,heading,round(scale,3))

        hand=(-1)**(i+j)
        # One stack of goods, a timber or stone pile and an irregular
        # crescent of young trees on the far side of the yard.
        sites=[('goods',hand*4.8,1.3,.88),('spoil',-hand*5.7,.4,.96),
               ('tree',hand*6.3,-6.1,1.06),('tree',-hand*8.6,-4.4,1.23),
               ('tree',hand*2.1,-12,1.44),('log',-hand*6.6,-8,.89)]
        for theme,side,depth,size in sites:
            group,name=draw(theme)
            path=f"obj/{group}/{name}.glb"
            for trial in range(4):
                u,v=point(side+rng.uniform(-.7,.7)*(1+trial),depth-rng.uniform(0,2)*trial)
                angle=round(yaw+rng.uniform(-28,28))
                scale=round(size*rng.uniform(.87,1.14),2)
                if track_distance(region,u,v)<8 or any(hypot(u-p,v-q)<4.4 for p,q in occupied):
                    continue
                if max(abs(ground(u+du,v+dv)-ground(u,v)) for du,dv in ((1,0),(0,1),(-1,0),(0,-1)))>.38:
                    continue
                if not reserve(walk,blocked,path,u,v,angle,scale,margin=margin):
                    continue
                place(rows,ground,group,name,u,v,angle,scale)
                occupied.append((u,v))
                break

        # Low bands of grass and chipped stone flank a clear working lane.
        for side in (-1,1):
            for k in range(rows_per_side):
                u,v=point(side*rng.uniform(3.5,7.8),k*(12.4/(rows_per_side-1))-4.3+rng.uniform(-.91,.91))
                if track_distance(region,u,v)<4.9:continue
                for offset,theme in enumerate(('brush','herbs','chips')):
                    p,q=round(u+.6*offset*c,2),round(v-.6*offset*s,2)
                    scatter(theme,p,q,round(rng.uniform(0,360)),rng.uniform(.76,1.39))
            for k in range(4):
                u,v=point(side*rng.uniform(1.23,2.8),3+2.1*k+rng.uniform(-.61,.61))
                scatter('chips',u,v,yaw+round(rng.uniform(-28,28)),rng.uniform(.7,1.14))


def yards(zone,x,z,tints):
    """Paint wheel wear, half-buried gravel and patches of green at the stops."""
    dust,rut,grass=tints
    rgb=np.zeros((*x.shape,3))
    opacity=np.zeros_like(x)
    for i,j,u,v,ax,az in stops(zone):
        if x[0,0]>u+34 or x[0,-1]<u-34 or z[0,0]>v+34 or z[-1,0]<v-34:
            continue
        local=(np.abs(x-u)<34)&(np.abs(z-v)<34)
        if not local.any():continue
        px,pz=x[local],z[local]
        dx,dz=px-u,pz-v
        length=hypot(ax-u,az-v)
        a,b=(ax-u)/length,(az-v)/length
        along=dx*a+dz*b
        transverse=dz*a-dx*b
        r=np.hypot(dx,dz)
        mottling=noise(px,pz,2.3,i*41+j*553)
        grit=noise(px,pz,.74,i*183+j*511)
        arcs=noise(px,pz,6.9,915)
        def ramp(y):
            w=np.clip(y,0,1)
            return w*w*(3-2*w)
        track=np.abs(transverse+.42*np.sin(.34*along)+.36*mottling)
        fade=ramp((length+1.5-along)/5)*ramp((along+3)/4)
        worn=ramp((8.4+3.4*arcs+1.4*mottling-r)/5.4)
        lane=fade*ramp((2.87+.72*mottling-track)/1.43)
        border=ramp((29-r)/13)
        green=border*ramp((arcs+.52*mottling+.21*grit-.5)*2.8)
        wheel=fade*np.exp(-((track-.96)/.36)**2)
        # Compose the individual glazes in premultiplied colour.
        colour,amount=rgb[local],opacity[local]
        def coat(tint,cover):
            colour[:]=colour*(1-cover[:,None])+tint*cover[:,None]
            amount[:]=amount*(1-cover)+cover
        coat(grass,.55*green)
        coat(rut,.48*border*ramp((.49-arcs-.24*mottling)*3))
        chips=grit[:,None]*27+mottling[:,None]*14-17
        coat(dust+chips,(.55+.32*grit)*np.maximum(worn,lane))
        coat(rut,wheel*(.47+.38*mottling))
        rgb[local],opacity[local]=colour,amount
    return rgb,opacity
