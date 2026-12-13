"""Crosswind on the broken signal line and its answering five-beat field song."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/chalkbank'))
from soundscape import RATE, TAU, band_noise, loop, note, put


def hollow_mast():
    seconds = 32
    t = np.arange(seconds*RATE)/RATE
    field = np.zeros((len(t), 2))
    gust = (.53 + .25*np.cos(TAU*3*t/seconds) + .16*np.cos(TAU*7*t/seconds+.7))
    for channel, delay in enumerate((0, .12)):
        field[:, channel] = .063*gust*band_noise(len(t), 130, 1180, 271+channel)
        # Air crossing the staggered holes makes two short rising whistles.
        for start, pitch in ((4.7, 308), (18.4, 389), (27.1, 323)):
            u = np.clip((t-start-delay)/2.3, 0, 1)
            envelope = np.sin(np.pi*u)**4
            phase = TAU*(pitch*t + 4.6*np.sin(TAU*.51*t))
            field[:, channel] += .014*envelope*(np.sin(phase)+.18*np.sin(2*phase))
    grains = np.random.default_rng(388)
    for i, start in enumerate((2.2, 8.3, 12.8, 20.1, 24.5, 29.7)):
        for j in range(3):
            length = .07 + grains.uniform(0, .09)
            u = np.arange(round(length*RATE))/RATE
            scrape = band_noise(len(u), 560+j*150, 2500, 420+3*i+j)
            put(field, scrape*np.sin(np.pi*u/length)**2,
                start + j*.13, (-.72 if i%2 else .67), .018/(1+j))
    loop('sound/ambience/bellglass', 'hollow-mast', field, .35)


def last_wire():
    beat = .75
    bars = 24
    field = np.zeros((round(bars*5*beat*RATE), 2))
    # Three notes ask the same question in successive registers. The answer
    # begins a beat late until the final pair of bars sounds in unison.
    for bar in range(bars):
        root = (50, 53, 48, 45)[(bar//3)%4]
        start = bar*5*beat
        motif = ((0, 0, .83), (1, 5, .66), (2.5, 2, 1.37))
        for when, step, hold in motif:
            put(field, note(root+step, hold, beat, 'lute'), start+when*beat, -.43, .18)
        if bar%3 != 0:
            delay = .16 if bar>=22 else .83
            put(field, note(root+9, 1.7, beat, 'reed'), start+(1+delay)*beat, .37, .078)
            put(field, note(root+7, .8, beat, 'reed'), start+(3+delay)*beat, .34, .06)
        if bar%3 == 0:
            put(field, note(root-12, 3.8, beat, 'viol'), start+.08, -.02, .104)
        if bar in (2, 8, 14, 20, 23):
            put(field, note(root+14, 1, beat, 'bell'), start+3.25*beat, .16, .044)
    loop('music/bellglass', 'after-the-last-wire', field, .62)


if __name__ == '__main__':
    hollow_mast()
    last_wire()
