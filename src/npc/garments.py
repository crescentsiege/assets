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


def market_cloth(rgb, mat, rest):
    # Follow the stall's cream and gold zigzag. Keep the creases and
    # woven texture from the original cloth through each colour change.
    x, y, z = np.moveaxis(rest, -1, 0)
    scarf = mat == 'kerchief'
    value = rgb.mean(axis=-1)/(88 if scarf else 129)
    value = np.clip(value, .45, 1.34)[...,None]
    indigo = np.array([66,49,128])*value
    cream = np.array([255,237,185])*value
    gold = np.array([253,170,53])*value
    if scarf:
        # Match across the seam at the back of the knot.
        phase = np.arctan2(x,z+.014)*6/np.pi
        line = 1.761 + .045*np.abs((phase+.5)%1-.5)
        width = .012
    else:
        line = .674 + .142*np.abs((x/.134+.5)%1-.5)
        width = .026
        # A crescent on the bib, above the belt.
        radius = np.hypot(x,y-1.203)
        cut = np.hypot(x-.017,y-1.232)
        crescent = np.minimum(.059-radius,cut-.055)
        indigo = mix(indigo, cream, np.clip(crescent*240+.5,0,1))
        indigo = mix(indigo, gold, stroke(y-1.28,.009))
    seam = (y-line)/width
    braid = mix(gold, cream, np.clip(seam*4+.5,0,1))
    return mix(indigo, braid, np.clip((1-abs(seam))*4+.5,0,1))


def forge_colours(rgb, mat, rest):
    # Carry the red forge cloth and its gold diamonds onto both sleeves.
    # The apron stays leather below the belt, including the soot and wear.
    x, y, _ = np.moveaxis(rest, -1, 0)
    light = np.clip(rgb.mean(-1)/83, .55, 1.31)[..., None]
    red = np.array([178, 53, 30])*light
    brass = np.array([254, 177, 57])*(.56+.44*light)
    if mat == 'sleeve':
        diamond = np.abs(y-1.263) + .93*np.abs(np.abs(x)-.259)
        red = mix(red, brass, np.clip((.072-diamond)*170, 0, 1))
        red = mix(red, (53, 31, 35), np.clip((.043-diamond)*170, 0, 1))
        return mix(red, brass, stroke(y-1.14, .014))

    bib = mix(red, brass, stroke(y-1.103, .012) + stroke(y-1.368, .01))
    # Anvil on the bib. Taper the horn, leave the heel square and
    # flare the foot out from a narrow waist.
    top = np.minimum.reduce((1.324-y, y-1.265, .083-x, x+.049))
    horn = np.minimum.reduce((1.302-y, y-1.241+.71*(x+.026), x+.102, -.028-x))
    waist = np.minimum(.026+np.maximum(0, y-1.222)*.94 - np.abs(x-.012), y-1.191)
    waist = np.minimum(waist, 1.27-y)
    foot = np.minimum(.067-.95*np.clip(y-1.167, 0, .043)-np.abs(x-.012), y-1.151)
    mark = np.maximum.reduce((top, horn, waist, np.minimum(foot, 1.205-y)))
    bib = mix(bib, (48, 30, 30), np.clip((mark+.012)*185, 0, 1))
    enamel = mix(brass, (255, 242, 177), stroke(y-1.31, .013))
    bib = mix(bib, enamel, np.clip(mark*185+.5, 0, 1))
    return mix(rgb, bib, np.clip((y-1.08)*135, 0, 1))


def field_linen(rgb, mat, rest, s):
    # Use the cottage's turquoise plaster and the warm colours of
    # the rolled dressing. Preserve the painted folds through the dye.
    x, y, z = np.moveaxis(rest, -1, 0)
    light = np.clip(rgb.mean(-1)/112, .50, 1.25)[..., None]
    teal = np.array([17, 138, 143])*light
    shade = np.array([9, 65, 76])*light
    cream = np.array([255, 240, 196])*(.54 + .46*light)
    gold = np.array([236, 158, 61])*(.45 + .55*light)
    if mat == 'split-sleeve':
        # Overlapping turns of linen. One turn per circuit of the cuff.
        turn = (s + (y-.93)/.046) % 1
        wrap = mix(cream, gold, .35*stroke(turn-.27,.20))
        wrap = mix(wrap, shade, .69*stroke(turn-.11,.065))
        return mix(wrap, teal, np.clip((y-1.069)*110, 0, 1))
    if mat == 'sleeve':
        hem = y - 1.213 + .53*(np.abs(x)-.29)
        cloth = mix(teal, shade, np.clip((.049-abs(hem))*170, 0, 1))
        return mix(cloth, cream, stroke(hem,.022))

    # A broad linen collar, finished with a small brass clasp.
    line = y - 1.243 - .72*np.abs(x)
    collar = mix(teal, shade, np.clip((line+.028)*150, 0, 1))
    collar = mix(collar, gold, stroke(line+.008,.009))
    collar = mix(collar, cream, np.clip((line-.008)*140, 0, 1))
    collar = mix(collar, teal, np.clip((line-.090)*140, 0, 1))
    clasp = np.hypot(x, y-1.261)
    collar = mix(collar, shade, np.clip((.041-clasp)*220, 0, 1))
    collar = mix(collar, gold, np.clip((.034-clasp)*220, 0, 1))
    return mix(collar, cream, stroke(clasp-.014,.006))


def inn_colours(rgb, mat, rest):
    # The plum banners at the storage counter have a narrow gold border.
    x, y, z = np.moveaxis(rest, -1, 0)
    value = np.clip(rgb.mean(-1)/61, .44, 1.37)[...,None]
    plum = np.array([122, 34, 81])*value
    velvet = np.array([71, 24, 65])*value
    gold = np.array([255, 184, 67])*(.68 + .32*value)
    if mat == 'velvet':
        band = mix(velvet, gold, stroke(y-1.722,.009))
        return mix(band, .75*plum, np.clip((y-1.734)*140, 0, 1))
    if mat == 'sleeve':
        edge = y - 1.271 + .31*(np.abs(x)-.24)
        panel = mix(velvet, plum, np.clip((edge+.09)*140, 0, 1))
        return mix(panel, gold, stroke(edge+.082,.018))

    # A key with a hollow bow, a raised stop and two square teeth,
    # just like the sign over the door. Keep the skirt edges in gold.
    u, v = x, y-1.292
    bow = .013 - np.abs(np.hypot(u+.061, v)-.035)
    stem = np.minimum.reduce((u+.03, .101-u, .013-np.abs(v)))
    stop = np.minimum(.010-np.abs(u+.001), .024-np.abs(v))
    teeth = np.minimum.reduce((.010-np.minimum(np.abs(u-.056), np.abs(u-.091)),
                               .001-v, .045+v))
    key = np.maximum.reduce((bow, stem, stop, teeth))
    hem = np.minimum(y-.363, .154-abs(x))
    cloth = mix(plum, gold, stroke(hem,.012))
    cloth = mix(cloth, velvet, np.clip((y-1.204)*150, 0, 1))
    cloth = mix(cloth, gold, stroke(y-1.192,.011))
    shine = mix(gold, (255, 244, 189), stroke(v-.009,.006))
    return mix(cloth, shine, np.clip(key*220+.5, 0, 1))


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
    if mat in {'forge-apron', 'sleeve'} and person == workwear.residents.RESIDENTS['smith']:
        return forge_colours(rgb, mat, rest)
    if mat == "bolt":
        # Indigo cloth, cream chevrons and a pair of gold bindings.
        light = np.clip(rgb.mean(-1)/139, .52, 1.32)[...,None]
        silk = np.array([85, 60, 170])*light
        line = t - .42 - .33*np.abs((s*4+.5)%1-.5)
        silk = mix(silk, (255, 239, 204), np.clip((.074-np.abs(line))*72, 0, 1))
        return mix(silk, (249, 177, 62), np.clip((.059-np.abs(edge-.13))*84, 0, 1))
    if mat in {'bodice', 'sleeve', 'split-sleeve'} and person == workwear.residents.RESIDENTS['healer']:
        return field_linen(rgb, mat, rest, s)
    if mat in {'tabard', 'sleeve', 'velvet'} and person == workwear.residents.RESIDENTS['banker']:
        return inn_colours(rgb, mat, rest)
    if mat in {'market-apron', 'kerchief'}:
        return market_cloth(rgb, mat, rest)
    return rgb

if __name__ == "__main__":
    workwear.residents.build(sys.argv[1],sys.modules[__name__])
