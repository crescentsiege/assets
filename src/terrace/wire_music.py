"""The Common Mark, slow answering voices and the wind on the survey wires."""
from pathlib import Path
import sys,wave
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src/chalkbank'))
from soundscape import RATE,TAU,PACKAGE,loop,band_noise,note,put
CALLS={'datum-tap':(.47,469),'float-bump':(.72,188),'wire-pluck':(1.21,586),'outlet-bell':(2.25,221),
       'heron-call':(.94,660),'bill-jab':(.35,418),'wing-beat':(.63,314),'heron-fall':(.82,254),
       'drake-draw':(1.22,87),'crest-spray':(1.42,142),'drake-click':(.58,190),'drake-settle':(1.62,77)}
def beds():
    for wire,sec,k in ((True,26,'wind-on-wire'),(False,32,'outlet-surge')):
        t=np.arange(RATE*sec)/RATE;bus=np.zeros((len(t),2))
        for ch in (0,1):
            swell=.54+.20*np.cos(TAU*3*t/sec+ch*.3)+.14*np.sin(TAU*5*t/sec)
            bus[:,ch]=band_noise(len(t),415 if wire else 63,2800 if wire else 980,841+ch+wire*2)*swell*.059
            if wire:
                for f,m in ((361,.009),(543,.006),(728,.003)):bus[:,ch]+=m*np.sin(TAU*f*t+ch*.29)*swell**2
            else:bus[:,ch]+=.011*np.sin(TAU*61*t+.33*ch)*swell
        loop('sound/ambience/terrace',k,bus,.42)
def score():
    beat=.8;bus=np.zeros((96*RATE,2));line=(0,3,5,7,3,0,2,-2,0,5,3,0)
    for i in range(24):
        at=i*5*beat;root=(48,43,46,48)[i//6];pitch=root+line[i%12]
        put(bus,note(pitch,3.8,beat,'viol'),at,-.38,.16)
        put(bus,note(pitch+7+(2 if i%4==2 else 0),2.65,beat,'reed'),at+1.75*beat,.39,.103)
        if i%3==1:put(bus,note(root-12,3.6,beat,'viol'),at+.15,.02,.079)
        if i in (0,6,12,22):put(bus,note(root+12,2.1,beat,'bell'),at+3.6*beat,-.14,.047)
    loop('music/terrace','the-common-mark',bus,.68)
def cues():
    folder=PACKAGE/'sound/terrace';folder.mkdir(exist_ok=True,parents=True)
    for i,(name,(sec,f)) in enumerate(CALLS.items()):
        t=np.arange(round(sec*RATE))/RATE;n=band_noise(len(t),95 if i>=8 else 620,3400 if i<8 else 2000,744+i)
        if i<4:v=sum(a*np.sin(TAU*f*r*t)*np.exp(-k*t/sec) for r,a,k in ((1,.75,3.6),(2.38,.26,5.1),(3.74,.17,8)))+.19*n*np.exp(-10*t/sec)
        elif i<8:
            phase=TAU*f*(t+.045*np.sin(2*np.pi*t/sec));v=(.62*np.sin(phase)+.16*np.sin(phase*2))*(.74+.26*np.sin(38*t))+.30*n
        else:v=.59*np.sin(TAU*f*(t-.20*t*t/sec)+1.7*np.sin(27*t))+.57*n*(.32+.68*np.sin(np.pi*t/sec)**2)
        v*=np.minimum(t/.012,1)*np.maximum(0,1-t/sec)**1.35
        with wave.open(str(folder/(name+'.wav')),'wb') as w:
            w.setparams((1,2,RATE,0,'NONE','not compressed'));w.writeframes(np.int16(v/max(abs(v))*21000).tobytes())
if __name__=='__main__':beds();score();cues()
