"""Water on Copper and the resonant pump and settling-pan sound fields."""
from pathlib import Path
import sys,wave
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src/chalkbank'))
from soundscape import loop,put,band_noise,note,TAU,RATE,PACKAGE,ceramic
CALLS={'pan-drip':(.48,646),'wheel-clack':(.56,175),'splitter-chime':(1.18,459),'hopper-dump':(.90,126),
       'crab-skit':(.45,286),'crab-brace':(.69,211),'crab-chip':(.37,442),'crab-fold':(.68,131),
       'shelf-huff':(.81,90),'plate-roll':(1.17,107),'scale-knock':(.51,151),'shelf-fall':(1.42,73)}
def beds():
    for pump,seconds,key in ((False,24,'settling-trickle'),(True,28,'pump-resonance')):
        t=np.arange(seconds*RATE)/RATE;bus=np.zeros((len(t),2));rng=np.random.default_rng(901+pump)
        for c in (0,1):
            if pump:
                bus[:,c]=.035*np.sin(TAU*69*t+.43*c)*(.67+.33*np.cos(TAU*16*t/seconds))+.021*band_noise(len(t),100,670,902+c)
                bus[:,c]+=.008*np.sin(TAU*207*t+.73*c)
            else:bus[:,c]=band_noise(len(t),700,3900,904+c)*(.036+.009*np.cos(TAU*3*t/seconds+.7*c))
        for j in range(22 if pump else 98):
            sec=rng.uniform(0,seconds);wavelet=ceramic(rng.uniform(115,154) if pump else rng.uniform(710,1060))
            put(bus,wavelet,sec,rng.uniform(-.9,.9),rng.uniform(.010,.035))
        loop('sound/ambience/copper',key,bus,.41)
def score():
    beat=.6;bus=np.zeros((90*RATE,2))
    for i in range(25):
        root=(47,50,45,52,47)[i%5];at=i*6*beat
        for off,k in [(0,0),(2.5,7),(4.5,3)]:
            put(bus,note(root-12+k,.64,beat,'lute'),at+off*beat,-.27,.25)
        for off,k in ((.5,12),(1.75,19),(3.5,15),(5.25,10)):
            if i%5==4 and off>3:continue
            f=440*2**((root+k+(0,2,-2,0,5)[i//5]-69)/12)
            put(bus,ceramic(f),at+off*beat,.40 if k%2 else -.43,.14)
        if i%5 in (1,3):put(bus,note(root+5,2.9,beat,'reed'),at+2.4*beat,.2,.072)
    loop('music/copper','water-on-copper',bus,.67)
def calls():
    folder=PACKAGE/'sound/copper';folder.mkdir(exist_ok=True,parents=True)
    for i,(k,(sec,f)) in enumerate(CALLS.items()):
        t=np.arange(round(sec*RATE))/RATE;grit=band_noise(len(t),80 if i>7 else 510,750 if i>7 else 3700,852+i)
        if i<4:
            v=sum(g*np.sin(TAU*f*r*t)*np.exp(-d*t/sec) for r,g,d in ((1,.82,4),(2.46,.42,6),(3.61,.16,8)))
            v+=grit*(.9 if i==3 else .14)*np.exp(-8*t/sec)
        elif i<8:v=(.58*grit+.42*np.sin(TAU*f*t))*(.23+.77*np.maximum(np.cos(TAU*t*(4+i*.31)/sec),0)**4)
        else:v=.53*grit+.62*np.sin(TAU*(f*t-.26*f*t*t/sec)+2.2*np.sin(t*21))*(.8+.2*np.cos(31*t))
        v*=np.minimum(t/.012,1)*np.maximum(0,1-t/sec)**1.3
        with wave.open(str(folder/(k+'.wav')),'wb') as target:
            target.setparams((1,2,RATE,0,'NONE','not compressed'));target.writeframes(np.int16(v/max(abs(v))*20900).tobytes())
if __name__=='__main__':beds();score();calls()
