"""Paint the bronze Mooring and Breaker signs and author their socket-space motion."""
from dataclasses import dataclass
from math import cos, pi, sin
from pathlib import Path
import json
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/toll'))
from paint import insignia, icon
sys.path.insert(0, str(ROOT/'src/fx'))
from road_style import finish
from build import sound

PREFIX = 'fx/electives/warrior'
PALETTE = ('#e59b48', '#fff1b3')
# Icon path on a native 32-unit grid, followed by the hammer or rope signature.
MARKS = {
    'bracepost': ('*12,5 19,5 18,24 15,28 12,24;5,17 9,13 22,11 27,15 23,19 8,21 5,17;7,25 11,23',
                  [(0,171,.38),(.16,239,.41)]),
    'warp-haul': ('6,7 12,10 10,16 5,19 7,24 13,25 18,19 15,15 11,16;18,19 25,8;21,8 27,5 26,13',
                  [(0,264,.24),(.08,203,.33),(.22,127,.44)]),
    'lockwall': ('*5,12 10,9 11,17 15,16 15,7 20,6 21,15 26,13 26,22 9,27;9,20 24,15',
                 [(0,100,.55),(.11,150,.63),(.32,199,.54)]),
    'wedge-tap': ('*5,22 15,12 21,17 10,26;*15,7 19,3 28,10 24,15;10,6 12,10;24,22 27,25',
                  [(0,313,.21),(.10,135,.36)]),
    'flange-break': ('*4,24 8,15 18,8 27,7 19,12 12,21;8,25 19,23 27,17;19,17 25,13',
                     [(0,119,.42),(.10,158,.43),(.21,214,.31)]),
    'last-rivet': ('*12,4 22,4 25,8 22,11 12,11 8,8;*14,12 20,12 17,25 14,27;5,17 10,21;24,20 28,15;8,28 12,25',
                   [(0,108,.45),(.28,83,.62),(.32,231,.38)]),
}

@dataclass(frozen=True)
class Motion:
    sprite: str
    size: tuple
    offset: tuple
    travel: tuple
    growth: tuple
    spin: float

# Metres of travel, scale change and radians of turn over each stage.
MOVES = {
    'brace': Motion('band',(1.28,.64),(0,.28,0),(0,1.04,0),(.7,.45),.19),
    'post': Motion('iron',(1.05,1.48),(0,.56,0),(0,.57,0),(.30,.62),-.18),
    'coil': Motion('band',(1.74,.82),(0,1.02,0),(0,.12,0),(-.13,.10),.06),
    'haul': Motion('band',(.96,1.35),(0,.05,.05),(0,.23,1.0),(1.15,-.35),-1.16),
    'catch': Motion('band',(2.46,1.6),(0,1.16,-.36),(0,-.22,-.37),(-1.26,-.60),-.69),
    'wall': Motion('band',(1.2,.72),(0,.22,0),(0,.72,0),(4.4,1.14),.14),
    'bracewall': Motion('band',(1.83,1.04),(0,1.01,0),(0,.10,0),(.14,.12),-.08),
    'tap': Motion('iron',(.61,1.40),(-.23,.32,0),(.72,-.28,.53),(.58,.18),-1.64),
    'nick': Motion('iron',(.84,1.26),(0,.93,-.41),(0,.42,-.28),(1.08,.64),.82),
    'flange': Motion('iron',(2.16,.78),(-.91,.76,0),(2.12,.44,.21),(2.1,.58),-2.4),
    'wind': Motion('band',(1.96,1.48),(0,1.02,0),(0,.36,0),(-.87,-.56),1.5),
    'hammer': Motion('iron',(.83,1.84),(-.36,.64,0),(.64,-.72,.71),(.67,.49),-1.36),
    'split': Motion('iron',(1.12,1.78),(0,1.20,-.43),(0,-.69,-.31),(1.30,.16),-.62),
}

STAGES = {
    'bracepost': [('release','brace',.75),('target','post',.82),('held','coil',6)],
    'warp-haul': [('release','haul',.64),('target','catch',.83)],
    'lockwall': [('release','wall',1.08),('held','bracewall',8)],
    'wedge-tap': [('release','tap',.58),('target','nick',.68)],
    'flange-break': [('release','flange',.88)],
    'last-rivet': [('cast','wind',.75),('release','hammer',.72),('target','split',.86)],
}


def sprites(folder):
    for name in ('iron','band','spark'):
        image = Image.new('RGBA',(256,256))
        draw = ImageDraw.Draw(image)
        if name == 'band':
            for start,stop in ((6,139),(152,286),(300,351)):
                draw.arc((20,45,236,211),start,stop,fill='#dd8d37',width=14)
                draw.arc((23,48,233,208),start,stop,fill='#ffecae',width=4)
            for angle in (.18,.35,2.75,4.60):
                x,y=128+104*cos(angle),128+80*sin(angle)
                draw.line((x-5,y-8,x+5,y+8),fill='#fff3b2',width=5)
        elif name == 'iron':
            # A swept wedge, interrupted at the ferrule, with two thin afterimages.
            draw.polygon([(45,220),(57,159),(98,93),(203,24),(151,91),(92,191)],fill='#e6a254')
            draw.line([(45,220),(63,159),(103,94),(203,24)],fill='#fff6c8',width=8)
            draw.line([(64,218),(116,171),(165,92)],fill='#ffca7d',width=5)
            draw.line([(89,221),(143,173),(170,132)],fill='#c47432',width=4)
        else:
            draw.polygon([(128,21),(144,106),(173,129),(144,142),(126,235),(110,143),(81,129),(111,111)],fill='#ffde91')
            draw.ellipse((116,108,138,149),fill='#fff7da')
        bloom = image.filter(ImageFilter.GaussianBlur(8))
        bloom.alpha_composite(image)
        bloom.resize((128,128),Image.Resampling.LANCZOS).save(folder/(name+'.png'))


def properties(mapping):
    return [f'{key} = {json.dumps(value)}' for key, value in mapping.items()]


def effect(stage, mode, life):
    m = MOVES[mode]
    held = stage=='held'
    lines = properties({'life':life,'speed':0})
    def component(kind, sprite, duration, fade_in, fade_out, offset, velocity):
        lines.extend(['','[[part]]',*properties(dict(kind=kind,address='clamp',blend=['src_alpha','one'],
            frames=[f'{PREFIX}/{sprite}.ktx2'],frame_rate=0,life=duration,fade_in=fade_in,fade_out=fade_out,
            offset=offset,velocity=velocity))])

    velocity=[v/life for v in m.travel]
    if not held:
        component('billboard','spark',life*.70,.03,life*.30,m.offset,velocity)
        lines.extend(['[part.billboard]',*properties(dict(board_count=1,width=.75,height=1.3,grow=[.85,1.24],
                      turn_axis=[0,0,1],turn_rate=m.spin/life))])
    # The held band uses a narrow profile and an illuminated seam. It follows
    # the wearer through the status attachment while the onset dies away.
    component('billboard',m.sprite,life,.16 if held else .035,.18 if held else .17,m.offset,velocity)
    lines.extend(['[part.billboard]',*properties(dict(board_count=1,width=m.size[0],height=m.size[1],
                  grow=[v/life for v in m.growth],turn_rate=m.spin/life,turn_axis=[0,0,1]))])
    if not held:
        component('particle','spark',life*.48,.005,.12,m.offset,velocity)
        lines.extend(['[part.particle]',*properties(dict(max_particles=32,no_thinning=True,emit='spread',
            burst=8,emit_interval=.062,size_min=.07,size_max=.18,life_min=.15,life_max=.31,
            box_min=[-.12,-.08,-.09],box_max=[.12,.10,.09],emit_direction=[0,1,0],
            spread=105 if mode in ('brace','wall','post') else 158,speed=2.9,gravity=2.3,
            grow=[-.13,-.13],keys=['#fff5bfff','#ffc272ed','#ce6d3299','#a6522200']))])
    return '\n'.join(lines)+'\n'


def build():
    package = ROOT/'package'
    fx = package/PREFIX
    icons = package/'ui/icons/electives/warrior'
    cues = package/'sound/electives/warrior'
    for folder in (fx,icons,cues):
        folder.mkdir(parents=True,exist_ok=True)
    sprites(fx)
    for name,(mark,notes) in MARKS.items():
        icon(insignia(mark,*PALETTE),PALETTE[0]).save(icons/(name+'.png'))
        sound(cues/(name+'.wav'), ([(1,.85),(1.53,.29),(2.77,.21),(4.13,.14)],.004,.56),notes)
        for stage,mode,life in STAGES[name]:
            (fx/f'{name}-{stage}.effect.toml').write_text(finish('warrior', name, stage, effect(stage,mode,life)))


if __name__=='__main__':
    build()
