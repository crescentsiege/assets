"""Four original workshop one-shots at 48 kHz. Times and frequencies are in seconds and Hz."""
from pathlib import Path
import sys,wave
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from assetlib import PACKAGE

RATE=48000


def strike(t,start,partials,decay):
    age=np.maximum(0,t-start)
    attack=1-np.exp(-age/.0014)
    out=np.zeros_like(t)
    for i,(hz,gain) in enumerate(partials):
        out+=gain*np.sin(2*np.pi*hz*age)*np.exp(-age*(1+i*.34)/decay)
    return out*attack


def build():
    rng=np.random.default_rng(7413)
    lengths={'ferrule-pickup':.43,'tempering':1.04,'quenching':1.32,'proof-stamp':.62}
    dest=PACKAGE/'sound/ferry';dest.mkdir(parents=True,exist_ok=True)
    for name,duration in lengths.items():
        t=np.arange(round(duration*RATE))/RATE
        if name=='ferrule-pickup':
            bell=[(1471,.63),(2388,.28),(3404,.13)]
            sig=strike(t,0,bell,.068)+.48*strike(t,.074,bell,.083)
        elif name=='tempering':
            partials=[(414,.72),(712,.45),(1781,.36),(2699,.24)]
            sig=sum(g*strike(t,at,partials,.17) for at,g in [(0,1),(.23,.69),(.53,.91)])
        elif name=='quenching':
            noise=rng.normal(size=len(t))
            hiss=np.convolve(noise,np.ones(4)/4,'same')-np.convolve(noise,np.ones(24)/24,'same')
            sig=hiss*(1-np.exp(-t/.024))*np.exp(-t/.33)*(.91+.13*np.cos(55*t+np.sin(93*t)))
            for at in (.18,.33,.42,.61,.75):
                sig+=.15*strike(t,at,[(1090,.55),(821,.48)],.029)
        else:
            sig=strike(t,0,[(117,.92),(231,.49),(492,.27)],.045)
            sig+=.60*strike(t,.065,[(936,.74),(1478,.37),(2087,.14)],.13)
        sig*=np.clip((duration-t)/.04,0,1)
        pcm=np.rint(sig/max(abs(sig))*.76*32767).astype('<i2')
        with wave.open(str(dest/(name+'.wav')),'wb') as out:
            out.setparams((1,2,RATE,0,'NONE','not compressed'))
            out.writeframes(pcm.tobytes())


if __name__=='__main__':
    build()
