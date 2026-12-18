"""Paint the Bellwater work clothes on their cut panels, in the fitted bind pose."""
import sys
import numpy as np
import workwear
from workwear import dress, fit
from pigments import sample, mix, mirror

HIDE = {"purse", "purse-flap", "herb-bag", "leather", "herb-strap", "soot-leather",
        "forge-apron", "gauntlet", "map-strap", "waist-belt"}
CLOTH = {"bodice", "sleeve", "skirt", "denim", "linen", "skirtside", "market-apron",
         "kerchief", "tabard", "split-sleeve", "velvet", "mantle", "sash", "sashfall", "bolt"}
STEEL = {"collar-steel", "helmet", "hammer-head", "shield-boss", "brass", "chain"}

def stroke(d, width):
    return np.exp(-(d / width)**2)

def awning_trim(rgb, mat, s, rest):
    # Repeat the canopy's pale piping and three gold points across the chest.
    # Use the same heights along the sleeves so the braid wraps the shoulder.
    x, y, _ = np.moveaxis(rest, -1, 0)
    shade = np.clip(rgb.mean(axis=-1)/106, .4, 1.38)
    shade = shade[...,None]
    cloth = np.array([32,103,165])*shade
    repeat = x/.12 if mat == 'bodice' else 4*s
    notch = np.abs((repeat+.5) % 1 - .5)
    point = 1.306 + .18*notch
    gold = np.minimum(1.388-y, y-point)
    cloth = mix(cloth, (15,47,73), np.clip((gold+.017)*140, 0, 1))
    cloth = mix(cloth, np.array([255,193,68])*shade, np.clip(gold*140+.5, 0, 1))
    cloth = mix(cloth, (120,221,241), stroke(y-1.414,.012))
    cuff = 1.06 if mat == 'sleeve' else 1.008
    return mix(cloth, np.array([247,179,68])*shade, stroke(y-cuff,.011))


def paint(person, body, p, s, t, rest, xyz, n):
    rgb = workwear.paint(person, body, p, s, t, rest, xyz, n)
    mat = p.material
    x, y, z = np.moveaxis(rest, -1, 0)
    if mat in STEEL or mat == "shield":
        # A warm grazing edge next to a cool reflected sky band.
        ridge = n[..., 0] * .71 + n[..., 1] * .48 + n[..., 2] * .29
        rgb = mix(rgb, (174, 194, 197), .31 * stroke(ridge-.45,.16))
        score = stroke((s + .21*t + .02*np.sin(9*t)) % .29 - .12, .007)
        return mix(rgb, (239,203,143), score * (.28+.34*stroke(t-.32,.19)))
    if mat == "chart":
        border = stroke(t-.14,.012) + stroke(t-.86,.012)
        contour = stroke((s+.11*np.cos(9*t)+.033*np.sin(24*t)) % .26-.10,.009)
        return mix(rgb, (77,80,66), .56*border + .41*contour)
    if mat not in CLOTH and mat not in HIDE:
        return rgb

    leather = mat in HIDE
    # Map a large piece of the original painted study onto each cut. Preserve
    # the resident's dye, using the study's brush value and warm/cool breaks.
    swatch = "boot" if leather else "velvet" if mat in {"velvet","tabard"} else "quilt"
    u = .09+.82*mirror(s + .065*np.sin(4.8*t))
    v = .10+.78*mirror(1-t+.12*s)
    pigment = sample(swatch,u,v)
    value = pigment.mean(-1)
    relief = np.clip((value-(62 if swatch=="velvet" else 83))/110, -.48,.68)
    rgb *= (1 + relief*(.57 if leather else .64))[...,None]
    # Fan pinches from the apron ties, broad compression at the bent elbow,
    # and long hanging folds below the belt. Paired strokes model both flanks.
    tucked = mat in {"sleeve","split-sleeve","gauntlet","sash","kerchief"}
    across = t if tucked else s
    along = s if tucked else t
    shade = np.zeros_like(s)
    for origin, tip, width in ((.08,.28,.035),(.32,.46,.041),(.69,.55,.049),(.95,.82,.029)):
        line = tip + (origin-tip)*along**1.45 + .046*np.sin(4*along+origin*5)
        strength = np.sin(np.pi*(.12+.74*along)) * (.77 if leather else 1.)
        crease = across-line
        shade += strength * (.26*stroke(crease+width*1.26,width*1.6)-.37*stroke(crease,width*.69))
    rgb *= (1+shade)[...,None]
    edge = np.minimum(t,1-t)
    fray = np.clip(1-edge/.19,0,1)*(.46+.26*np.sin(34*s+3*t)+.18*np.sin(81*s))
    rgb = mix(rgb,(193,152,105) if leather else (213,193,151),.44*fray)
    if leather:
        # Burnished edges, awl holes and irregular swept scuffs in the work area.
        seam = stroke(np.minimum(s,1-s)-.058,.012)
        thread = seam*np.maximum(0,np.cos(36*np.pi*t-.7))
        rgb = mix(rgb,(49,32,29),.74*seam)
        rgb = mix(rgb,(219,177,120),.93*thread)
        for a,b in ((.24,.28),(.71,.35),(.28,.61),(.55,.23)):
            slash = stroke(t-b-.34*(s-a),.008)*stroke(s-a,.087)
            rgb = mix(rgb,(201,152,101),.61*slash)
        if mat=="forge-apron":
            soot=stroke(x-.028,.10)*stroke(y-.82,.16)
            rgb=mix(rgb,(47,42,38),.52*soot)
    else:
        # Woven selvage and hand-worked running stitches around the finished hem.
        border=stroke(t-.095,.028)
        braid=stroke(t-.096-.023*np.cos(s*16*np.pi),.009)
        rgb=mix(rgb,np.array(person.cloth)*.43,.79*border)
        rgb=mix(rgb,person.trim,.89*braid+.51*stroke(t-.137,.009))
    if mat in {'bodice', 'sleeve'} and person == workwear.residents.RESIDENTS['quest-giver']:
        return awning_trim(rgb, mat, s, rest)
    return rgb

if __name__ == "__main__":
    workwear.residents.build(sys.argv[1],sys.modules[__name__])
