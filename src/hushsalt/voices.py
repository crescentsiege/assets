"""Record the skaters' dry heel chatter and the lanterns' hollow, beating chimes."""
from pathlib import Path
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RATE = 48000
TAU = 2*np.pi
DEST = ROOT/'package/sound/hushsalt'


def breath_noise(rng, count, low, high):
    spectrum = np.fft.rfft(rng.normal(size=count))
    f = np.fft.rfftfreq(count, 1/RATE)
    window = np.minimum(np.clip((f-low)/110,0,1), np.clip((high-f)/300,0,1))
    signal = np.fft.irfft(spectrum*window,n=count)
    return signal / max(np.max(np.abs(signal)), .01)


def skater(rng, t, gestures):
    signal = np.zeros_like(t)
    grit = breath_noise(rng, len(t), 790, 4300)
    rasp = breath_noise(rng, len(t), 210, 1080)
    for start, duration, pitch, gain in gestures:
        age = np.maximum(t-start,0)
        phase = pitch*age + .27*pitch*duration*(1-np.exp(-age/duration))
        cycle = (.5+.5*np.cos(TAU*(15*age+8*age**2)))**3
        envelope = np.minimum(age/.012,1)*np.exp(-4.8*age/duration)
        signal += gain*envelope*(.48*grit*cycle+.43*rasp+.21*np.sin(TAU*phase))
    return signal


def lantern(t, notes):
    signal = np.zeros_like(t)
    for start, pitch, decay, gain in notes:
        age = np.maximum(t-start,0)
        bloom = (1-np.exp(-age/.017)) * np.exp(-age/decay)
        for ratio, weight in ((1,.64),(1.009,.28),(2.37,.18),(3.61,.085),(5.09,.04)):
            signal += gain*weight*bloom*np.sin(TAU*pitch*ratio*age)*np.exp(-age*(ratio-1)*1.23)
    return signal


def write(name, seconds, peak, seed, gestures, singer):
    t = np.arange(round(seconds*RATE))/RATE
    if singer:
        signal = lantern(t, gestures)
    else:
        signal = skater(np.random.default_rng(seed), t, gestures)
    envelope = np.minimum(t/.006,1)*np.clip((seconds-t)/.068,0,1)**2
    signal *= envelope
    samples = np.int16(np.rint(signal*(32767*peak/max(abs(signal)))))
    with wave.open(str(DEST/(name+'.wav')), 'wb') as out:
        out.setparams((1,2,RATE,0,'NONE','not compressed'))
        out.writeframes(samples.astype('<i2').tobytes())


def build():
    DEST.mkdir(parents=True,exist_ok=True)
    skitters = [
        ('webbed-breath',.73,.31,[(.03,.34,106,.70),(.35,.29,97,.47)]),
        ('heel-rasp',.72,.68,[(.02,.15,174,.50),(.14,.16,182,.69),(.25,.38,143,1.0)]),
        ('comb-click',.42,.53,[(.03,.17,218,1.0),(.13,.14,143,.58)]),
        ('pads-fold',.95,.59,[(.02,.28,121,.8),(.21,.34,93,.65),(.43,.39,74,.43)]),
        ('pad-slide',.81,.57,[(.01,.29,135,1.0),(.13,.39,102,.64),(.36,.35,72,.4)])]
    for i,(name,seconds,peak,gestures) in enumerate(skitters):
        write(name,seconds,peak,7641+i,gestures,False)
    chorus = [
        ('bell-breath',1.06,.30,[(.02,318,.30,.67),(.18,477,.24,.33)]),
        ('petal-stroke',1.12,.69,[(.02,425,.24,.7),(.09,634,.20,.6),(.17,319,.31,1.0)]),
        ('chime-tap',.65,.56,[(.015,748,.16,.85),(.04,527,.12,.50)]),
        ('choir-fall',1.31,.61,[(.01,603,.23,.68),(.17,468,.29,.8),(.36,314,.30,.85)]),
        ('choir-ebbs',1.19,.58,[(.02,518,.24,.70),(.16,391,.25,.62),(.31,281,.26,.77)])]
    for name,seconds,peak,notes in chorus:
        write(name,seconds,peak,0,notes,True)


if __name__=='__main__':
    build()
