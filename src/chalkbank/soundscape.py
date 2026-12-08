"""White Cut in seven-beat phrases, the exposed chalk fall and the kiln's sheltered draught."""
from pathlib import Path
import sys,wave
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/reach'))
from audio import RATE, TAU, PACKAGE, put,write,band_noise,note

CALLS={'chain-fall':(340,.68),'weigh-pan':(470,.52),'kiln-tick':(700,.42),'bench-wire':(318,.79),
       'burrow-snuffle':(183,.53),'forefoot-scrape':(219,.64),'burrow-squeak':(341,.42),'burrow-sigh':(185,.76),
       'hart-breath':(108,.82),'rack-clash':(164,.67),'hart-call':(234,.72),'hart-fall':(92,.98)}
def loop(folder,name,bus,peak):
    # Ease into a quiet crossing so the decoder's start and end filters agree.
    ramp=np.sin(np.linspace(0,np.pi/2,864))**2
    taper=np.concatenate((np.zeros(144),ramp))[:,None]
    bus[:len(taper)]*=taper
    bus[-len(taper):]*=taper[::-1]
    write(folder,name,bus,peak)

def ceramic(pitch):
    t=np.arange(round(.72*RATE))/RATE
    return np.minimum(1,t*700)*sum(g*np.exp(-t*k)*np.sin(TAU*pitch*r*t) for r,g,k in [(1,.65,6),(2.63,.26,9.2),(4.31,.13,15)])*(1-t/.72)
def beds():
    for kiln,seconds in [(False,24),(True,28)]:
        rng=np.random.default_rng(210+kiln);t=np.arange(seconds*RATE)/RATE
        bus=np.zeros((len(t),2))
        for ch in (0,1):
            wind=band_noise(len(t),85 if kiln else 430,710 if kiln else 3600,157+ch+kiln*4)
            bus[:,ch]=wind*(.026+.011*np.cos(TAU*t/seconds*3+ch*.3))
            if kiln:bus[:,ch]+=.007*np.sin(TAU*76*t+.21*ch)*(.6+.4*np.sin(TAU*t*2/seconds))
        for i in range(15 if kiln else 31):
            sec=rng.uniform(0,seconds)
            if kiln:sound=ceramic(rng.uniform(530,720))*.3
            else:
                s=np.arange(round(.23*RATE))/RATE;sound=band_noise(len(s),900,4900,211+i)*np.sin(np.pi*s/.23)**2*np.exp(-13*s)
            put(bus,sound,sec,rng.uniform(-.85,.85),.055)
        loop('sound/ambience/chalkbank','kiln-draught' if kiln else 'loose-chalk',bus,.42)
def score():
    beat=.6;bus=np.zeros((84*RATE,2))
    phrase=[(0,0,1.4),(2,3,.72),(3,7,1.7),(5,5,.78),(6,2,.72)]
    for bar in range(20):
        root=(50,53,48,45,50)[bar%5];at=bar*7*beat
        for i,(offset,interval,length) in enumerate(phrase):
            shift=(0,0,2,-2)[bar//5]
            if bar%5==4 and i>2:continue
            put(bus,note(root+12+shift+interval,length,beat,'lute'),at+offset*beat,-.28,.13)
        for off,pitch in [(0,root-5),(3.5,root),(5.5,root+7)]:
            put(bus,ceramic(440*2**((pitch-69)/12)),at+off*beat,.36,.17)
        put(bus,note(root-12,5.7,beat,'viol'),at+.12,.12,.065)
        if bar%5 in (2,4):put(bus,note(root+7,2.6,beat,'lute'),at+4*beat,.55,.10)
    loop('music/chalkbank','white-cut',bus,.69)
def cues():
    dest=PACKAGE/'sound/chalkbank';dest.mkdir(exist_ok=True,parents=True)
    for i,(name,(pitch,seconds)) in enumerate(CALLS.items()):
        t=np.arange(round(seconds*RATE))/RATE
        grit=band_noise(len(t),130 if i>3 else 600,3100+100*i,973+i)
        if i<4 or name=='rack-clash':
            v=sum(g*np.sin(TAU*pitch*r*t)*np.exp(-k*t/seconds) for r,g,k in [(1,.75,3),(1.91,.36,5.4),(3.36,.23,7.7)])
            v+=.4*grit*np.exp(-10*t/seconds)
        else:
            f=pitch*(1+.29*np.sin(pi*t/seconds)-.37*t/seconds)
            phase=TAU*np.cumsum(f)/RATE
            v=.54*grit+.56*np.sin(phase)+.22*np.sin(2*phase)
            if name=='forefoot-scrape':v=grit*(.35+.65*np.cos(2*TAU*t/seconds)**2)
        v*=np.minimum(1,t/.012)*np.maximum(0,1-t/seconds)**1.4
        with wave.open(str(dest/(name+'.wav')),'wb') as f:
            f.setparams((1,2,RATE,0,'NONE','not compressed'));f.writeframes(np.rint(v/np.max(abs(v))*20500).astype('<i2').tobytes())
pi=np.pi
if __name__=='__main__':beds();score();cues()
