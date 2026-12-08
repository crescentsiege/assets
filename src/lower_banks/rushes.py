"""A repeating south-bank bed of low wash, papery rushes and three reed knocks."""
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/sedge'))
from music import RATE, TAU, band_noise, put, finish_loop

def build():
    seconds=24
    t=np.arange(seconds*RATE)/RATE
    bus=np.zeros((len(t),2))
    for side in range(2):
        motion=.74+.16*np.cos(TAU*(2*t/seconds+.08*side))+.09*np.cos(TAU*5*t/seconds)
        bus[:,side]=.050*band_noise(len(t),80,700,341+side)*motion
    rng=np.random.default_rng(343)
    for i in range(22):
        length=rng.uniform(.3,1.9)
        local=np.arange(round(RATE*length))/RATE
        grass=band_noise(len(local),1100,4600,370+i)*np.sin(np.pi*local/length)**2
        put(bus,grass,i*seconds/22,rng.uniform(-.86,.86),rng.uniform(.017,.048))
    for i,at in enumerate((4.8,12.7,21.4)):
        local=np.arange(RATE//3)/RATE
        knock=np.sin(TAU*(640+70*i)*local)*np.exp(-local*28)*np.minimum(1,local*350)
        put(bus,knock,at,(-.6,.2,.7)[i],.048)
    finish_loop('sound/ambience/lower-banks','south-bank-rushes',bus,.41)
if __name__=='__main__':build()
