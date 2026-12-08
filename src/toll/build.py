"""Build one class's icon, stage bundles and signature cues from its toll-yard designs."""
import importlib
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import body_effects
from paint import insignia, frame, icon

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/fx'))
from road_style import finish
from motion import bundle, flight_halo, soft_sprite

# Reuse the reviewed A3 emitter trajectories and arrival behaviour.
MOTION={'ground':'ward','sweep':'edge','burst':'shards','rise':'petals','focus':'bead','flight':'prism'}
RATE=48000


def sound(path,voice,notes):
    """A struck or blown attack followed by a distinct pitched answer."""
    length=max(at+hold for at,hz,hold in notes)+.07
    t=np.arange(round(length*RATE))/RATE
    signal=np.zeros_like(t)
    harmonics,attack,noise=voice
    rng=np.random.default_rng(sum(map(ord,path.stem)))
    raw=rng.normal(size=len(t))
    breath=np.convolve(raw,np.ones(9)/9,'same')-np.convolve(raw,np.ones(49)/49,'same')
    for i,(at,hz,hold) in enumerate(notes):
        age=np.maximum(0,t-at)
        env=(1-np.exp(-age/attack))*np.exp(-3.7*age/hold)*np.clip((hold-age)/.025,0,1)
        pitch=2*np.pi*hz*(age+.011*(1-np.exp(-age/.034)))
        tone=sum(g*np.sin(pitch*ratio+.12*np.sin(28*age)) for ratio,g in harmonics)
        signal+=env*(tone+noise*breath)*(1-.07*i)
    pcm=np.rint(signal*(.72*32767/max(abs(signal)))).astype('<i2')
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,RATE,0,'NONE','not compressed'))
        out.writeframes(pcm.tobytes())


def build(role):
    design=importlib.import_module(role)
    prefix=f'fx/toll/{role}'
    fx=ROOT/'package'/prefix
    icons=ROOT/'package/ui/icons/toll'/role
    cues=ROOT/'package/sound/toll'/role
    for p in (fx,icons,cues):p.mkdir(parents=True,exist_ok=True)
    for name,(colour,core,mark,stages,notes) in design.ART.items():
        glyph=insignia(mark,colour,core)
        if notes:
            icon(glyph,colour).save(icons/(name+'.png'))
            sound(cues/(name+'.wav'),design.VOICE,notes)
        body_scale=name in getattr(design,'BODY_SCALE',())
        if body_scale:
            colour,core=body_effects.PALETTES[role]
        for stage,mode,life in stages:
            stem=name+'-'+stage
            cat=MOTION[mode]
            plane='ground' if mode=='ground' else 'billboard'
            for i in range(10):
                frame(glyph,mode,colour,core,i/9).save(fx/f'{stem}-{i}.png')
            # Each stage carries the skill palette through its additive halo, hot core and motes.
            text=bundle(prefix,name,stage,cat,plane,1.48,life,0.,(colour,core))
            if mode=='flight':
                speed=13 if role=='rogue' else 10 if name=='spillway-jet' else 11
                text=text.replace('speed = 9\n',f'speed = {speed}\n',1)
            text=text.replace(f'{prefix}/{cat}-',f'{prefix}/{stem}-')
            for original in ('bloom','ring-light','mote-0'):
                text=text.replace('/'+original+'.ktx2','/'+name+'-'+original+'.ktx2')
            # The halo has a single frame for its entire envelope.
            chunks=text.split('[[part]]')
            chunks[1]='\n'.join('frame_rate = 0' if line.startswith('frame_rate =') else line
                                 for line in chunks[1].split('\n'))
            if body_scale:
                body_effects.apply(fx,prefix,name,stage,life,(colour,core),chunks)
            (fx/(stem+'.effect.toml')).write_text(finish(role, name, stage, '[[part]]'.join(chunks)))
            if mode=='ground':
                y,x=np.mgrid[-1:1:128j,-1:1:128j]
                ring=soft_sprite(colour);ring.putalpha(Image.fromarray(np.uint8(155*np.exp(-((np.hypot(x,y)-.63)/.17)**2))))
                ring.save(fx/(name+'-ring-light.png'))
            elif mode=='flight':
                flight_halo(colour).save(fx/(stem+'-halo.png'))
            else:soft_sprite(colour).save(fx/(name+'-bloom.png'))
        mote=Image.new('RGBA',(128,128));pen=ImageDraw.Draw(mote)
        pen.polygon([(64,7),(84,66),(64,119),(47,65)],fill=colour)
        pen.polygon([(64,13),(68,64),(61,99),(54,62)],fill=core)
        mote.save(fx/(name+'-mote-0.png'))


if __name__=='__main__':build(sys.argv[1])
