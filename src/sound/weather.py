"""Two seamless stereo beds for the Bellwater rain and snow presets."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"reach"))
from audio import RATE,TAU,band_noise,write,put
def build():
    for name,seed in (("rain",6291),("snow-wind",7013)):
        seconds=8 if name=="rain" else 12;n=RATE*seconds
        rng=np.random.default_rng(seed);t=np.arange(n)/RATE
        stereo=np.zeros((n,2))
        for ch in range(2):
            if name=="rain":
                stereo[:,ch]=.16*band_noise(n,850,6500,seed+ch)*(.81+.11*np.sin(TAU*t/seconds+ch*.3))
            else:
                gust=.44+.32*np.sin(TAU*t/seconds+ch*.3)+.13*np.cos(2*TAU*t/seconds-.71)
                stereo[:,ch]=gust*(.26*band_noise(n,52,720,seed+ch)+.095*band_noise(n,440,1850,seed+4+ch))
        if name=="rain":
            for j in range(146):
                q=np.arange(round(RATE*.035))/RATE;hz=rng.uniform(650,2410)
                drop=np.sin(TAU*(hz*q+3500*q*q))*np.exp(-161*q)*(1-np.exp(-780*q))
                put(stereo,drop,rng.uniform(0,seconds),rng.uniform(-1,1),rng.uniform(.05,.18))
        write("sound/ambience/weather",name,stereo,.66)
if __name__=="__main__":build()
