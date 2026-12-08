"""Animate a stage in its attachment space. Projectile request motion belongs to the skill."""
from pathlib import Path
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw
from road_style import finish
from starter import SKILLS, PALETTES, ROOT, glyph

FRAMES = 10
RINGS = {"gate", "embers", "ward"}
SWEEPS = {"edge", "thorns"}
IMPACTS = {"fan", "cross", "shards", "feathers"}
LIFTS = {"wick", "petals", "seal"}
FLIGHTS = {"quill", "prism"}
# Width of the body in metres, relative halo width and brightest emission colour.
FLIGHT_LIGHT = {"prism": (1.52, 1.64, "#86d9ff"), "quill": (1.37, 1.57, "#a2efd0")}


def field(shape, colour, frame):
    phase = frame / (FRAMES - 1)
    im = glyph(shape, colour, min(3, round(phase * 3)))
    pixels = np.array(im).astype(float)
    y, x = np.mgrid[-1:1:128j, -1:1:128j]
    radius = np.hypot(x,y)
    if shape in RINGS:
        # A second travelling ripple leaves an increasingly hollow shell.
        wave = np.exp(-((radius - (.11 + .70 * phase)) / .042) ** 2)
        pixels[:,:,3] = np.maximum(pixels[:,:,3], wave * 195)
        pixels[:,:,:3] += wave[:,:,None] * np.array([154,122,87])
        pixels[:,:,3] *= np.clip((radius - (max(0., phase-.46)*1.8-.07))/.12,0,1)
    if shape in SWEEPS:
        front = -1.25 + 2.65 * phase
        distance = front - x
        pixels[:,:,3] *= np.clip((distance+.18)/.18,0,1)*np.clip((1.25-distance)/.67,0,1)
    if shape in IMPACTS:
        # Separate the fragments as they travel away from the point of contact.
        size = round(128*(.29 + .71*phase))
        small = Image.fromarray(np.uint8(np.clip(pixels,0,255))).resize((size,size),Image.Resampling.LANCZOS)
        im = Image.new("RGBA",(128,128))
        im.paste(small,((128-size)//2,(128-size)//2));pixels=np.array(im).astype(float)
    # Bright hot start, saturated middle, cool outer edge.
    pixels[:,:,:3] *= np.array([1-.15*phase,1-.24*phase,1-.06*phase])
    return Image.fromarray(np.uint8(np.clip(pixels,0,255)))


def soft_sprite(colour):
    y,x=np.mgrid[-1:1:128j,-1:1:128j]
    radius=x*x+y*y
    out=np.empty((128,128,4),np.uint8)
    out[:,:,:3]=tuple(bytes.fromhex(colour.lstrip('#')))
    out[:,:,3]=np.uint8(175*np.maximum(0,np.exp(-radius*5)-.011))
    return Image.fromarray(out)


def flight_halo(colour):
    """A bright inner aureole and a wide, softly feathered outer falloff."""
    y,x=np.mgrid[-1:1:128j,-1:1:128j]
    r2=x*x+y*y
    alpha=154*np.exp(-3.9*r2)+98*np.exp(-15*r2)
    fade=np.clip((1-r2)/.30,0,1)
    pixels=np.empty((128,128,4),np.uint8)
    pixels[:,:,:3]=tuple(bytes.fromhex(colour[1:]))
    pixels[:,:,3]=np.uint8(np.clip(alpha*fade,0,255))
    return Image.fromarray(pixels)


def fields(values):
    return [f'{key} = {json.dumps(value)}' for key,value in values.items()]


def bundle(prefix, skill, stage, shape, kind, width, duration, offset, palette):
    ring=shape in RINGS
    sweep=shape in SWEEPS
    hit=shape in IMPACTS
    lift=shape in LIFTS
    flight=shape in FLIGHTS
    crown=stage=="crown"
    size=3.5 if ring else 2.55 if hit else 2.1 if sweep else 1.45 if lift else max(.93,width*1.30)
    flight_light=FLIGHT_LIGHT.get(shape)
    if flight_light:
        size=flight_light[0]
    y=1.22 if crown else .07 if stage=="target" and lift else offset
    start=[-.40 if sweep else 0,y,-.22 if sweep else 0]
    velocity=[1.55/duration if sweep else 0,1.65/duration if lift else .64/duration if sweep else 0,.62/duration if sweep else 0]
    accel=[0,-1.95/duration**2 if lift else -1.15/duration**2 if sweep else 0,0]
    # Flight translates once, at the request level. Emitted particles keep the old world anchor.
    lines=fields({'life':duration,'speed':9 if shape=='prism' else 13 if shape=='quill' else 0})
    def part(kind,texture,life,fade_in,fade_out,position,vel,acc):
        lines.extend(['','[[part]]',*fields(dict(kind=kind,address='clamp',blend=['src_alpha','one'],
            frames=texture,life=life,fade_in=fade_in,fade_out=fade_out,offset=position,velocity=vel,acceleration=acc))])
    for glow in (True,False):
        factor=1.23 if glow else 1
        tex=[f'{prefix}/bloom.ktx2'] if glow else [f'{prefix}/{shape}-{i}.ktx2' for i in range(FRAMES)]
        if glow and flight_light:
            factor=flight_light[1]
            tex=[f'{prefix}/{shape}-halo.ktx2']
        if glow and ring:tex=[f'{prefix}/ring-light.ktx2']
        hold=.76 if flight_light else .47 if glow else .62
        fade=.23 if flight_light else .36 if glow else .30
        part(kind,tex,duration*hold,duration*.065,duration*fade,start,velocity,accel)
        # A single non-looping halo frame must remain sampled throughout flight.
        rate=0 if glow and flight_light else (FRAMES-1)/duration
        lines.extend(fields(dict(frame_rate=rate)))
        if ring:
            lines+=['[part.ground]',*fields(dict(size=[.32*factor]*2,grow=[size*factor/duration]*2,lift=.045 if glow else .058))]
        else:
            base=size*factor*(.50 if hit or lift or sweep else .70)
            growth=size*(.92 if hit else .66)/duration
            lines+=['[part.billboard]',*fields(dict(board_count=1,width=base,height=base,
                    grow=[growth]*2,grow_acceleration=[-growth/duration*(1.45 if lift else .70)]*2,
                    turn_rate=(-1.75 if sweep else 1.45 if lift else .38)/duration,turn_axis=[0,0,1]))]
    for side in ((-1,1) if ring else (0,)):
        cap=20 if ring else 36 if hit or sweep else 32 if flight else 28
        put=[side*.16,y+.08,0] if ring else start
        vel=[side*size*.48/duration,0,0] if ring else velocity
        part('particle',[f'{prefix}/mote-0.ktx2'],duration*(.31 if hit else .64),.001,duration*.29,put,vel,accel if not ring else [0,0,0])
        box=.045 if flight else .15 if hit else .42
        life=duration*(.42 if hit else .18 if flight else .30)
        lines+=['[part.particle]',*fields(dict(max_particles=cap,no_thinning=True,emit='spread',
            burst=16 if hit else 3 if flight else 7,emit_interval=duration*(.10 if hit else .024 if flight else .075),
            size_min=.23 if flight_light else .15 if flight else .105,size_max=.41 if flight_light else .31 if flight else .23 if hit or ring else .19,
            life_min=life*.70,life_max=life,box_min=[-box*.55,-.07,-box*.55],box_max=[box*.55,.10,box*.55],
            emit_direction=[0,0,-1] if flight else [0,1,0],spread=165 if hit else 42 if flight else 82,
            speed=.85 if flight else 4.1 if hit else 1.9,gravity=3.3 if hit else -1.5 if ring else .65,
            texture_spin=2.2,particle_spin=.75,grow=[-.17,-.17],
            keys=[palette[1]+'ff','#fffff2ff',palette[0]+'e8',palette[0]+'75',palette[0]+'00']))]
    return '\n'.join(lines)+'\n'


def build(role):
    dest=ROOT/'package/fx/starter'/role
    for skill,stages in SKILLS[role].items():
        palette=('#f38036','#ffe5a0') if skill=='cinder-ring' else PALETTES[role]
        for stage,shape,kind,width,duration,y in stages:
            for i in range(FRAMES): field(shape,palette,i).save(dest/f'{shape}-{i}.png')
            if shape in FLIGHT_LIGHT:
                flight_halo(FLIGHT_LIGHT[shape][2]).save(dest/f'{shape}-halo.png')
            if shape in FLIGHTS: duration=1.05 if shape=='prism' else .88
            (dest/f'{skill}-{stage}.effect.toml').write_text(finish(role, skill, stage, bundle(f'fx/starter/{role}',skill,stage,shape,kind,width,duration,y,palette)))
    soft_sprite(PALETTES[role][0]).save(dest/'bloom.png')
    if any(shape in RINGS for stages in SKILLS[role].values() for _,shape,*_ in stages):
        im=soft_sprite(PALETTES[role][0]);pixels=np.array(im);y,x=np.mgrid[-1:1:128j,-1:1:128j]
        pixels[:,:,3]=np.uint8(145*np.exp(-((np.hypot(x,y)-.61)/.20)**2))
        Image.fromarray(pixels).save(dest/'ring-light.png')
    im=Image.new('RGBA',(128,128));d=ImageDraw.Draw(im)
    d.polygon([(64,5),(82,60),(64,118),(50,66)],fill='#fff6dbe8')
    d.polygon([(64,12),(67,65),(64,102),(59,64)],fill='white');im.save(dest/'mote-0.png')

if __name__=='__main__':build(sys.argv[1])
