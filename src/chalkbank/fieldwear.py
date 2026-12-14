"""Headwear, trade colours and portrait details for the eight field workers."""
from math import sin, cos
import numpy as np
from sculpt import fixed

# Hair, cloth and contrast thread. Keep the work station colours legible
# beside the face when the player opens a conversation.
TRADES = {
    "cut-reader":   ((212,195,153), (48,73,96),   (242,218,164)),
    "kiln-hand":    ((54,32,25),    (169,52,31),  (251,194,105)),
    "reedwright":   ((72,45,39),    (176,134,71), (57,106,76)),
    "lamp-nurse":   ((205,189,157), (213,208,168),(59,117,111)),
    "ore-measurer": ((147,68,34),   (28,104,102), (222,134,67)),
    "pump-fitter":  ((214,187,136), (54,83,82),   (210,129,58)),
    "wire-reader":  ((43,39,48),    (177,141,81), (60,109,127)),
    "outlet-smith": ((45,36,31),    (69,57,59),   (235,176,86)),
}


def headwear(w, slug):
    w.slot = "hair"
    hair = w.slots["hair"]
    def crown(rows, mat="field-cap", detail=3.6, warp=None):
        w.loft(rows, 18, mat, fixed(11), deform=warp, detail=detail)

    def band(y, rx, rz, height=.033, mat="tape"):
        crown([(y,0,-.009,rx,rz),(y+height,0,-.009,rx*.98,rz*.99)],mat,2.6)

    if slug == "cut-reader":
        # Turned up on one side so the reader can sight past the brim.
        def brim(a, v, point):
            x,y,z = point
            return x, y+.064*sin(a)*v, z
        crown([(1.718,0,.013,.209,.203),(1.74,0,.009,.194,.193),
               (1.765,0,-.005,.126,.128),(1.865,-.026,-.021,.117,.113),
               (1.882,-.043,-.029,.079,.095)],warp=brim)
        band(1.77,.144,.148)
    elif slug == "kiln-hand":
        # A fire-red folded head cloth tucked between the horns.
        hair.clear()
        crown([(1.701,0,-.006,.119,.141),(1.772,0,-.011,.14,.159),
               (1.825,.007,-.024,.098,.128),(1.89,.045,-.059,.047,.061)])
        band(1.706,.128,.155,.024)
    elif slug == "reedwright":
        hair[:] = [p for p in hair if p.material != "kerchief"]
        crown([(1.722,0,0,.192,.178),(1.756,0,.004,.22,.199),
               (1.784,0,-.01,.153,.145),(1.816,.007,-.02,.113,.115),
               (1.837,0,-.02,.068,.092)],"rushes")
        band(1.722,.201,.189,.023)
    elif slug == "lamp-nurse":
        # A pale folded linen coif with a dark temple band.
        crown([(1.701,0,-.022,.124,.147),(1.815,0,-.036,.163,.151),
               (1.90,0,-.069,.144,.132),(1.928,0,-.105,.068,.071)])
        band(1.702,.137,.151,.043)
    elif slug == "ore-measurer":
        crown([(1.721,0,-.006,.126,.134),(1.768,0,-.012,.134,.152),
               (1.85,.053,-.03,.175,.146),(1.897,.075,-.063,.098,.095)])
        band(1.733,.141,.157)
        # A long folded tail drops behind the left ear.
        w.tube([(.086,1.84,-.054,.049,.048),(.153,1.745,-.081,.055,.044),
                (.142,1.556,-.097,.039,.047),(.172,1.446,-.085,.061,.025)],
               10,"field-cap",fixed(11),detail=3.6)
    elif slug == "pump-fitter":
        # Inspection lenses rest on the brow, above the eyes.
        band(1.702,.13,.149,.047,"field-cap")
        for side in (-1,1):
            x=.051*side
            for mat,z,r in (("rim",.145,.046),("glass",.163,.035)):
                w.tube([(x,1.754,z-.035,r,r),(x,1.754,z,r,r)],
                       12,mat,fixed(11),detail=3.5,limit=2)
    elif slug == "outlet-smith":
        # Long swept crest and a pair of narrow horn cuffs at the roots.
        for sign in (-1,1):
            w.tube([(.108*sign,1.75,-.047,.054,.054),(.132*sign,1.775,-.062,.048,.047)],
                   12,"rim",fixed(11),detail=3.2,limit=2)
        for y,z in [(1.768,.048),(1.794,-.012),(1.777,-.077)]:
            w.tube([(0,y,z,.053,.067),(.009,y+.065,z-.027,.037,.044),
                    (.02,y+.104,z-.112,.003,.003)],10,"crest",fixed(11),detail=2.6,limit=2)
    elif slug == "wire-reader":
        band(1.758,.194,.192,.022)
    w.slot = "upper"
    if slug in ("cut-reader","ore-measurer","kiln-hand","pump-fitter"):
        # Separate collars for open-air work. A scalloped edge drops to
        # the sternum, with the upper ring tucked inside the neckline.
        # Run the apron harness and map sling underneath the shoulder
        # wrap. Continue them in the tunic weave below the braid.
        w.slots["upper"][:] = [p for p in w.slots["upper"]
                               if p.material not in {"map-strap", "soot-leather"}]
        collar = {
            "cut-reader": (.227, .162, 1.31, .061),
            "ore-measurer": (.273, .19, 1.221, .105),
            "kiln-hand": (.233, .198, 1.313, .03),
            "pump-fitter": (.218, .194, 1.348, .097),
        }
        radius,depth,hem,drop=collar[slug]
        def fall(a,v,pos):
            x,y,z=pos
            return x,y-v*drop*max(0,cos(a))**3+.012*v*sin(5*a),z
        w.loft([(hem,0,.011,radius,depth),(1.392,0,.011,radius*.93,depth*.91),
                (1.462,0,.006,.112,.124),(1.487,0,.006,.059,.069)],
               18,"shoulder-wrap",fixed(9),deform=fall,detail=3.6)


def dye(slug, material, rgb, s, t, rest, n):
    _, base, trim = TRADES[slug]
    x,y,z = np.moveaxis(rest,-1,0)
    edge = np.minimum(t, 1-t)
    if material=="crest":
        return np.array((135,73,49))*(.68+.56*t+.19*n[...,2])[...,None]
    if material in ("shoulder-wrap","canvas","storm-yoke","slag-collar"):
        # Doubled braid along the scalloped edge and vertical pressed folds.
        tone=base if material=="shoulder-wrap" else {
            "canvas":(57,110,106),"storm-yoke":(124,163,156),"slag-collar":(116,60,42)
        }[material]
        value=.88+.15*n[...,1]+.14*n[...,2]+.09*np.cos(38*s+4*t)+.042*np.cos(73*s-3*t)
        thread = trim if material=="shoulder-wrap" else (220,190,135)
        stripe=np.exp(-((t-.118)/.045)**2)+.78*np.exp(-((t-.24)/.022)**2)
        stitch=np.exp(-((t-.42-.068*np.cos(65*s))/.034)**2)
        k=np.clip(stripe+.7*stitch,0,1)[...,None]
        dye=np.asarray(tone)*(1-k)+np.asarray(thread)*k
        return dye*value[...,None]
    if material in ("forge-apron","market-apron","bodice","sleeve","forge-coat"):
        colour={
            "cut-reader":(49,66,107), "kiln-hand":(157,72,44), "reedwright":(73,108,73),
            "lamp-nurse":(60,96,89), "ore-measurer":(44,115,103), "pump-fitter":(43,79,86),
            "wire-reader":(43,69,74), "outlet-smith":(63,76,104)
        }[slug]
        # Keep the painted wear in the dyes. Put the coloured weave
        # around both sides so it stays legible while the worker turns.
        factor=np.clip(rgb.mean(axis=-1)/108,.43,1.39)
        cen=.81 if material=="sleeve" else .27
        braid=np.clip(np.exp(-((t-cen)/.053)**2)+.74*np.exp(-((t-cen+.096)/.022)**2),0,1)
        dye=np.asarray(colour)*(1-braid[...,None])+np.array(trim)*braid[...,None]
        cloth=.27*rgb+.73*dye*factor[...,None]
        if ((slug in ("cut-reader","ore-measurer") and material=="bodice") or
                (slug in ("kiln-hand","pump-fitter") and material=="forge-apron")):
            # Keep the markings on the curved surface at every distance.
            # Two chalk bars distinguish the wharf and kiln, three copper
            # loops the measuring and pump crews.
            chalk=slug in ("cut-reader","kiln-hand")
            survey=material=="bodice"
            d=abs(x+.67*(y-1.18)) if survey else abs(abs(x)-.108)
            stitch=np.exp(-((d-.016)/.004)**2)*(np.cos(160*y)>.04)
            strap=np.array((92,54,35))+stitch[...,None]*np.array((102,95,70))
            belt=np.clip((.027-d)/.007,0,1)*(z>.03)
            cloth+=belt[...,None]*(strap*factor[...,None]-cloth)
            if chalk:
                mark=(abs(x+.072)<.045)&(np.minimum(abs(y-1.10),abs(y-1.154))<.013)
                thread=(239,213,150)
            else:
                u=np.abs(np.abs(x)-.064)
                mark=(np.minimum(u,abs(x))<.013)&(abs(y-1.067)<.044)
                thread=(221,146,77)
            cloth+=((z>.065)&mark)[...,None]*(np.array(thread)*factor[...,None]-cloth)
        return cloth
    if material in ("field-cap", "rushes", "tape", "rim", "glass", "reed-hat"):
        value = .83+.15*n[...,1]+.13*n[...,2]-.17*np.exp(-((edge-.06)/.041)**2)
        if material in ("rim","glass"):
            col = (203,139,68) if material=="rim" else (42,103,122)
            value += .64*np.exp(-((s-.34)/.12)**2)
        elif material in ("rushes","reed-hat"):
            col = base
            value += .09*np.cos(148*s)+.06*np.cos(91*t)
        else:
            col = trim if material=="tape" else base
            value += .085*np.sin(31*s+6*t)+.045*np.cos(13*s-5*t)
        return np.asarray(col)*value[...,None]
    if material in ("face","ear","neck"):
        if slug=="outlet-smith":
            # A charcoal mask, pale chin and two ochre cheek streaks.
            blaze=np.exp(-((abs(x)-.078)/.022)**2-((y-1.625)/.039)**2)
            light=np.clip(.68+.39*np.exp(-((y-1.663)/.036)**2)+np.maximum(1.603-y,0)*4,.68,1.1)
            return rgb*light[...,None]+np.array(trim)*(.33*blaze)[...,None]
        if slug=="pump-fitter":
            return (.87*rgb+np.array((37,41,42)))*(1-.21*np.exp(-((y-1.665)/.014)**2))[...,None]
        if slug=="kiln-hand":
            return rgb*(.87+.10*np.sin(x*61)*np.cos(y*49))[...,None]
    return rgb
