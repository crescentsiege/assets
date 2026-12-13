"""The Stillmere shoreline and the Embercut switchback, in metres."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'package'
sys.path.insert(0, str(ROOT / 'src/chalkbank'))
from basin import distance, overlay_cells, png16, rotatable

import country

TOWNS = ('stillmere', 'embercut')
ROUTES = {
    'stillmere': [(28,83),(40,90),(50,97),(61,95),(75,92),(88,95),(101,102),(111,108),(125,113),(145,119)],
    'embercut': [(34,48),(53,56),(80,58),(106,58),(119,62),(117,70),(102,78),(77,82),(69,86),(72,96),(92,102),(132,104),(145,116),(151,129)],
}
CENTRES = {'stillmere': (88,92), 'embercut': (95,87)}
PIGMENTS = {
    'stillmere': ((108,134,90),(178,177,150),(134,148,133),(155,162,150)),
    'embercut': ((178,134,102),(207,171,127),(152,121,97),(210,155,108)),
}
NAMES = {'stillmere': ('lakesward','quay-setts','shell-shore','lime-scree'),
         'embercut': ('canyon-loam','court-flags','dry-wash','ochre-beds')}


def shore(x,z):
    a=np.arctan2((z-137)/35,(x-72)/50)
    return (np.hypot((x-72)/50,(z-137)/35)-lake_radius(a))*35


def lake_radius(a):
    return 1+.083*np.sin(3*a-.3)+.048*np.cos(5*a+.6)+.032*np.sin(7*a)


def step(value, start, width):
    t = np.clip((value-start)/width, 0, 1)
    return t*t*(3-2*t)


def lake_point(degrees, setback):
    angle = np.deg2rad(degrees)
    r = lake_radius(angle) + setback/35
    return 72+50*r*np.cos(angle), 137+35*r*np.sin(angle)


def inlet_x(z):
    return 116-.68*(z-91)


def bluff_line(x,north):
    if north:
        return 33+.19*x+5*np.sin(x/15)+2*np.sin(x/6)-12*np.exp(-((x-65)/11)**2)
    return 128+.19*x+9*np.sin(x/21+.4)+3*np.sin(x/8)


def shelf(x,z):
    # Strata exposed along two opposing bluff lines and the mouth of a side wash.
    # The ledges continue beyond the map into the adjacent canyon country.
    north = bluff_line(x,True)
    south = bluff_line(x,False)
    return np.maximum.reduce(np.broadcast_arrays(
        np.clip((north-z)/28,0,1),
        np.clip((z-south)/30,0,1),
        np.clip((x-168-5*np.sin(z/12)-.08*z)/23,0,1)))


def canyon_steps(x,z):
    height = 0
    for lip, start, end, lift in ((58,55,110,5.7),(78,110,73,5.4),(104,92,137,4.1)):
        ramp = step((x-start)/(end-start),0,1)
        height += lift*(ramp*step(z,lip-7,3) + (1-ramp)*step(z,lip+4,3))
    return height


sys.path.insert(0, str(ROOT / "src"))
from zones.boundaries import outer_bank


def town_ground(town,x,z):
    if town=='stillmere':
        edge = shore(x,z)
        angle = np.degrees(np.arctan2((z-137)/35,(x-72)/50))
        work = step(angle,-169,18)*(1-step(angle,-12,24))
        ramp = np.maximum.reduce([np.exp(-((angle-a)/7)**4) for a in (-131,-100,-68,-29)])
        rim = np.minimum.reduce(np.broadcast_arrays(x,192-x,z,192-z))
        natural = 3.2+4.2*step(edge,-2.0,10)+.65*np.sin(x/13)*np.cos(z/19)*step(edge,2,17)
        bench = 3.2+2.7*step(edge,-2.4,3.3)
        for lip, rise in ((10,2.65),(23,2.8)):
            bench += rise*((1-ramp)*step(edge,lip-1.2,2.4)+ramp*step(edge,lip-6,12))
        h = natural*(1-work)+bench*work+np.maximum(0,16-rim)*.46
        forge_yard = step(x-inlet_x(z),2,3)*(1-step(x,122,5))*step(z,94,4)*(1-step(z,108,4))
        h = h*(1-forge_yard)+5.96*forge_yard
        channel = (1-step(abs(x-inlet_x(z)),2.6,3.3))*step(z,89,4)*(1-step(z,114,4))
        base = h*(1-channel)+3.55*channel
        return outer_bank(x, z, base, 192, 18, 37, (15, 75))
    rock = shelf(x,z)
    built = step(x,28,23)*(1-step(x,143,24))
    valley = 4.7*step(z,55+8*np.sin(x/20),63)+7.1*step(z,89+6*np.sin(x/12),48)
    shelves = built*canyon_steps(x,z)+(1-built)*valley
    # Broad bedding slopes and occasional exposed rock lips preserve sandstone colours.
    relief = 12*rock + sum(h*step(rock,at,.16) for at,h in ((.16,2.7),(.47,3.1),(.8,2.1)))
    grain = .58*np.sin(.21*x+.055*z)+.30*np.cos(.15*z-.095*x)
    base = 3.8+.018*z+.009*x+shelves+relief+grain*step(rock,.03,.35)
    return outer_bank(x, z, base, 192, 18, 44, (15, 54))


def town_weights(town,x,z):
    street = distance(x,z,ROUTES[town])-4
    if town=='stillmere':
        edge = shore(x,z)
        angle = np.degrees(np.arctan2((z-137)/35,(x-72)/50))
        district = np.maximum.reduce((2-edge, edge-32, (-145-angle)*.65, (angle+18)*.65))
        planting = np.minimum(3.1-abs(edge-22),3.5*np.cos(np.radians(8*angle)))
        street = np.minimum(street,np.maximum(district,planting))
        gravel=3.5-edge
        stone=9-np.minimum.reduce(np.broadcast_arrays(x,192-x,z,192-z))
    else:
        plaza = np.maximum(abs((x-101)*.53)-13,abs(z-92)-9)
        apron = np.maximum(abs((x-131)*.7)-12,abs(z-118)-8)
        street = np.minimum.reduce((street,plaza,apron))
        canyon_wash=3.1-abs(z-(35+.16*x+3.2*np.sin(x/18)))
        middle_wash=2.6-abs(z-(69+.115*x+2.2*np.sin(x/13)))
        gravel=np.maximum(canyon_wash,middle_wash)
        stone=26*(shelf(x,z)-.08)
    # Keep special grounds apart so the streets can always meet the native soil in layer 2.
    fields=[-street,np.minimum(gravel,street-5),np.minimum.reduce((stone,-gravel-5,street-5))]
    w=np.stack([np.clip(.5+v/3,0,1) for v in fields],axis=-1)
    return np.concatenate(((1-w.max(axis=-1))[...,None],w),axis=-1)


def ground(town, x, z):
    if town not in country.ROADS:
        return town_ground(town, x, z)
    nearby = town_ground(town, np.clip(x, 0, 166), np.clip(z, 0, 166))
    scale = country.blend(x, z)
    land = nearby + scale * (country.relief(town, x, z) - nearby)
    crest, approach = (44, (15, 54)) if town == "embercut" else (37, (15, 75))
    return outer_bank(x, z, land, country.SIDE, 18, crest, approach, track=country.trail_distance(town, x, z))


def weights(town, x, z):
    if town not in country.ROADS:
        return town_weights(town, x, z)
    native = town_weights(town, np.clip(x, 0, 166), np.clip(z, 0, 166))
    return native + country.blend(x,z)[...,None] * (country.cover(town, x, z) - native)


def paint(town,i,base):
    rng=np.random.default_rng(2190+TOWNS.index(town)*7+i)
    y,x=np.mgrid[:256,:256]
    v=1+.038*np.cos(2*np.pi*(x+y)/128)+.035*np.cos(2*np.pi*y/64)+rng.normal(0,.028,x.shape)
    img=Image.fromarray(np.uint8(np.clip(np.array(base)*v[...,None],0,255)))
    d=ImageDraw.Draw(img)
    if town == 'embercut' and i == 3:
        # Thin pale calcite beds separate the thicker ochre and muted red layers.
        bed = (y + 4*np.sin(x*2*np.pi/256) + 2*np.sin(x*4*np.pi/256)) % 64
        light = .06*np.cos(bed*.098) + .11*np.exp(-((bed-11)/2.2)**2) - .08*np.exp(-((bed-39)/4.5)**2)
        grain = rng.normal(0,.018,y.shape)
        im = base*(1+light+grain)[...,None]
        im[...,0] += 7*np.sin(bed*.098)
        im[...,2] -= 5*np.sin(bed*.098)
        img = Image.fromarray(np.uint8(np.clip(im,0,255)))
        d = ImageDraw.Draw(img)
    if i==1:
        for row in range(8):
            for col in range(-1,6):
                a=col*52+26*(row%2); b=row*32
                tint=np.array(base)*rng.uniform(.90,1.08)
                d.rounded_rectangle((a,b,a+50,b+30),4,fill=tuple(np.uint8(tint)),outline=tuple(np.uint8(tint*.76)))
                d.line((a+4,b+2,a+44,b+2),fill=tuple(np.uint8(tint*1.08)))
    # Keep the sand free of isolated dark dashes; its washes carry pale ripple marks.
    if town=='embercut' and i in (0,2):
        ripple=.025*np.cos(2*np.pi*(y/32+.23*np.sin(2*np.pi*x/128)))
        smooth=1+.028*np.cos(2*np.pi*x/128)+ripple+rng.normal(0,.012,x.shape)
        return rotatable(np.uint8(np.clip(base*smooth[...,None],0,255)))
    for _ in range(1100):
        a,b=rng.integers(0,256,2);t=tuple(np.uint8(np.clip(np.array(base)*rng.uniform(.72,1.17),0,255)))
        if town=='stillmere' and i==0:d.line((a,b,a+2,b-5),fill=t)
        else:d.line((a,b,a+rng.integers(1,5),b-1),fill=t)
    return rotatable(np.asarray(img))


def water():
    vertices=[]
    for side in np.linspace(1,-1,11):
        for t in np.linspace(-.999,.999,49):
            v=side*np.sqrt(1-t*t);r=lake_radius(np.arctan2(v,t))
            x=72+t*50*r;z=137+v*35*r
            vertices.append(f'{{position=[{x:.3f},4.6,{z:.3f}],colour=4294967295,uv=[{x/7:.3f},{z/7:.3f}]}}')
    return ('[[water]]\nkind="pond"\nrows=11\ncolumns=49\ntexture="environment/water/pan-water.ktx2"\n'
            'centre=[72,4.6,137]\nradius=61\nceiling=4.62\nripple_limit=0.0005\nvertices=['+','.join(vertices)+']\n')


def inlet_water():
    vertices=[]
    for z in np.linspace(116,91.5,17):
        width=2.7*step(z,89,5)
        for offset in (-width,0,width):
            x=inlet_x(z)+offset
            vertices.append(f'{{position=[{x:.3f},4.595,{z:.3f}],colour=4294967295,uv=[{x/7:.3f},{z/7:.3f}]}}')
    return ('[[water]]\nkind="pond"\nrows=17\ncolumns=3\ntexture="environment/water/pan-water.ktx2"\n'
            'centre=[107,4.595,103]\nradius=19\nceiling=4.61\nripple_limit=0.0005\nvertices=['+','.join(vertices)+']\n')


def upper_lakes():
    rows = []
    for x, z, rx, rz in country.LAKES:
        vertices = []
        for j in range(2):
            for i in range(2):
                a = x + (2*i - 1)*rx*1.04
                b = z + (1 - 2*j)*rz*1.04
                vertices.append(f"{{position=[{a:.3f},4.15,{b:.3f}],colour=4294967295,uv=[{i*12},{j*8}]}}")
        rows += ["[[water]]", 'kind="pond"', "rows=2", "columns=2",
                 'texture="environment/water/pan-water.ktx2"', f"centre=[{x},4.15,{z}]",
                 f"radius={np.hypot(rx,rz)*1.05:.3f}", "ceiling=4.16", "ripple_limit=0.0004",
                 "vertices=[" + ",".join(vertices) + "]"]
    return "\n".join(rows) + "\n"


def terrain_sampler(town):
    """Read back the exported height plane using TER-003's alternating diagonals."""
    source=P/f'terrain/data/{town}/height.png'
    heights=np.asarray(Image.open(source),dtype=float)*48/65535
    def sample(x,z):
        i,j=int(x//1.5),int(z//1.5)
        u,v=x/1.5-i,z/1.5-j
        nw,ne=heights[j,i:i+2]
        sw,se=heights[j+1,i:i+2]
        if (i+j)%2==0:
            diagonal=min(u,v)
        else:
            diagonal=max(u+v-1,0)
        return nw*(1-u-v+diagonal)+ne*(u-diagonal)+sw*(v-diagonal)+se*diagonal
    return sample


def exposed_bedding(x, z):
    town = step(shelf(x, z), .06, .22)
    beyond_town = country.blend(x, z)
    canyon = country.cover("embercut", x, z)[..., 3]
    return town*(1-beyond_town) + canyon*beyond_town


def build(town):
    root=P/'terrain'; data=root/'data'/town; tiles=root/(town+'-ground'); edges=root/(town+'-edges')
    for d in (data,tiles,edges): d.mkdir(exist_ok=True,parents=True)
    refs=[]; mats=[]
    for i,(name,col) in enumerate(zip(NAMES[town],PIGMENTS[town])):
        m=paint(town,i,col); Image.fromarray(m).save(tiles/(name+'.png')); mats.append(m)
        refs.append(f'terrain/{town}-ground/{name}.ktx2')
    width = country.width(town)
    samples = int(width / 1.5) + 1
    patches_per_record = (samples-1) // 32
    z,x=np.mgrid[:samples,:samples]*1.5
    Image.fromarray(np.rint(ground(town,x,z)/48*65535).astype('uint16')).save(data/'height.png')
    cells=overlay_cells(P,edges,NAMES[town],mats,weights(town,x,z).argmax(axis=-1),refs)
    if town=='embercut':
        rock=exposed_bedding(x[:-1,:-1]+.75,z[:-1,:-1]+.75)
        cells[:,:,2]+=(rock>.5).astype(np.uint16)*8
    png16(data/'cells.png',cells)
    if town=="stillmere":
        from paving import paint as paint_road
        paint_road(data,mats)
    else:
        axis=(np.arange(506)-.5)*(width/4)/126;x,z=np.meshgrid(axis,axis)
        tint=weights(town,x,z)@np.array([m.mean(axis=(0,1)) for m in mats])
        tint*=(1+.036*np.sin(x/14)*np.cos(z/11))[...,None]
        if town=='embercut':
            beds=ground(town,x,z)+.027*x+.27*np.sin(x/7)
            depth=(beds%6.8)/6.8
            # Pale caprock, rose siltstone and rust bedding follow world elevation.
            stops=[0,.14,.23,.46,.56,.69,.84,.92,1]
            rock_colours=np.array([(202,146,99),(228,180,127),(217,153,102),(183,113,79),
                                   (194,128,87),(230,187,145),(225,176,118),(172,112,85),(202,146,99)])
            layered=np.stack([np.interp(depth,stops,channel) for channel in rock_colours.T],axis=-1)
            # Iron-filled joints break across beds. Fans of loose scree cover their toes.
            strike=(x+.23*z+1.1*np.sin(z*.29))%9.7
            fissure=np.exp(-((strike-.9)/.38)**2)*(.5+.5*np.sin(z*.41+x*.13))**2
            granular=np.random.default_rng(401).normal(0,1.7,x.shape)
            fan=step(np.sin(.21*x+.09*z)+.43*np.sin(.38*x),.38,.67)*(1-step(shelf(x,z),.08,.63))
            layered=layered*(1-.45*fan[...,None])+np.array([192,144,111])*.45*fan[...,None]
            layered=layered*(1-.14*fissure[...,None])+granular[...,None]
            amount=exposed_bedding(x,z)[...,None]
            tint=tint*(1-amount)+layered*amount
        idx=np.arange(512)//128*126+np.arange(512)%128
        Image.fromarray(np.uint8(tint[np.ix_(idx,idx)])).save(data/'far.png')
    (root/f'{town}.terrain.toml').write_text(f'samples_per_side={samples}\ncell_size=1.5\norigin=[0,0]\nlayer_blend="over"\ntile_image="terrain/data/{town}/cells.png"\ntile_textures='+json.dumps(refs)+f'\n[height]\nimage="terrain/data/{town}/height.png"\nrange=[0,48]\n[colour_map]\nimage="terrain/data/{town}/far.png"\npatches_per_record={patches_per_record}\n'+('[light_map]\nimage="terrain/data/stillmere/wear.png"\ntexels_per_cell=5\nused_texels=3\ndarkness=1.0\n'+water()+inlet_water()+upper_lakes() if town=='stillmere' else ''))
