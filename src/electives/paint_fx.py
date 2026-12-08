"""Paint elective effect sheets and emit their socket-space parts."""
import json

from PIL import Image, ImageDraw, ImageFilter

from paint import insignia


def fields(values):
    return [f'{key} = {json.dumps(value)}' for key,value in values.items()]


def reed_arrow():
    """Paint the shaft, forked vanes and bevelled point separately at sheet scale."""
    ink = Image.new('RGBA', (256, 256))
    pen = ImageDraw.Draw(ink)
    pen.polygon([(14,83),(52,89),(84,122),(61,122),(40,110)], fill='#288d83')
    pen.polygon([(14,170),(37,144),(60,130),(85,130),(54,158)], fill='#246670')
    pen.line([(24,88),(57,105),(70,119)], fill='#71c7a8', width=5)
    pen.line([(26,161),(56,143)], fill='#54aaa3', width=5)
    pen.line([(13,127),(210,127)], fill='#346d66', width=17)
    pen.line([(16,123),(202,123)], fill='#d2b878', width=8)
    for x in (68,75,170,177):
        pen.line([(x,120),(x+3,132)], fill='#408c78', width=5)
    pen.polygon([(178,98),(239,124),(177,155),(188,129)], fill='#388f85')
    pen.polygon([(178,98),(239,124),(189,125)], fill='#a6d5b4')
    pen.line([(190,130),(223,125)], fill='#4d6965', width=4)
    return ink


def effect_sheet(role, art, name):
    mark, _, _ = art.SHEETS[name]
    colour, edge = art.FX_INKS[name]
    ink = reed_arrow() if (role, name) == ('rogue', 'quill') else insignia(mark, colour, edge)
    pen = ImageDraw.Draw(ink)
    for shade, points in art.INLAYS.get(name, ()):
        pen.polygon([(x*8, y*8) for x,y in points], fill=shade)
    # Tint only the feathered silhouette. A second enlarged, sharp stamp erases
    # the separations in the glass facets, brass rim and arrow fletching.
    halo = Image.new('RGBA', ink.size, colour)
    halo.putalpha(ink.getchannel('A').filter(ImageFilter.GaussianBlur(8)).point(lambda a: a * .42))
    halo.alpha_composite(ink)
    return halo.resize((128,128), resample=Image.Resampling.LANCZOS)


def bundle(prefix, move, stage, life, speed, inks):
    """Size and displacement are in metres over the whole visible interval."""
    sheet, plane, size, offset, displacement, expansion, turn = move
    held = stage == 'held'
    velocity = [n/life for n in displacement]
    lines = fields(dict(life=life,speed=speed if stage=='projectile' else 0))

    def part(kind, texture, length, fade_in, fade_out, drift, anchor=offset):
        destination = 'one' if kind == 'particle' else 'inv_src_alpha'
        lines.extend(['','[[part]]',*fields(dict(kind=kind,address='clamp',blend=['src_alpha',destination],
            frames=[f'{prefix}/{texture}.ktx2'],frame_rate=0,life=length,fade_in=fade_in,
            fade_out=fade_out,offset=anchor,velocity=drift))])

    part(plane,sheet,life,.14 if held else .035,.14,velocity)
    growth=[n/life for n in expansion]
    if plane=='ground':
        lines.extend(['[part.ground]',*fields(dict(size=size,grow=growth,lift=.06))])
    else:
        lines.extend(['[part.billboard]',*fields(dict(board_count=1,width=size[0],height=size[1],
            grow=growth,turn_axis=[0,0,1],turn_rate=turn/life))])
    if plane=='ground':
        # One vertical lip lifts from the near edge while the footprint expands.
        part('billboard',sheet,.68*life,.055,.22,[0,.57/life,-.24/life],[0,.72,-.36])
        lines.extend(['[part.billboard]',*fields(dict(board_count=1,width=1.55,height=1.18,
            grow=[.53/life,.64/life],turn_axis=[0,0,1],turn_rate=.19/life))])
    if not held:
        flight=stage=='projectile'
        fletched = flight and sheet == 'quill'
        # Small reed flecks follow the arrows. Arrow-shaped particles read as
        # extra missiles between the three separately simulated flight paths.
        mote = 'barb' if fletched else sheet
        part('particle',mote,life*.88 if flight else life*.50,.009,.10,velocity)
        lines.extend(['[part.particle]',*fields(dict(max_particles=30,no_thinning=True,emit='spread',
            burst=5 if flight else 9,emit_interval=.045 if flight else .068,
            size_min=.06 if fletched else .13,size_max=.15 if fletched else .32,
            life_min=.10 if fletched else .14,life_max=.18 if fletched else .29,
            box_min=[-.16,-.05,-.12],box_max=[.16,.15,.12],
            emit_direction=[0,0,-1] if flight else [0,1,0],spread=35 if flight else 134,
            speed=1.4 if flight else 2.5,gravity=.35 if flight else 1.6,
            grow=[-.18,-.18],keys=[inks[1]+'ff',inks[0]+'f0',inks[0]+'82',inks[0]+'00']))])
    return '\n'.join(lines)+'\n'
