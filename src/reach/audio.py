"""Original stereo ambiences and two cyclic scores for Bellwater Reach."""
from pathlib import Path
import sys,struct
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from assetlib import PACKAGE

RATE=48000
TAU=2*np.pi

def put(bus,mono,seconds,pan,gain):
    """Mix across the loop boundary, including the release of the final note."""
    start=round(seconds*RATE)%len(bus)
    length=min(len(bus)-start,len(mono))
    for ch,factor in enumerate((np.cos((pan+1)*np.pi/4),np.sin((pan+1)*np.pi/4))):
        bus[start:start+length,ch]+=mono[:length]*(gain*factor)
        if length<len(mono):
            bus[:len(mono)-length,ch]+=mono[length:]*(gain*factor)

def band_noise(n,low,high,seed):
    freq=np.fft.rfftfreq(n,1/RATE)
    rng=np.random.default_rng(seed)
    spectrum=np.fft.rfft(rng.standard_normal(n))
    gain=np.exp(-np.maximum(0,freq-high)**2/(high*.40)**2)
    gain*=1-np.exp(-(freq/max(1,low))**2)
    noise=np.fft.irfft(spectrum*gain,n=n)
    return noise/np.std(noise)

def write(folder,name,bus,peak):
    # A short cyclic crossfade carries the local waveform slope through sample zero.
    length=2400
    t=np.arange(length)/length
    end=bus[-length:].copy()
    start=bus[:length].copy()
    join=.5*(start[0]+end[-1])
    bus[:length]=start+(join-start[0])*(1-t[:,None])**3
    bus[-length:]=end+(join-end[-1])*t[:,None]**3
    bus[-1]=bus[0]
    pcm=np.rint(bus*(32767*peak/np.max(np.abs(bus)))).astype("<i2")
    def chunk(tag,data): return tag+struct.pack("<I",len(data))+data+(b'\0' if len(data)%2 else b'')
    sampler=struct.pack("<15I",0,0,round(1e9/RATE),60,0,0,0,1,0,0,0,0,len(bus)-1,0,0)
    payload=b"WAVE"+chunk(b"fmt ",struct.pack("<HHIIHH",1,2,RATE,RATE*4,4,16))+chunk(b"smpl",sampler)+chunk(b"data",pcm.tobytes())
    path=PACKAGE/folder/(name+".wav");path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(b"RIFF"+struct.pack("<I",len(payload))+payload)

def ambience(name,seconds,seed):
    rng=np.random.default_rng(seed)
    n=RATE*seconds;t=np.arange(n)/RATE
    bus=np.zeros((n,2))
    ranges={"market-green":(100,720),"beech-canopy":(450,3200),"lake-margin":(120,1950),"hollow-stone":(38,435)}
    low,high=ranges[name]
    for ch in range(2):
        air=band_noise(n,low,high,seed+ch)
        motion=.55+.25*np.sin(TAU*t/seconds*3+ch*.33)+.13*np.cos(TAU*t/seconds*7-.5)
        bus[:,ch]=air*motion*.023
    if name=="beech-canopy":
        for i in range(13):
            dur=rng.uniform(.12,.34); s=np.arange(round(RATE*dur))/RATE
            hz=rng.uniform(1650,2800)
            bird=np.sin(TAU*(hz*s+480*s*s/dur)+1.24*np.sin(TAU*7*s))*np.sin(np.pi*s/dur)**2
            put(bus,bird,rng.uniform(0,seconds),rng.uniform(-.85,.85),rng.uniform(.022,.048))
    elif name=="lake-margin":
        for i in range(8):
            dur=rng.uniform(.7,1.4);s=np.arange(round(RATE*dur))/RATE
            wash=band_noise(len(s),800,4800,seed+10+i)*np.sin(np.pi*s/dur)**3
            put(bus,wash,i*seconds/8+rng.uniform(-.15,.15),rng.uniform(-.8,.8),.048)
    elif name=="market-green":
        for i,at in enumerate((.9,1.28,3.72,5.3,5.70,8.65,10.90)):
            s=np.arange(RATE//2)/RATE; hz=(179,235,157)[i%3]
            wood=(np.sin(TAU*hz*s)+.48*np.sin(TAU*hz*2.73*s))*np.exp(-s*27)*np.minimum(1,s*850)
            put(bus,wood,at,-.52+.11*(i%4),.072)
        s=np.arange(RATE*2)/RATE
        bell=(np.sin(TAU*615*s)+.30*np.sin(TAU*1662*s))*np.exp(-s*2.6)*np.minimum(1,s*390)
        put(bus,bell,6.8,.6,.045)
    else:
        for i,at in enumerate((.4,2.7,6.13,6.67,9.8,11.4)):
            s=np.arange(RATE)/RATE
            droplet=np.sin(TAU*(680*s+24*(1-np.exp(-s*22))))*np.exp(-s*19)*np.minimum(1,s*470)
            for delay,gain in ((0,.1),(.14,.037),(.31,.018)):
                put(bus,droplet,at+delay,.62*np.cos(i+12*delay),gain)
    write("sound/ambience/reach",name,bus,.45)

def note(midi,beats,beat,voice):
    f=440*2**((midi-69)/12)
    gate=beats*beat
    tail={"lute":.67,"reed":.19,"viol":.45,"bell":1.45,"drum":.24}[voice]
    s=np.arange(round(RATE*(gate+tail)))/RATE
    phase=TAU*f*s
    if voice=="lute":
        sound=sum(np.sin(phase*h)*np.exp(-s*(2+h*.90))/h**.85 for h in range(1,7))
        env=np.minimum(1,s/.004)
    elif voice=="bell":
        sound=sum(np.sin(phase*h)*g*np.exp(-s*k) for h,g,k in ((1,1,2.1),(2.4,.32,3.9),(3.95,.16,5)))
        env=np.minimum(1,s/.008)
    elif voice=="reed":
        vib=phase+.075*np.sin(TAU*4.8*s)
        sound=np.sin(vib)+.21*np.sin(2*vib)+.16*np.sin(3*vib)
        env=np.minimum(1,s/.09)*(.89+.10*np.sin(TAU*3.2*s))
    elif voice=="viol":
        vib=phase+.048*np.sin(TAU*4.1*s)
        sound=sum(np.sin(vib*h+.11*h)*(.63**(h-1))/h**.55 for h in range(1,7))
        env=np.minimum(1,s/.24)*(.92+.075*np.sin(TAU*2.1*s))
    else:
        sound=np.sin(phase+6*(1-np.exp(-35*s)))+.19*np.sin(phase*2.16)
        env=np.minimum(1,s/.004)*np.exp(-s*13)
    release=np.exp(-5*np.maximum(0,s-gate)/tail)
    return sound*env*release*np.clip((gate+tail-s)*100,0,1)

def score(name,beat,bars,melody,dark):
    total=round(RATE*beat*4*len(bars))
    bus=np.zeros((total,2))
    for i,chord in enumerate(bars):
        down=i*4*beat
        def play(n,at,length,voice,pan,gain):
            put(bus,note(n,length,beat,voice),down+at*beat,pan,gain)
        play(chord[0]-12,0,3.63,"viol",-.14,.15)
        play(chord[2]-12,.10,3.52,"viol",.26,.07)
        picking=(0,2,1,2,3,2) if dark else (0,1,2,3,1,2)
        for k,(at,idx) in enumerate(zip((.03,.76,1.47,2.03,2.76,3.49),picking)):
            play(chord[idx],at,.62,"lute",-.58+.12*(k%2),.12 if dark else .16)
        for n,at,duration in melody[i%len(melody)]:
            play(n,at,duration,"viol" if dark else "reed",.29,.20)
        if i>=len(bars)//2:
            # A higher answering phrase enters on the return, then leaves room for the cadence.
            if i%4 in (1,2):
                play(chord[1]+12,1.75,.68,"reed" if dark else "bell",-.39,.064)
                play(chord[0]+12,3.25,.55,"reed" if dark else "lute",-.32,.059)
            if i%4==3:
                play(chord[1]-12,2.75,1.04,"viol",.37,.081)
        if dark:
            for at in ((0,2.70) if i%2 else (0,1.5,3.0)):play(37,at,.25,"drum",-.05,.18)
        elif i%4==0:
            play(chord[2]+12,3,.44,"bell",.48,.07)
    dry=bus.copy()
    for seconds,level in ((.079,.113),(.151,.073),(.231,.043),(.323,.029)):
        bus+=np.roll(dry[:,::-1],round(RATE*seconds),axis=0)*level
    write("music/reach",name,bus,.75)

def main():
    for i,(name,seconds) in enumerate((("market-green",12),("beech-canopy",16),("lake-margin",14),("hollow-stone",12))):
        ambience(name,seconds,81+i*17)
    village=[(50,57,62,66),(55,59,62,67),(52,55,59,66),(45,52,61,64),
             (50,57,62,66),(47,54,59,62),(55,59,62,69),(45,52,57,64)]
    air=[[(69,.35,.85),(66,1.5,.65),(64,2.5,1.1)],[(67,0,1.6),(66,2,.69),(62,3,.65)],
         [(64,.5,1.2),(71,2.25,.85)],[(69,0,1.6),(64,2.45,1.15)],
         [(66,0,.75),(69,1,1.5),(74,3,.67)],[(71,.2,1.5),(66,2.1,1.0)],
         [(67,0,.65),(69,.8,.75),(71,2,1.42)],[(69,0,1.48),(62,2.15,1.35)]]
    score("lanterns-on-the-green",.75,village*2,air,False)
    ridge=[(47,54,59,62),(43,50,55,62),(50,57,62,65),(45,52,57,64),
           (47,54,59,62),(46,53,58,65),(43,50,55,62),(42,49,58,61)]
    call=[[(66,0,1.8),(62,2.5,.9)],[(62,.4,2.7)],[(65,.3,1.36),(69,2.24,1.30)],
          [(64,0,2.48)],[(62,.25,1.4),(59,2.15,1.4)],[(65,0,2.8)],
          [(62,.6,1.19),(55,2.45,1.03)],[(58,0,1.33),(61,2.3,1.18)]]
    score("under-the-watchfires",.65,ridge*2,call,True)
if __name__=="__main__":main()
