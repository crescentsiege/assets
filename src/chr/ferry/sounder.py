"""Vent the Sounder coat over the seat and bind it with a measuring tape."""
from dataclasses import replace
from math import pi

import numpy as np
from finish import edge, mix
from build_fits import foundation, shell, skirt_panel, textile
from kits import Kit

KIT=Kit("Sounder's set","field",False,(49,63,102),(108,142,154),(170,189,193),(68,74,84))

def cut(body,kit):
    upper,lower=foundation(body)
    chest,*sleeves=upper
    skirt=lower[-1]
    upper.append(shell(chest,.78,.98,.020,'lining'))
    for sleeve in sleeves:
        upper.append(shell(sleeve,.12,.35,.012,'lining'))
    for p in lower:
        p.finish='leather'
    # Two side vents separate front and rear tails at the hip.
    for start in (-pi/2,pi/2):
        tail=skirt_panel(skirt,start+.045,start+pi-.045,.173,'coat')
        xyz=tail.xyz.copy()
        # Keep the top edge under the belt. Allow extra depth across the
        # buttocks before relaxing the panels back toward the thighs.
        ease=np.clip((.971-tail.rest[...,1])/.093,0,1)
        ease*=np.clip((tail.rest[...,1]-.548)/.238,0,1)
        xyz[...,0]*=1+.065*ease
        xyz[...,2]*=1+.18*ease
        xyz[...,2]+=np.sign(xyz[...,2])*(.023 if start>0 else .014)*ease
        fitted=replace(tail,xyz=xyz)
        fitted.finish=tail.finish
        upper.append(fitted)
    lower.append(shell(skirt,.64,.98,.029,'belt'))
    return {'upper':upper,'lower':lower}

def paint(kit,body,p,s,t,rest,xyz,normal):
    colour=textile(kit,body,p,s,t,rest,xyz,normal)
    x,y,z=np.moveaxis(rest,-1,0)
    silver=np.array((203,215,202))
    throat=np.array((36,47,73))
    if p.material=='bodice' and p.finish=='cloth':
        # Three bone toggles fasten the gauging coat below its crescent.
        front=np.clip(z*22,0,1)
        for h in (1.064,1.136,1.208):
            tab=np.clip((.064-abs(x))*125,0,1)
            colour=mix(colour,throat,front*tab*edge(y-h,.016))
            colour=mix(colour,silver,front*tab*edge(y-h-.004,.006))
            button=np.hypot(x+.039,y-h-.004)
            colour=mix(colour,silver,front*edge(button,.014))
    if p.finish=='coat':
        # On both tails a narrow silver border turns through the side vents.
        rail=abs(s-.5)
        binding=edge(rail-.468,.009)+edge(t-.106,.016)
        colour=mix(colour,np.array((117,166,176)),.92*binding)
        # Leave the embroidered gauge clear of the new stripe.
        dark=edge(t-.84,.15)*np.clip((s-.27)*17,0,1)
        colour*=1-.24*dark[...,None]
    if p.finish=='belt':
        strap=edge(t-.72,.045)+edge(t-.22,.05)
        colour=mix(colour,silver,.54*strap)
        keep=edge(abs(s-.5)-.043,.005)+np.clip((.044-abs(s-.5))/.009,0,1)*edge(abs(t-.47)-.29,.056)
        colour=mix(colour,silver,keep)
    return colour
