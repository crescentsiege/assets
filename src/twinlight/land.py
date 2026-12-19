"""Bellrest, Glasswater and the two circuit roads. All map coordinates are metres."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "package"
sys.path[:0] = [str(ROOT/"src/reach"), str(ROOT/"src"), str(ROOT/"tools")]
from transitions import D4, linear, overlay_cells, png16, srgb
from surfaces import dress


def curve(start, *legs):
    points = [start]
    for a,b,end in legs:
        first = points[-1]
        for t in np.linspace(0,1,81)[1:]:
            s = 1-t
            points.append(tuple(round(s**3*u + 3*t*s*s*v + 3*s*t*t*w + t**3*x)
                                for u,v,w,x in zip(first,a,b,end)))
    return points


OUTER = curve((256,130), ((333,120),(381,158),(393,230)),
              ((408,294),(374,351),(329,373)), ((274,400),(210,397),(177,373)),
              ((134,344),(105,286),(127,215)), ((143,159),(179,134),(256,130)))
INNER = curve((256,181), ((310,177),(334,220),(332,256)), ((331,293),(299,330),(250,330)),
              ((204,328),(181,302),(180,256)), ((177,212),(210,178),(256,181)))
RIDGE = curve((197,142), ((199,116),(215,95),(257,84)), ((297,91),(321,111),(322,141)))
SPOKES = [curve((256,130), ((249,147),(249,166),(256,181))), [(256,181),(256,330)],
          curve((256,330), ((260,351),(260,373),(255,391))), [(118,256),(396,256)]]
ROADS = [INNER,OUTER,RIDGE,*SPOKES]
LANES = [[(256,256),end] for end in [(279,237),(293,222),(224,239),(231,277),(278,279),
                                     (222,252),(295,258)]]


# The garden beds follow the radial lanes. Take the walk to Nara
# round the outside of the slate cottage and past the ladder.
SCOUT_LANE = [(256,256),(263,248),(270,243),(277,236),
              (277,228),(280,225),(285,224),(293,222)]


def roads(extra=0, *, planting=False):
    im = Image.new("L",(513,513))
    draw = ImageDraw.Draw(im)
    for path in ROADS+LANES:
        width = 5 if path in LANES else 9
        if not planting and path[-1] == SCOUT_LANE[-1]:
            path = SCOUT_LANE
        draw.line(path,255,max(1,width+extra*2),joint="curve")
    r = 16+extra
    draw.ellipse((256-r,256-r,256+r,256+r),255)
    return im


def smooth(v):
    t = np.clip(v,0,1)
    return t*t*(3-2*t)


def shore(x,z):
    return (np.hypot((x+10)/102,(z-248)/157)-1)*102 + 3*np.cos(z/16)+2*np.sin(z/6)


def ground(x,z):
    x,z = np.asarray(x),np.asarray(z)
    d = np.hypot(x-256,z-256)
    foothill = smooth((d-54)/64)
    folds = (2.1*np.cos((x+z)/33) + 1.7*np.sin((z-2*x)/48)
             + .44*np.cos((2*x+z)/12) + .18*np.sin(z/6)*np.cos(x/9))
    ridge = smooth((162-z+6*np.sin(x/28))/87)
    toe = np.minimum(np.minimum(x,z),np.minimum(512-x,512-z))
    h = 12 + foothill*(folds+ridge*15+4*smooth((90-toe)/36))
    bank = shore(x,z)
    base = 2 + 4*smooth((bank+9)/14) + (h-6)*smooth((bank-3)/42)
    # Crags and a wooded terrace rise beyond the last walk cell. Long
    # saddles on the south and east sides hold the roofs of the hill farms.
    along = x+z
    wall = 1.45*np.sin(along/21)+.95*np.cos(along/10)+.46*np.sin(along/3.4)
    flutes = np.sin(along/4.7+toe/9)+.51*np.sin(along/2.2-toe/6)
    ledge = smooth((56-toe)/(16+2.1*flutes+.7*wall))
    top = np.clip(49+4.6*wall+1.8*flutes,38,63.8)
    plateau = 25+8*ridge+2.4*wall
    # Flat shelves seat the hill farms above the walkable wood.
    farm = np.maximum.reduce([smooth((23-abs(x-a))/7) for a in (120,287,398)])
    farm *= smooth((z-458)/10)
    east = np.maximum.reduce([smooth((23-abs(z-a))/7) for a in (165,318)])
    farm = np.maximum(farm,east*smooth((x-458)/10))
    plateau += farm*(29-plateau)
    terrace = (1-ledge)*base+ledge*plateau
    hill = smooth((33-toe)/(26+4*flutes))*(1-farm*smooth((toe-16)/9))
    highland = terrace+hill*(top-terrace)
    # Across Glasswater, the western ridge breaks into the lake instead.
    bay = smooth((z-106)/43)*smooth((408-z)/43)*smooth((114-x)/24)
    nose = 24+5*np.cos(z/15)+3*np.sin(z/5)+1.2*np.cos(z/2)
    apron = smooth((nose-x)/11)
    rake = 2.2*np.cos(z/7+x/6)+1.7*np.sin(z/3)
    shelf = apron*(10+rake+11*smooth((22-x)/11))
    crest = 40+8.1*np.sin(z/23)+5.3*np.sin(z/9)+2.4*np.sin(z/3)
    cliff = smooth((nose*.44+9-x)/14)
    crag = base+shelf+cliff*(crest-2-shelf)
    skyline = 49+4.6*np.sin(along/14)+2.8*np.cos(along/6.4)+1.1*np.sin(along/2.8)
    return np.maximum(highland+bay*(crag-highland),skyline*smooth((12-toe)/12))


def water():
    # Glasswater runs into the western bank. Raised ground hides all four seams.
    lines = ['[[water]]','kind="pond"','rows=97','columns=27',
             'texture="environment/water/lake.ktx2"','centre=[52,4.8,252]',
             'radius=200','ceiling=4.81','ripple_limit=0.0005','vertices=[']
    for j,i in np.ndindex(97,27):
        lines.append(f'{{position=[{4*i},4.8,{444-4*j}],colour=3539992575,uv=[{i/3:.6f},{j/3:.6f}]}},')
    return "\n".join(lines+["]",""])


NAMES = ['meadow-grass','upland-grass','lake-sand','scree-rock','pale-road',
         'lake-grass','wet-mud','forest-floor','root-dirt','packed-dirt','slate-rock','snow-edge']


def crown_trail_distance(x,z):
    # Foot-worn earth narrows from the north crossing to the lip of
    # Split Crown's slate bowl. End before the encounter clearing.
    t = np.clip((130-z)/17,0,1)
    middle = 256+1.3*np.sin(4.5*t)*np.sin(np.pi*t)
    width = 2.45-1.15*t+.32*np.cos(z*1.1+x*.65)
    return np.maximum.reduce([abs(x-middle)-width,112.75-z,z-130])


def ram_trail_distance(x,z):
    # Leave the broad ridge road at the fork. Skirt the gravel,
    # then turn across the slope to the slate below the western rams.
    bends = [(197,140,2.3),(193,133,1.8),(191.55,129,1.4),
             (193.85,121,1.55),(194,118,1.45),(192,116,1.3),(183,113,1.1)]
    return trail_distance(x,z,bends)


def scout_trail_distance(x,z):
    # From Orin go through the gap between the last cottage and the
    # pennant. Stay east of the flowers, then join Nara's lane.
    bends = [(296,256,1.8),(297.55,251,1.3),(298,244,1.15),
             (297,238,1.3),(296.2,229,1.45),(293,222,1.25)]
    return trail_distance(x,z,bends)


def meadow_trail_distance(x,z):
    # Both hunts leave Nara by the same path. Round the awning post,
    # skirt the moth meadow and widen at the turn onto the inner loop.
    bends = [(293,222,1.3),(298.8,223.4,1.3),(304,222.4,1.12),
             (311,222,1.1),(319,224.8,1.35),(326,225,1.75),
             # Shell lesson crosses the loop. Slip south of the sedge,
             # then taper into the oxeyes before the Bellcap clearing.
             (334,227,1.48),(339,227.5,1.2),(346,225.65,1.32),
             (350,226,1.14),(355,228,1.08)]
    return trail_distance(x,z,bends)


def orchard_trail_distance(x,z):
    # South of the east road the loop bends back towards town. Leave
    # the verge by the fallen kerb, then wind between the pear trunks.
    bends = [(330,272,1.85),(329.5,278,1.58),(327.75,286,1.23),
             (328.4,292,1.16),(329.9,298,1.38),(329,305,1.28),
             (328.3,312,1.16),(330,315,1.24),(333.3,320,1.28),(335,323,1.08)]
    return trail_distance(x,z,bends)


def lamp_trail_distance(x,z):
    # Walk west from Nara between the cottage and the moth meadow.
    # Meet the north road opposite the lamp at the end of the wall.
    bends = [(292,222,1.45),(287,217,1.22),(279,215.35,1.12),
             (271,215,1.22),(265,212,1.34),(256,208,1.65)]
    return trail_distance(x,z,bends)


def west_trail_distance(x,z):
    # The blue pennant comes first from Bellrest. Offset the turn at
    # the tall lamp so the two hunts don't read as one through road.
    moths = [(210,256,1.55),(208.4,251,1.4),(208,248,1.16),
             (208.4,245,1.14),(207.8,243,1.0)]
    silk = [(206,256,1.52),(207.6,261,1.36),(208,265,1.18),
            (206.5,269,1.16),(205,270,1.0)]
    # Curve between the grasses at the dyer's stall and the
    # flower bed. Both trips from Sen pass Pella on the way south.
    market = [(224,239,1.36),(224,243,1.2),(225.3,247,1.23),
              (225.55,250.25,1.08),(224,252,1.26),(223,255,1.45)]
    return np.minimum.reduce([trail_distance(x,z,bends) for bends in (moths,silk,market)])


def trail_distance(x,z,bends):
    distance = np.inf
    for (a,b,r),(u,v,s) in zip(bends,bends[1:]):
        dx,dz = u-a,v-b
        t = np.clip(((x-a)*dx+(z-b)*dz)/(dx*dx+dz*dz),0,1)
        gap = np.hypot(x-a-t*dx,z-b-t*dz)
        distance = np.minimum(distance,gap-(r+t*(s-r)))
    return distance+.24*np.cos(z*1.13-x*.72)+.15*np.sin(x*1.6+z*.35)


def materials(x,z,h):
    bank = shore(x,z)
    margin = np.minimum.reduce([x,z,512-x,512-z])
    field = np.sin(x/31)+np.cos(z/21)+.43*np.sin((x+z)/9)+.16*np.cos((x-z)/4)
    soil = np.where(field>.62,1,0)
    # The fir wood has a root-streaked floor. The high ridge turns to slate
    # and snow, while damp grass and mud follow the western coves.
    grove = (z>316+13*field) | ((x>349+16*field) & (z<246))
    soil[grove & (field<.26)] = 7
    soil[grove & (field<-.98)] = 8
    soil[(margin < 54+field*5) | (h>24)] = 3
    soil[(z<136) & (h>19+field)] = 10
    soil[(z<85) & (h>33+field)] = 11
    soil[(bank<18+field*3)&(x>44)] = 5
    soil[(bank<6+field)&(x>42)] = 2
    soil[(bank<1+field)&(x>42)] = 6
    # Let grass reclaim irregular lengths of the broad shoulders, keeping
    # the main road and the village lanes continuous at the centre.
    route = np.asarray(roads())>0
    core = np.asarray(roads(-2))>0
    middle = np.asarray(roads(-1))>0
    fringe = np.sin(x/5+z/9)+np.cos(z/3-x/6)+.55*np.cos(z/1.9+x/1.5)
    soil[np.asarray(roads(4))>0] = 0
    soil[core | (middle & (fringe>-.68)) | (route & (fringe>.72))] = 4
    soil[crown_trail_distance(x,z)<=0] = 4
    soil[ram_trail_distance(x,z)<=0] = 4
    soil[scout_trail_distance(x,z)<=0] = 4
    soil[meadow_trail_distance(x,z)<=0] = 4
    soil[orchard_trail_distance(x,z)<=0] = 4
    soil[lamp_trail_distance(x,z)<=0] = 4
    soil[west_trail_distance(x,z)<=0] = 4
    packed = (np.hypot(x-256,z-256)<35) & (field+.5*fringe>.45)
    soil[packed & (soil!=4)] = 9
    assert set(np.unique(soil))==set(range(len(NAMES)))
    return soil,field


def distant_ground(cells, refs):
    """Average each painted quadrant in linear light, keeping the edge turns."""
    swatches = []
    for ref in refs:
        with Image.open((P/ref).with_suffix(".png")) as image:
            rgba = np.asarray(image.convert("RGBA"))
        alpha = rgba[...,3:]/255.
        paint = np.concatenate((linear(rgba[...,:3])*alpha,alpha),axis=2)
        swatches.append(paint.reshape(2,128,2,128,4).mean(axis=(1,3)).reshape(4,4))
    turns = np.asarray(swatches)[:,D4]
    base,layer,angle,turn = cells.transpose(2,0,1)
    ground = turns[base,angle,:,:3]
    mask = layer != 65535
    top = turns[layer[mask],turn[mask]]
    ground[mask] = top[...,:3] + (1-top[...,3:])*ground[mask]
    return ground.reshape(512,512,2,2,3).transpose(0,2,1,3,4).reshape(1024,1024,3)


def build():
    data = P/"terrain/data/twinlight"
    edges = P/"terrain/twinlight-edges"
    for folder in (data,edges):
        folder.mkdir(parents=True,exist_ok=True)
    z,x = np.mgrid[:513,:513]
    h = ground(x,z)
    Image.fromarray(np.uint16(np.rint(h*65535/64))).save(data/"height.png")
    # Haze starts gradually among the trees, well within the far clipping plane.
    base = (ROOT/"src/reach/reach.csenv").read_text()
    atmosphere = base.replace("start = 0.52",'mode = "exp2"\ndensity = 0.0053')
    assert atmosphere != base
    atmosphere = atmosphere.replace("#CCD4C8FF","#A9BFCAFF")
    (P/"environment/twinlight.csenv").write_text(atmosphere)
    names = NAMES
    soil,field = materials(x,z,h)
    refs = [f'terrain/reach-ground/{name}.ktx2' for name in names]
    mats = [np.array(Image.open((P/path).with_suffix('.png')).convert("RGB")) for path in refs]
    cells = overlay_cells(P,edges,names,mats,soil,refs)
    dress(P,edges,cells,mats,refs,names)
    used = {(P/ref).with_suffix('.png') for ref in refs}
    for prior in edges.glob('*.png'):
        if prior not in used:
            prior.unlink()
    png16(data/"cells.png", cells)
    ground_colour = distant_ground(cells,refs)
    # The distant sheet reaches past the prop draw distance. Paint strata,
    # light on exposed ribs and blue-green shade around the waterline.
    edge = np.minimum(np.minimum(x,z),np.minimum(512-x,512-z))
    wall = smooth((56-edge)/21)
    bank = shore(x,z)
    lake = smooth((-bank-5)/11)*smooth((40-x)/15)*smooth((h-4)/3)
    wall = np.maximum(wall,lake)
    band = .4*np.sin(h*1.8+x/7-z/8)+.6*np.cos(h*.83+field*.47)
    broken = np.sin((x+z)*.85+field)+np.sin(1.6*x-1.9*z)*.4
    dz,dx = np.gradient(h)
    rock = .11*band+.10*broken+.21*np.sin((x+z)/4+edge/7)+.19*np.cos((x+z)/12)
    ledge = smooth((h-13+2*field)/20)
    grey = [81,118,101]+ledge[...,None]*np.array([94,46,37])
    light = .96+rock+.19*np.tanh((dx+dz)*.4)
    cliffs = grey*np.clip(light,.44,1.4)[...,None]
    strata = .5+.5*np.cos(.95*h+np.sin(z/7)+np.sin(z/17))
    seams = .5+.5*np.sin(z/3+np.cos(h/3)+x*.37)
    exposed = np.clip(.62+.24*strata+.32*seams+.11*broken,.46,1.35)
    sandstone = np.array([176,150,116])*exposed[...,None]
    cliffs += lake[...,None]*(sandstone-cliffs)
    (P/"terrain/twinlight.terrain.toml").write_text(f'''samples_per_side=513
cell_size=1
origin=[0,0]
layer_blend="over"
tile_image="terrain/data/twinlight/cells.png"
tile_textures={json.dumps(refs)}
[height]
image="terrain/data/twinlight/height.png"
range=[0,64]
[colour_map]
image="terrain/data/twinlight/far.png"
patches_per_record=32
[light_map]
image="terrain/data/twinlight/wear.png"
texels_per_cell=4
used_texels=2
darkness=1.0
''' + water())
    # Preserve the existing scatter exclusion along the full road reserve.
    soil[np.asarray(roads())>0] = 4
    return soil, (ground_colour,wall,cliffs)


def paint_distance(distant, pixels):
    ground_colour,wall,cliffs = distant
    # The two active wear texels per metre line up with the tile quadrants.
    # Exclude the light map guard before adding the colour map inset (TER-021).
    wear = pixels[1:-1,1:-1]
    alpha = wear[...,3:]/255.
    lit = ground_colour*(1-alpha) + linear(wear[...,:3])*alpha
    field = Image.fromarray(srgb(lit)).resize((1020,1020),Image.Resampling.LANCZOS)
    field = np.pad(np.asarray(field),((1,1),(1,1),(0,0)),mode="edge")
    # Preserve the painted strata where the distant slopes rise above the paths.
    mask = Image.fromarray(np.uint8(255*wall)).resize((1022,1022),Image.Resampling.BICUBIC)
    rock = Image.fromarray(np.uint8(cliffs.clip(0,255))).resize(mask.size,Image.Resampling.BICUBIC)
    far = Image.composite(rock,Image.fromarray(field),mask)
    t = np.arange(1024)
    i = t//512*510+t%512
    Image.fromarray(np.asarray(far)[np.ix_(i,i)]).save(P/"terrain/data/twinlight/far.png")


def wash(objects, distant):
    # A common light map breaks up tile repetition and beds the canopies and eaves.
    shade = Image.new('L',(1026,1026))
    d = ImageDraw.Draw(shade)
    for obj in objects:
        if '/blocking/' not in obj['shape']:
            continue
        x,_,z = obj['position']
        tree = any(k in obj['shape'] for k in ('wood','forest','aspen','crown-elm'))
        post = obj['shape'].endswith('-post.glb') and '/twinlight/' in obj['shape']
        small = post or obj['shape'].endswith('/twinlight/anvil.glb')
        r = (2 if small else 6 if tree else 9)*obj['scale'][0]
        u,v = 2*x+.3*r,2*z+.2*r
        d.ellipse((u-r,v-.7*r,u+r,v+.7*r),130)
    shadow = np.asarray(shade.filter(ImageFilter.GaussianBlur(3)))
    rut = np.asarray(roads(-2).filter(ImageFilter.GaussianBlur(1.75)).resize((1026,1026)))/255.
    # Uneven drying across the valley, from long swathes of pale grass
    # down to the smaller patches of moss between the stones.
    rng = np.random.default_rng(43042)
    def patches(side):
        samples = rng.uniform(-1,1,(side,side)).astype(np.float32)
        field = Image.fromarray(samples).resize((1026,1026),Image.Resampling.BICUBIC)
        return np.asarray(field).clip(-1,1)

    grassland = .5+.27*patches(19)+.15*patches(53)+.08*patches(173)
    moss = .48*patches(46)+.46*patches(137)+.32*patches(316)
    pixels = np.empty((1026,1026,4),dtype=np.uint8)
    for j in range(0,1026,100):
        x,z = np.meshgrid((np.arange(1026)-.5)/2,(np.arange(j,min(j+100,1026))-.5)/2)
        grass = grassland[j:j+100].astype(float)
        grain = .5+.5*np.sin(5.5*x+7.3*z)*np.cos(11.3*x-1.2*z)
        road = rut[j:j+100]
        loam = .53*np.cos(.41*x+.71*z+np.sin(z/3))+.42*np.sin(.91*x-.33*z)+.27*np.cos(1.4*z+x)
        road = smooth((road+.14*loam-.03)*1.15)
        road = np.maximum(road,smooth((.85-crown_trail_distance(x,z)+.45*loam)/2.3))
        road = np.maximum(road,smooth((.85-ram_trail_distance(x,z)+.45*loam)/2.3))
        road = np.maximum(road,smooth((.85-scout_trail_distance(x,z)+.45*loam)/2.3))
        road = np.maximum(road,smooth((.85-meadow_trail_distance(x,z)+.45*loam)/2.3))
        road = np.maximum(road,smooth((.85-orchard_trail_distance(x,z)+.45*loam)/2.3))
        road = np.maximum(road,smooth((.85-lamp_trail_distance(x,z)+.45*loam)/2.3))
        road = np.maximum(road,smooth((.85-west_trail_distance(x,z)+.45*loam)/2.3))
        # Keep the road edges and their warmer wheel tracks in place.
        mottling = moss[j:j+100]+.16*loam
        overlay = .15+.26*grass+.09*grain+.17*np.abs(mottling)
        tint = np.stack((77+110*grass,114+55*grass,56+18*grass),-1)
        tint += smooth(-mottling*1.25)[...,None]*([35,76,60]-tint)
        tint += smooth(mottling*1.18)[...,None]*([181,150,78]-tint)
        trail = np.array([193,140,72])+(grain*23+loam*14)[...,None]
        tint += road[...,None]*(trail-tint)
        overlay += road*(.38+.13*grain-overlay)
        # Thin wash over the fitted setts keeps the stone joints visible.
        paved = np.hypot(x-256,z-256)<14.5
        flags = (1+.15*grain)[...,None]*[146,147,151]
        tint = np.where(paved[...,None],flags,tint)
        overlay = np.where(paved,.18+.11*grain,overlay)
        dark = shadow[j:j+100]/255.
        alpha = dark+overlay*(1-dark)
        col = (tint*(overlay*(1-dark))[...,None]+[27,30,47]*dark[...,None])/alpha[...,None]
        pixels[j:j+100] = np.uint8(np.dstack((col,alpha*255)).clip(0,255))
    paint_distance(distant,pixels)
    t = np.arange(2048)
    idx = t//4*2+t%4
    Image.fromarray(pixels[np.ix_(idx,idx)]).save(P/'terrain/data/twinlight/wear.png')
