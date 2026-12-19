"""Fitted limestone in Bellrest and islands of clover along the circuit roads."""
import numpy as np
from PIL import Image, ImageDraw
from emblems import bound_reeds, star, waxwing
from meadow import clover_tile
from transitions import MOTIFS, orientations, weights


# The red pennants start across the square from Lio. The blue ones
# pick up the west road after the turn at the tower.
INLAYS = {
    "star": [(260,249), (262,248), (264,247)],
    "moth": [(254,251), (251,253), (248,254), (245,254)],
}


def inlay(patch, mark, *, blue="#15599c"):
    """Cut a brass fillet around a coloured field set into the limestone."""
    red = mark == "star"
    face = Image.new("RGB",(256,256),"#bd301d" if red else blue)
    (star if red else waxwing)(ImageDraw.Draw(face))
    # The long points run northeast. The moth flies west.
    if red:
        face = face.rotate(-45,Image.Resampling.BICUBIC,fillcolor=face.getpixel((0,0)))
    else:
        face = face.transpose(Image.Transpose.ROTATE_90)

    v,u = np.mgrid[:256,:256] - 127.5
    a,b = np.abs(u),np.abs(v)
    # Clip the corners and reuse the grain and joints of the surrounding
    # stones. Keep the inner edge bright where the brass meets the glaze.
    tone = patch.astype(float).mean(axis=2)-156
    inset = 119-np.maximum.reduce([a,b,(a+b+39)*.5])+tone*.014
    paint = np.array(face,dtype=float)
    for depth,colour in [(17,[72,42,31]),(14,[251,198,89]),(7,[147,78,34]),(4,[48,37,38])]:
        paint[inset<depth] = colour
    bevel = np.where(v+u<0,20,-24)*((inset>=7)&(inset<10))
    wear = np.clip((-tone-33)/88,0,.68)
    value = paint + (.66*tone+bevel)[...,None]
    value += (patch-value)*wear[...,None]
    return np.where((inset>0)[...,None],np.uint8(value.clip(0,255)),patch)


def reed_stone(road):
    """A green roundel bedded in the earth, reed heads pointing north."""
    face = Image.new("RGB", (512, 512), "#11552e")
    brush = ImageDraw.Draw(face)
    bound_reeds(brush)
    for side in (-1, 1):
        brush.polygon([(256, 49), (256+side*91, 99), (256, 75)], "#ffdb79")
    return round_stone(road, face)


def lantern_stone(road):
    """The gold star on the skipper lantern, with its long point south."""
    face = Image.new("RGB", (512, 512), "#103660")
    brush = ImageDraw.Draw(face)
    # The larger lower facet catches the light from the west road.
    for side in (-1, 1):
        x = 256 + 64*side
        tip = 256 + 194*side
        brush.polygon([(256,64), (x,183), (tip,232), (x,291), (256,451)], "#ffbb25")
        brush.polygon([(256,64), (256,232), (x,183)], "#ffed71")
        brush.polygon([(x,183), (256,232), (tip,232)], "#fff3a3")
        brush.polygon([(256,232), (x,291), (256,451)], "#ffe04d")
    brush.polygon([(256,143), (298,232), (256,342), (214,232)], "#fffadb")
    return round_stone(road, face)


def round_stone(road, face):
    rgb = np.asarray(face.resize((256, 256), Image.Resampling.LANCZOS), float)
    v, u = np.mgrid[:256, :256] - 127.5
    grain = road.mean(axis=2) - 141
    radius = np.hypot(u, v) + .039*grain
    for start, colour in [(99, [57, 36, 29]), (103, [242, 186, 79]),
                          (109, [155, 101, 42]), (113, [66, 44, 31])]:
        rgb[radius > start] = colour
    bevel = np.where(u+v < 0, 43, -41)*((radius > 103) & (radius < 107))
    stone = np.clip(rgb+(.61*grain+bevel)[..., None], 0, 255)
    earth = np.clip((radius-114)/5, 0, 1)[..., None]
    return np.uint8(np.rint(stone+(road-stone)*earth))


def setts():
    # A four metre repeat in sixteen TER-020 tiles. The joints curve through
    # tile boundaries and alternate courses run past each other's ends.
    y,x = np.mgrid[:1024,:1024].astype(float) / 256
    a,b = x*np.pi/2,y*np.pi/2
    rng = np.random.default_rng(43042)
    grain = rng.normal(0,5,x.shape)
    chips = .005*np.sin(31*a+17*b)+.003*np.cos(53*b-61*a)+grain*.00048
    v = (y+.011*np.cos(4*a+b)+chips)*3
    row = np.floor(v).astype(int)%12
    offset = np.arange(12)*.5+rng.uniform(-.13,.13,12)
    u = (x+.009*np.sin(5*b-a)+chips)*2+offset[row]
    col = np.floor(u).astype(int)%8
    fu,fv = u%1,v%1
    dx = np.minimum(fu,1-fu)/2
    dy = np.minimum(fv,1-fv)/3
    edge = np.minimum(np.minimum(dx,dy), (dx+dy-.019)*.71)
    joint = np.clip((.016-edge)/.01,0,1)
    relief = np.clip((.03-edge)/.019,0,1) * np.where(fv<.5,14,-17)
    minerals = np.sin(8*a+17*b)+np.sin(21*a-12*b)+np.cos(14*a+18*b)
    face = rng.uniform(-15,17,(12,8))[row,col]+relief+grain+2*minerals
    warm = rng.uniform(-11,13,(12,8))[row,col]
    base = np.stack((159+warm,157+warm*.4,153-warm*.7),axis=-1)+face[...,None]
    mortar = np.array([63,58,54])+grain[...,None]
    return np.uint8(np.clip(base+(mortar-base)*joint[...,None],0,255))


def paving_edges(package, folder, cells, textures, paved, road):
    # A vertex carries stone only where all four adjoining cells are paved.
    # Fade the outer course into the road without disturbing the mixed grass
    # cells beyond it. Rotate the dust alone so the masonry stays aligned.
    p = np.pad(paved, 1)
    dust = ~(p[:-1,:-1] & p[1:,:-1] & p[:-1,1:] & p[1:,1:])
    rim = paved & (dust[:-1,:-1] | dust[1:,:-1] | dust[:-1,1:] | dust[1:,1:])
    masks = {}
    for j,i in zip(*np.nonzero(rim)):
        corners = dust[j:j+2,i:i+2].ravel()
        for name, pattern in MOTIFS.items():
            turns = orientations(pattern, corners)
            if turns:
                break
        else:
            raise ValueError(f"Isolated paving at {i}, {j}")
        variant = (i+3*j+j//3) % 2
        key = name, variant
        if key not in masks:
            path = folder/f"pale-road--sett-dust-{name}-{variant+1}.png"
            alpha = weights(pattern, 43042+271*variant, road)[1]
            layer = Image.fromarray(road)
            layer.putalpha(Image.fromarray(np.uint8(np.rint(alpha*255))))
            layer.save(path)
            masks[key] = len(textures)
            textures.append(path.relative_to(package).with_suffix(".ktx2").as_posix())
        cells[j,i,1] = masks[key]
        cells[j,i,3] = turns[(i+j) % len(turns)]


def dress(package, folder, cells, materials, textures, names):
    def tile(name, values, mask):
        assert mask.any()
        path = folder/(name+'.png')
        Image.fromarray(values).save(path)
        cells[:,:,0][mask] = len(textures)
        textures.append(path.relative_to(package).with_suffix(".ktx2").as_posix())

    z,x = np.indices(cells.shape[:2])
    plain = cells[:,:,1]==65535
    radius = np.hypot(x+.5-256,z+.5-256)
    paved = (radius<14.3) & plain & (cells[:,:,0]==4)
    assert paved.sum()>570
    cells[:,:,2][paved] = 0
    flags = setts()
    patches = {}
    # Keep the boundary texel of the road on every face. This lets any edge
    # of the square meet the eight orientations of the painted shoulders.
    v,u = np.mgrid[:256,:256]
    edge = np.minimum.reduce([u,v,255-u,255-v])
    weight = np.clip(edge/3,0,1)[...,None]
    for j in range(4):
        for i in range(4):
            patch = flags[j*256:(j+1)*256,i*256:(i+1)*256]
            patch = np.uint8(np.rint(materials[4]+weight*(patch.astype(float)-materials[4])))
            patches[j,i] = patch
            tile(f"{names[4]}--setts-{j}-{i}",patch,paved & (x%4==i) & (z%4==j))

    rng = np.random.default_rng(43042)
    growth = np.sin(.47*x-.21*z)+np.sin(.24*x+.33*z)+np.cos(.79*x+z*.15)
    drift = plain & (rng.random(x.shape)<np.clip(.18+.21*growth,0,.83))
    variant = rng.integers(0,3,x.shape)
    for kind in (0,1,5):
        for i in range(3):
            mass = drift & (cells[:,:,0]==kind) & (variant==i)
            art = clover_tile(materials[kind],43042+kind*3+i)
            tile(f"{names[kind]}--clover-{i}",np.asarray(art),mass)

    paving_edges(package, folder, cells, textures, paved, materials[4])

    # Append after the dust masks so the unmarked cells keep their indices.
    for mark, points in INLAYS.items():
        for col,row in points:
            assert paved[row,col] and cells[row,col,1]==65535
            j,i = row%4, col%4
            name = f"{names[4]}--setts-{j}-{i}-{mark}"
            tile(name,inlay(patches[j,i],mark),(x==col)&(z==row))

    # Peel off the blue route at the indigo counter. Follow the bend
    # in the footpath, keeping all four signs upright from the south.
    path = np.zeros_like(plain)
    for col, row in [(223,254), (225,250), (225,246), (224,242)]:
        assert plain[row,col] and cells[row,col,0] == 4
        path[row,col] = True
    cells[:,:,2][path] = 0
    tile(f"{names[4]}--reed-stone", reed_stone(materials[4]), path)

    # Continue the star past the last sett, up the dirt lane to Tavi.
    # Its long points run northeast on both kinds of road.
    steps = np.zeros_like(plain)
    for col, row in [(267,245), (270,243), (273,241), (276,238)]:
        assert cells[row,col,0] == 4
        steps[row,col] = True
    cells[:,:,2][steps] = 0
    tile(f"{names[4]}--star-stone", inlay(materials[4], "star"), steps)

    # One star crosses a dirt seam. Cut its octagon out of that overlay
    # alone. The outline is symmetric under all eight tile orientations.
    (row, col), = np.argwhere(steps & ~plain)
    mask = package / textures[cells[row,col,1]]
    with Image.open(mask.with_suffix(".png")) as src:
        dust = np.array(src.convert("RGBA"))
    a, b = np.abs(u-127.5), np.abs(v-127.5)
    distance = np.maximum.reduce([a, b, (a+b+39)*.5])
    fade = np.clip((distance-119)/6, 0, 1)
    dust[...,3] = np.rint(dust[...,3]*fade)
    path = folder/f"{names[4]}--star-dust.png"
    Image.fromarray(dust).save(path)
    cells[row,col,1] = len(textures)
    textures.append(path.relative_to(package).with_suffix(".ktx2").as_posix())

    # Pass south of the green stones to Sen. Beyond the last double
    # lantern the moths turn north, just before the pole with the star.
    lane = np.zeros_like(plain)
    west = [(240,255), (235,255), (230,255), (225,256), (220,256), (215,256), (211,256)]
    north = [(208,254), (208,251), (208,247), (208,243)]
    # TER-020 orientation 3 turns the west-facing emblem clockwise.
    for turn, points in [(0, west), (3, north)]:
        for col, row in points:
            assert plain[row,col] and cells[row,col,0] == 4
            cells[row,col,2] = turn
            lane[row,col] = True
    # The dust wash on the unpaved road is warmer than the square.
    # Use a deeper blue glaze so the wings still stand out at midday.
    moth = inlay(materials[4], "moth", blue="#0c55f0")
    tile(f"{names[4]}--moth-stone", moth, lane)

    # From the market, pass the moth turn before going south at
    # the star lantern. The last star sits above the skipper green.
    silk = np.zeros_like(plain)
    for col, row in [(206,257), (207,261), (208,264), (206,268)]:
        assert plain[row,col] and cells[row,col,0] == 4
        silk[row,col] = True
    cells[:,:,2][silk] = 0
    tile(f"{names[4]}--lantern-stone", lantern_stone(materials[4]), silk)
