"""The Divided Measure, open-bank field recordings synthesized in stereo, and three herald signals."""
from pathlib import Path
import sys
import wave

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "chalkbank"))
from soundscape import PACKAGE, RATE, TAU, band_noise, loop, note, put


def score():
    beat = .8125
    bus = np.zeros((104 * RATE, 2))
    # A drum call leaves the last half of each bar to the two bowed answers.
    # The middle eight trade registers. The final eight thin towards the return.
    roots = (38, 38, 41, 36, 34, 38, 36, 33)
    answers = ((0, 7, 5), (3, 5, 0), (7, 10, 7), (5, 3, 2),
               (7, 5, 0), (0, 3, 7), (5, 0, -2), (7, 2, 0))
    for bar in range(32):
        section, phrase = divmod(bar, 8)
        root = roots[phrase]
        at = 4 * bar * beat
        for offset, velocity in [(0, .31), (1.5, .13)]:
            if offset and section == 3 and phrase >= 4:
                continue
            put(bus, note(root - 4, .19, beat, 'drum'), at + offset*beat, -.16, velocity)
        put(bus, note(root, 2.7, beat, 'viol'), at+.07, -.42, .14)
        offsets = (1.25, 2.5, 3.25)
        for k, degree in enumerate(answers[phrase]):
            if section in (0, 3) and k == 1:
                continue
            pitch = root + (24 if section == 2 else 12) + degree
            voice = note(pitch, (.92, .36, .62)[k], beat, 'viol')
            put(bus, voice, at + offsets[k]*beat, .32, .17)
            put(bus, voice, at + offsets[k]*beat+.083, -.54, .031)
        if section in (1, 2):
            put(bus, note(root+19, .5, beat, 'lute'), at+beat*.75, -.22, .079)
        if phrase in (2, 6) and section != 3:
            put(bus, note(root+7, 1.6, beat, 'viol'), at+2*beat, -.57, .092)
    loop('music/front', 'the-divided-measure', bus, .33)


def ring(t, hz, modes):
    return sum(gain*np.sin(TAU*hz*ratio*t)*np.exp(-decay*t) for ratio,gain,decay in modes)


def beds():
    for south, name, seconds in [(False,'across-the-muster',28),(True,'chain-in-the-cut',30)]:
        n = seconds*RATE
        t = np.arange(n)/RATE
        bus = np.zeros((n,2))
        common = band_noise(n, 80 if south else 130, 580 if south else 900, 810)
        for ch in range(2):
            wind = band_noise(n, 230, 1830 if south else 1250, 811+ch)
            gust = (.58+.21*np.sin(TAU*t/seconds*2+.4*ch)+.12*np.cos(TAU*t/seconds*5))
            bus[:,ch] = gust*(.043*common+.039*wind)
        if south:
            for i,at in enumerate((1.6, 2.1, 6.9, 11.8, 12.1, 17.7, 20.3, 20.6, 26.4)):
                s=np.arange(round(.62*RATE))/RATE
                link=ring(s, 183+8*(i%3), [(1,1,10),(2.63,.62,13),(5.41,.26,18)])
                put(bus,link*np.minimum(1,s*510),at,.55*np.cos(i*.81),.073)
        else:
            for i,at in enumerate((.9,1.55,4.85,8.5,9.14,12.2,16.1,20.55,21.23,25.7)):
                distant=note(33+i%3,.23,1,'drum')
                put(bus,distant,at,-.55,.10)
                put(bus,distant,at+.26,.62,.032)
            for i,at in enumerate((3.3,10.7,18.2,22.9)):
                s=np.arange(RATE)/RATE
                wash=band_noise(RATE,700,2380,830+i)*np.sin(np.pi*s)**2
                put(bus,wash,at,.63*np.cos(i),.045)
        loop('sound/ambience/front',name,bus,.18)


def cues():
    destination = PACKAGE/'sound/front'
    destination.mkdir(parents=True, exist_ok=True)
    for name,seconds in [('accord-bells',1.58),('dominion-bronze',1.73),('clan-seal',1.17)]:
        t=np.arange(round(seconds*RATE))/RATE
        mono=np.zeros_like(t)
        if name=='accord-bells':
            attacks=[(0,764,1),(.18,959,.71),(.37,1144,.80)]
            modes=[(1,1,3.8),(2.02,.34,5.6),(3.73,.22,8.2),(5.32,.10,10)]
        elif name=='dominion-bronze':
            attacks=[(0,237,.85),(.36,224,1)]
            modes=[(1,1,3.6),(1.52,.51,4.1),(2.79,.42,5.8),(4.13,.22,8.3)]
        else:
            attacks=[(.025,112,1),(.10,347,.28)]
            modes=[(1,1,6.8),(1.81,.75,9),(3.84,.54,12),(6.54,.28,17)]
            mono+=.95*band_noise(len(t),580,4100,846)*np.exp(-t*52)*np.minimum(1,t*650)
        for at,hz,gain in attacks:
            s=t[t>=at]-at
            mono[t>=at]+=gain*ring(s,hz,modes)*np.minimum(1,s*670)
        mono*=np.clip((seconds-t)/.09,0,1)**2
        peak={'accord-bells':.53,'dominion-bronze':.64,'clan-seal':.60}[name]
        pcm=np.rint(mono*(peak*32767/max(abs(mono)))).astype('<i2')
        with wave.open(str(destination/(name+'.wav')),'wb') as wav:
            wav.setparams((1,2,RATE,0,'NONE','not compressed'))
            wav.writeframes(pcm.tobytes())


if __name__=='__main__':
    score()
    beds()
    cues()
