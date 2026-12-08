"""Lights Across Peat: a bowed six-beat call and a staggered reed reply over the lamps."""
from pathlib import Path
import sys,wave
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src/chalkbank'))
from soundscape import loop,put,band_noise,note,TAU,RATE,PACKAGE
CALLS={'wick-click':(.36,820),'cane-creak':(.78,184),'bottle-chime':(.93,672),'float-knock':(.47,130),
       'gnat-wings':(.63,276),'gnat-dart':(.46,387),'gnat-recoil':(.38,422),'gnat-fall':(.75,211),
       'fenback-throat':(1.21,85),'fenback-splash':(.94,114),'fenback-grunt':(.60,108),'fenback-sink':(1.32,71)}
def beds():
    for submerged,name,sec in ((False,'pool-crickets',26),(True,'under-the-boards',30)):
        t=np.arange(RATE*sec)/RATE;bus=np.zeros((len(t),2));rng=np.random.default_rng(772+submerged)
        for ch in (0,1):bus[:,ch]=band_noise(len(t),80 if submerged else 650,450 if submerged else 2800,81+ch)*(.018+.004*np.cos(TAU*t/sec+ch))
        for i in range(40 if submerged else 95):
            k=rng.uniform(.085,.52);s=np.arange(int(k*RATE))/RATE;pitch=rng.uniform(280,750) if submerged else rng.uniform(2300,3600)
            phase=TAU*pitch*s
            if submerged:wavelet=np.sin(phase+1.8*np.sin(s*90))*np.exp(-8*s/k)+.13*band_noise(len(s),200,1200,i)
            else:wavelet=(np.sin(phase)+.16*np.sin(phase*2))*np.maximum(0,np.sin(TAU*s*rng.uniform(17,29)))**2
            put(bus,wavelet*np.sin(np.pi*s/k)**2,rng.uniform(0,sec),rng.uniform(-.9,.9),rng.uniform(.019,.049))
        loop('sound/ambience/fen',name,bus,.38)
def score():
    beat=.625;bus=np.zeros((90*RATE,2))
    for i in range(24):
        root=(50,48,53,45,48,50)[i%6];at=i*6*beat
        put(bus,note(root-12,4.9,beat,'viol'),at,-.31,.17)
        put(bus,note(root-5,2.2,beat,'viol'),at+3.65*beat,.24,.085)
        trans=(0,2,0,-2)[i//6]
        for j,(off,interval,dur) in enumerate(((1.5,7,.68),(2.4,10,1.18),(4.45,5,1.15))):
            if not (i%6==5 and j>0):put(bus,note(root+12+interval+trans,dur,beat,'reed'),at+off*beat,.40,.083)
        if i%3==0:put(bus,note(root+19,1,beat,'bell'),at+.28,-.58,.037)
    loop('music/fen','lights-across-peat',bus,.64)
def calls():
    folder=PACKAGE/'sound/fen';folder.mkdir(exist_ok=True,parents=True)
    for i,(key,(sec,f)) in enumerate(CALLS.items()):
        t=np.arange(round(sec*RATE))/RATE
        if i<4:
            v=sum(np.sin(TAU*f*r*t)*g*np.exp(-6*t/sec) for r,g in ((1,.7),(2.14,.37),(3.66,.18)))
            v+=.24*band_noise(len(t),410,3460,38+i)*np.exp(-18*t/sec)
        elif i<8:
            freq=f*(1+.22*np.sin(np.pi*t/sec)-.33*t/sec)
            phase=TAU*np.cumsum(freq)/RATE
            v=(np.sin(phase)+.44*np.sin(2*phase)+.21*np.sin(4*phase))*(.72+.28*np.cos(50*t))
        else:
            v=np.sin(TAU*f*t+2.8*np.sin(TAU*t/sec))*(.45+.25*np.cos(29*t))+band_noise(len(t),80,1560 if i==9 else 640,90+i)*(.8 if i==9 else .3)
        v*=np.minimum(t/.012,1)*np.maximum(0,1-t/sec)**1.6
        with wave.open(str(folder/(key+'.wav')),'wb') as w:
            w.setparams((1,2,RATE,0,'NONE','not compressed'));w.writeframes(np.int16(v/np.max(abs(v))*21000).tobytes())
if __name__=='__main__':beds();score();calls()
