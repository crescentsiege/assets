"""Cut limestone, a bronze bell hung in an open lantern and a weather-bent elm."""

from land import P
from shapes import export, BARK
from canopy import Tree, ATLAS, tree
from woodlot import broadleaf
from PIL import Image, ImageDraw
import numpy as np

LIME, TILE, BRONZE, TIMBER, RED, BLUE, GILT, SHADE, GLOW = range(9)


def waxwing(d):
    # Bellrest's west tower panel and the two-lamp pennants share this cloth.
    # Broad upper wings should read from the road, with eyespots up close.
    silk, trim, ink = "#fff1bd", "#ffbf4b", "#12345a"
    for side in (-1,1):
        def at(x,y):
            return 128+side*x, y

        def wing(points, colour):
            d.polygon([at(x,y) for x,y in points], colour)

        wing([(2,133),(72,120),(80,151),(63,166),(37,169),(26,189),(10,157)],trim)
        wing([(11,137),(58,136),(41,147),(29,165)],silk)
        wing([(0,114),(48,87),(101,73),(94,109),(81,125),(59,133),(7,139)],silk)
        wing([(21,121),(79,92),(52,118)],trim)
        x,y = at(68,109)
        d.ellipse((x-13,y-8,x+13,y+8),ink)
        d.ellipse((x-5,y-3,x+5,y+3),silk)
        d.line([at(0,107),at(12,88),at(30,79)],silk,5)
    d.ellipse((118,94,138,111),silk)
    d.polygon([(128,103),(141,122),(128,174),(115,122)],silk)
    for y in (43,213):
        d.polygon([(128,y-13),(144,y),(128,y+13),(112,y)],trim)


def pigments():
    rng = np.random.default_rng(43042)
    atlas = Image.new("RGB",(768,768))
    for i,c in enumerate(((234,200,148),(42,111,125),(198,121,44),(106,61,41),(194,52,38),
                          (45,111,155),(250,188,67),(46,39,44),(255,223,129))):
        v,u = np.mgrid[:256,:256]
        if i in (LIME,TILE):
            row = v//32
            seam = (v%32<2)|((u+row*32)%64<2)
            light = 8*np.cos(row*75+((u+row*32)//64)*8)-29*seam+15*(v%32==3)
        elif i in (BRONZE,GILT):
            light = 34*np.cos(u*.049)+12*np.cos(u*.1)+26*(v%82<3)-18*(v%82<7)
        else:
            light = 10*np.sin(u*.15+np.sin(v*.09))+5*np.cos(u*.7-v*.01)
        shade = light+rng.normal(0,5,u.shape)
        piece = Image.fromarray(np.uint8(np.clip(c+shade[...,None],0,255)))
        if i in (RED,BLUE):
            d = ImageDraw.Draw(piece)
            d.rectangle((12,10,242,245),outline="#f8c669",width=6)
            if i == BLUE:
                route = piece.copy()
                waxwing(ImageDraw.Draw(route))
            d.polygon([(128,34),(164,112),(208,128),(166,146),(128,220),(90,146),(48,128),(92,110)],"#ffdd7b")
            d.polygon([(128,77),(149,128),(128,179),(107,128)],"#ffeac1")
            if i == BLUE:
                # Two narrower swatches suit the tall hangings. The four
                # gate lights retain the star on the left half.
                for offset, cloth in ((0,piece),(128,route)):
                    piece.paste(cloth.resize((128,256),Image.Resampling.LANCZOS),(offset,0))
        atlas.paste(piece,(256*(i%3),256*(i//3)))
    atlas.resize((512,512),Image.Resampling.LANCZOS).save(P/"obj/blocking/twinlight/chimes.png")


def cloth_panel(m, x, y, z, w, h, depth, cloth, *, west_route=False):
    first = len(m.uv)
    m.box(x,y,z,w,h,depth,cloth)
    if cloth == BLUE:
        # In the 3 by 3 sheet the blue tile spans u = 2/3 to 1.
        left = 5/6 if west_route else 2/3
        m.uv[first:] = [(left+(u-2/3)/2,v) for u,v in m.uv[first:]]


def bell_door(m, side):
    # At the keeper's feet the belfry is above the camera. Cast the same
    # flared silhouette in relief above the doors facing the two roads.
    def box(x, y, z, w, h, d, mat):
        m.box(x, y, side*z, w, h, d, mat)

    def panel(points, mat, coords=None):
        # Rotate half a turn for the opposite door, keeping winding intact.
        m.face([(side*x, y, side*z) for x,y,z in points], mat, coords)

    for edge in (-1, 1):
        box(edge*1.19, 1.35, 3.13, .28, 2.88, .37, TIMBER)
        box(edge*1.19, 3.98, 3.14, .44, .24, .51, BRONZE)
        box(edge*.22, 2.43, 3.22, .13, .41, .14, GILT)
        for y in (1.76, 3.6):
            # Taper the hinge straps into a small brass spear point.
            left, right = sorted((edge*1.06, edge*.49))
            panel([(left,y,3.17), (right,y,3.17),
                   (right,y+.12,3.17), (left,y+.12,3.17)], BRONZE)
            point = [(edge*x,y+h,3.18) for x,h in
                     ((.63,.06),(.49,-.06),(.35,.06),(.49,.18))]
            panel(point[::-edge], GILT)
    box(0, 1.35, 3.16, .07, 2.9, .04, SHADE)

    # Faceted arch and sloping bronze moulding around a recessed panel.
    def arch(radius, depth):
        return [(radius*np.cos(a), 4.22 + 1.54*radius*np.sin(a), depth)
                for a in np.linspace(0, np.pi, 9)]

    back, lip, inset = arch(1.4, 2.96), arch(1.4, 3.39), arch(1.23, 3.25)
    # Map each casting continuously across its facets.
    def enamel(xyz):
        x, y, _ = xyz
        return .5 + x/2.8, 1 - (y-4.22)/2.2

    for i in range(8):
        panel([back[i], back[i+1], lip[i+1], lip[i]], TIMBER)
        panel([lip[i], lip[i+1], inset[i+1], inset[i]], GILT,
              [(i/8,0), ((i+1)/8,0), ((i+1)/8,1), (i/8,1)])
        field = [(0,4.22,3.25), inset[i], inset[i+1]]
        panel(field, TILE, [enamel(p) for p in field])
    box(0, 4.12, 3.17, 2.78, .11, .47, BRONZE)

    # Half rings sink into the enamel. Leave the lip open like the great bell.
    previous = None
    for y, radius, metal in ((4.48,.87,GILT), (4.65,.85,GILT), (4.92,.63,BRONZE),
                             (5.55,.48,BRONZE), (5.81,.29,GILT), (5.9,.07,GILT)):
        row = [(radius*np.cos(a), y, 3.23 + .43*radius*np.sin(a))
               for a in np.linspace(0, np.pi, 7)]
        if previous:
            for i in range(6):
                strip = [previous[i+1], previous[i], row[i], row[i+1]]
                panel(strip, metal, [(.5+x/1.78, (5.91-h)/1.46) for x,h,_ in strip])
        previous = row


def tower(m):
    # Open upper stage. The flare is visible between the four posts from any road.
    m.box(0,-.3,0,6,15.3,6,LIME)
    for x in (-2.65,2.65):
        for z in (-2.65,2.65):
            m.box(x,14,z,.56,7,.56,TIMBER)
    m.loft([(15.85,0,0,2.16,2.16),(16.18,0,0,2.1,2.1),(16.9,0,0,1.6,1.6),
            (19.1,0,0,1.23,1.23),(19.7,0,0,.75,.75),(19.85,0,0,.18,.18)],20,BRONZE)
    m.loft([(20.8,0,0,5.9,5.9),(22.4,0,0,3.5,3.5),(24,0,0,2.35,2.35),
            (27,0,0,1.1,1.1),(30,0,0,.12,.12)],8,TILE)
    m.box(0,29.4,0,.12,3.7,.12,BRONZE)
    m.box(1.52,31.1,0,3,1.92,.06,RED)
    # The west panel guides the return from the moths. Keep both
    # route colours and both doorways even when the glazing drops out.
    for side in (-1,1):
        m.box(0,1,side*3,2.14,4.45,.32,TIMBER)
        cloth_panel(m,side*3,2,0,.16,3.9,1.86,RED if side==1 else BLUE,west_route=side<0)
    yield
    for y,width,mat in [(0,7.4,TIMBER),(.5,7,LIME),(1,6.7,BRONZE),(6.6,6.5,TIMBER),
                        (13,6.5,TIMBER),(14.5,7.2,BRONZE),(20.2,7.3,TIMBER),(20.7,8,BRONZE)]:
        m.box(0,y,0,width,.4,width,mat)
    # Keep the upper lights across the square. Only the corner posts
    # and the fine rings around the bell need a closer approach.
    for side in (-1,1):
        for k in (-1.65,1.65):
            m.box(k,8,side*3,.68,4,.1,SHADE)
            m.box(side*3,8,k,.1,4,.68,SHADE)
            m.box(k,8.25,side*3.08,.36,3.4,.08,GLOW)
            m.box(side*3.08,8.25,k,.08,3.4,.36,GLOW)
    yield
    for side in (-1,1):
        for k in (-2.75,2.75):
            m.box(k,.6,side*3,.36,13.9,.38,TIMBER)
            m.box(side*3,.6,k,.38,13.9,.36,TIMBER)
    yield
    for y,r in ((16.12,2.15),(18.65,1.37),(19,1.3),(20.8,5.91),(24,2.4),(29.8,.38)):
        m.loft([(y,0,0,r,r),(y+.13,0,0,r,r)],20 if y<20 else 8,GILT)
    m.box(0,19.73,0,.54,.65,.54,TIMBER)
    for side in (-1,1):
        bell_door(m, side)
    yield


def canopy_badge(m):
    # The two posts, pitched roof and three drops match awning_on_chart.
    # Cut the relief right through the cloth so either approach reads.
    def triangle(left, right, base, tip, depth, colour):
        points = [(left,base),(right,base),((left+right)/2,tip)]
        if tip < base:
            points.reverse()
        front = [(x,y,depth) for x,y in points]
        back = [(x,y,-depth) for x,y in points]
        m.face(front,colour)
        m.face(back[::-1],colour)
        for i in range(3):
            m.face([front[i-1],back[i-1],back[i],front[i]],colour)

    m.box(.51,1.68,0,.82,1.2,.12,SHADE)
    for x in (.21,.81):
        m.box(x,1.78,0,.075,.51,.16,GILT)
    triangle(.12,.90,2.33,2.81,.084,GLOW)
    triangle(.27,.75,2.33,2.60,.095,TILE)
    m.box(.51,2.255,0,.78,.075,.20,GILT)
    for x in (.27,.51,.75):
        triangle(x-.115,x+.115,2.255,2.105,.09,GLOW)


def pennant(m, cloth, *, scout=False):
    m.box(0,-.2,0,.15,3.8,.15,TIMBER)
    # Keep the painted stone and the lamp count even at the farthest LOD.
    m.box(0,-.12,0,.40,.51,.40,TILE)
    cloth_panel(m,.51,1.42,0,.94,1.74,.095,cloth,west_route=cloth==BLUE)
    m.box(.46,3.2,0,1.32,.12,.12,BRONZE)
    if scout:
        canopy_badge(m)
    if cloth in (RED,BLUE):
        # The red route has one high light. The blue route has two
        # lights at different heights, also legible without colour.
        for x,y in [(-.44,2.57)] + ([(1.48,2.28)] if cloth == BLUE else []):
            m.box(x/2,3.19,0,abs(x)+.18,.12,.13,BRONZE)
            m.box(x,y+.46,0,.048,3.2-y-.46,.048,TIMBER)
            m.loft([(y,x,0,.08,.08),(y+.24,x,0,.26,.26),
                    (y+.44,x,0,.18,.18)],6,GLOW)
            m.loft([(y+.44,x,0,.28,.28),(y+.56,x,0,.07,.07)],6,BRONZE)
            m.box(x,y-.1,0,.075,.14,.075,GILT)
    m.loft([(3.51,0,0,.07,.07),(3.64,0,0,.17,.17),(3.95,0,0,.012,.012)],8,GILT)
    yield
    # A dark foot against the paving, with a brass lip and a tapered
    # socket around the post. The timber passes through the socket.
    m.box(0,-.14,0,.52,.26,.52,SHADE)
    m.box(0,.11,0,.46,.055,.46,BRONZE)
    m.box(0,.35,0,.46,.065,.46,SHADE)
    m.loft([(.41,0,0,.22,.22),(.47,0,0,.13,.13),(.55,0,0,.13,.13)],8,BRONZE)
    yield


def crown(m):
    arms = [(0,0,9,3.2,4.2),(-2.9,.6,7,2.7,3.2),(2.4,1.6,7.1,3.1,3.7),
            (2.6,-1.5,6,2.8,3.3),(-2.4,-2,5.4,2.1,2.6),(-.8,2.9,6,2.5,3)]
    yield from tree(m,broadleaf,(4.2,-.3,arms),43042,.034,rounded=True)


def build():
    (P/"obj/blocking/twinlight").mkdir(exist_ok=True)
    pigments()
    swatch = "obj/blocking/twinlight/chimes.ktx2"
    export("twinlight","dawn-bell",tower,lambda m:m.box(0,-.3,0,7.4,21,7.4,LIME),swatch)
    for name,cloth in (("pennant",RED),("west-pennant",BLUE),("road-pennant",TILE)):
        export("twinlight",name,lambda m:pennant(m,cloth),
               lambda m:m.box(0,-.2,0,.46,3.8,.46,LIME),swatch)
    export("twinlight","scout-pennant",lambda m:pennant(m,TILE,scout=True),
           lambda m:m.box(0,-.2,0,.46,3.8,.46,LIME),swatch)
    export("twinlight","crown-elm",crown,
           lambda m:m.loft([(-.4,0,0,.5,.48),(5,-.21,0,.27,.27)],10,BARK),ATLAS,Tree())
