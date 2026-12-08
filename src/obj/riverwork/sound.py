"""Secondary stereo beds for the dyer's green and the line-boat landing."""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"reach"))
from audio import RATE, TAU, band_noise, put, write


def yard(zone):
    dye = zone == "bellwater"
    seconds = 17 if dye else 23
    bus = np.zeros((RATE * seconds, 2))
    rng = np.random.default_rng(172 if dye else 239)
    # Cloth lifted and dropped over a rail, or a swash running under the punt.
    for i, at in enumerate((.8, 4.1, 5.7, 9.3, 13.6) if dye else (.7, 5.1, 10.9, 14.3, 20.4)):
        length = rng.uniform(.38,.81) if dye else rng.uniform(1.2,2.4)
        t = np.arange(round(RATE*length))/RATE
        fold = np.sin(np.pi*t/length)**2
        noise = band_noise(len(t), 550 if dye else 190, 3900 if dye else 2150, 1720+i)
        pulse = fold*(.74+.26*np.cos(TAU*t/length*(2 if dye else 1)))
        pan = rng.uniform(-.7,.7)
        put(bus, noise*pulse, at, pan, .11)
        if dye:
            # Two pegs touch with unequal weight as the cloth settles.
            tail = np.arange(round(.28*RATE))/RATE
            for delay,pitch,level in ((.21,513,.13),(.31,356,.068)):
                peg = np.sin(TAU*pitch*tail)*np.exp(-31*tail)*np.minimum(1,tail*670)
                put(bus, peg, at+length+delay, pan, level)
        else:
            tail = np.arange(round(.82*RATE))/RATE
            creak = np.sin(TAU*(152*tail+27*tail**2)+.7*np.sin(TAU*7*tail))
            put(bus, creak*np.sin(np.pi*tail/.82)**3, at+.45, -pan, .045)
    write("sound/ambience/riverwork", "dyers-rail" if dye else "punt-at-line", bus, .15 if dye else .19)


if __name__=="__main__":
    yard(sys.argv[1])
