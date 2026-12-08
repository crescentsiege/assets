"""The line boat at work: two cyclic sound beds, a ferryman's air and four calls."""
from pathlib import Path
import sys,wave
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reach'))
from audio import RATE,TAU,band_noise,note,put,write,PACKAGE

def ambience(name,seconds,seed):
    rng=np.random.default_rng(seed);t=np.arange(seconds*RATE)/RATE
    bus=np.zeros((len(t),2));quay=name=='hollow-piles'
    for ch in range(2):
        motion=.72+.22*np.sin(TAU*(3*t/seconds+.09*ch))
        bus[:,ch]=band_noise(len(t),90 if quay else 410,760 if quay else 2180,seed+ch)*motion*.035
    for i in range(11 if quay else 16):
        length=rng.uniform(.42,1.6) if quay else rng.uniform(.28,1.0)
        n=round(RATE*length);s=np.arange(n)/RATE
        wavelet=band_noise(n,280 if quay else 1500,2300 if quay else 5700,seed+21+i)*np.sin(np.pi*s/length)**2
        put(bus,wavelet,i*seconds/(11 if quay else 16)+rng.uniform(-.31,.31),rng.uniform(-.85,.85),.043)
    for i,at in enumerate((2.1,5.8,8.7,13.2,16.4)):
        s=np.arange(round(RATE*.62))/RATE
        if quay:
            pitch=(121,95,156)[i%3]
            call=(np.sin(TAU*pitch*s)+.48*np.sin(TAU*pitch*2.72*s))*np.exp(-17*s)*np.minimum(1,850*s)
        else:
            call=np.sin(TAU*((1620+95*i)*s+42*np.sin(4*s)))*np.sin(np.pi*np.minimum(1,s/.62))**3
        put(bus,call,at,.63*np.cos(i),.065 if quay else .028)
    finish_loop('sound/ambience/sedge',name,bus,.47)
def finish_loop(folder,name,bus,peak):
    # A short lull across the splice also survives Opus encoder pre-skip.
    n=1680;f=(.5-.5*np.cos(np.linspace(0,np.pi,n)))[:,None]
    bus[:n]*=f;bus[-n:]*=f[::-1]
    write(folder,name,bus,peak)
def score():
    beat=.75
    chords=((50,57,62,65),(53,57,60,65),(48,55,60,64),(46,53,58,62),
            (50,57,62,65),(55,58,62,67),(45,52,57,64),(50,57,62,65))
    tune=((69,65,62),(65,67,69),(67,64,60),(62,65,70),
          (69,72,74),(70,67,62),(64,61,57),(62,65,62))
    bus=np.zeros((round(24*4*beat*RATE),2))
    for bar in range(24):
        chord=chords[bar%8];phrase=bar//8;start=bar*4*beat
        def play(key,at,hold,voice,pan,gain):
            put(bus,note(key,hold,beat,voice),start+at*beat,pan,gain)
        play(chord[0]-12,0,3.4,'viol',-.34,.12)
        for i,at in enumerate((0,.65,1.5,2.02,2.78,3.48)):
            play(chord[(0,2,1,3,2,1)[i]],at,.56,'lute',-.46,.13)
        for i,(at,hold) in enumerate(((.22,1.14),(1.69,.56),(2.55,1.05))):
            play(tune[bar%8][i]+(0,0,-12)[phrase],at,hold,'reed' if phrase!=1 else 'viol',.31,.21)
        if phrase==1 or phrase==2 and bar%2==0:
            play(chord[1]+12,1.16,.68,'bell',-.12,.047)
            play(chord[2]+12,3.12,.70,'reed',-.25,.071)
    for gap,gain in ((.16,.10),(.27,.052)):
        bus+=np.roll(bus[:,::-1],round(gap*RATE),axis=0)*gain
    finish_loop('music/sedge','three-notches',bus,.72)
def cues():
    folder=PACKAGE/'sound/sedge';folder.mkdir(parents=True,exist_ok=True)
    patterns={'rope-bite':(.69,[(0,142,.14),(.13,211,.10),(.26,172,.16)]),
              'gunwale-knock':(.78,[(0,96,.23),(.22,149,.19)]),
              'spur-whistle':(1.12,[(0,837,.31),(.35,1109,.40)]),
              'gauge-chime':(1.54,[(0,493,.48),(.18,738,.53),(.45,987,.49)])}
    for name,(length,notes) in patterns.items():
        t=np.arange(round(length*RATE))/RATE;mix=np.zeros(len(t))
        for at,hz,release in notes:
            age=np.maximum(0,t-at);env=(1-np.exp(-age/(.032 if name=='spur-whistle' else .002)))*np.exp(-age*4/release)
            tone=np.sin(TAU*hz*age+.09*np.sin(33*age))+.36*np.sin(TAU*hz*(2.79 if name=='gauge-chime' else 2.14)*age)
            if name=='rope-bite':tone+=.6*np.sin(78*age)*np.sin(TAU*hz*3.7*age)
            mix+=tone*env
        mix*=np.clip((length-t)/.03,0,1)
        with wave.open(str(folder/(name+'.wav')),'wb') as w:
            w.setparams((1,2,RATE,0,'NONE','uncompressed'));w.writeframes(np.rint(mix*(23600/max(abs(mix)))).astype('<i2').tobytes())
if __name__=='__main__':
    ambience('hollow-piles',20,871);ambience('sedge-wind',24,896);score();cues()
