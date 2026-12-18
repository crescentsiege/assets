"""Fit Mara Senn's storm cape, tarred ferry hat and marked sounding stave."""
from pathlib import Path
from math import pi,sin
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'npc'))
import residents,workwear,garments
from sculpt import fixed

def fit(key,body):
    workwear.FITS[key]=(.98,1.06,1.03,.07,57)
    return workwear.fit(key,body)

def dress(w,key):
    def loft(name,joint,rings,n=16,detail=2.4):
        w.loft(rings,n,name,fixed(joint),detail=detail)
    def tube(name,joint,points,n=10):
        w.tube(points,n,name,fixed(joint),2.7)
    w.slot='upper'
    # A sleeveless waxed shoulder cape is short enough to clear the sculling arm.
    loft('storm-cape',9,[(1.15,0,0,.255,.176),(1.27,0,0,.30,.18),
                         (1.37,0,0,.275,.151),(1.45,0,0,.113,.103)],20)
    loft('waist-belt',1,[(.945,0,0,.186,.147),(.992,0,0,.185,.147)],16)
    # Close the left hand around the same axis as the stave. All grip surfaces
    # carry the hand_l weight, including the thumb opposite the four fingers.
    hand = 14
    w.slot='hands'
    w.slots['hands'][:] = [p for p in w.slots['hands'] if p.rest[...,0].mean() < 0]
    loft('palm',hand,[(.856,.342,.030,.027,.026),(.884,.341,.025,.031,.036),
                      (.910,.335,.005,.028,.027),(.935,.332,0,.025,.024)],12)
    for i in range(4):
        y=.892-i*.013
        tube('finger',hand,[(.358,y,.027,.011,.010),(.371,y,.054,.010,.009),
                            (.356,y-.003,.073,.009,.008),(.340,y-.005,.070,.007,.007)],8)
    tube('finger',hand,[(.323,.904,.018,.014,.013),(.320,.893,.047,.013,.012),
                        (.328,.886,.072,.011,.011),(.346,.879,.077,.009,.009)],8)
    for patch in w.slots['hands']:
        if patch.material=='finger':
            patch.limit=1
    def stave(y,r):
        return (.348+.115*(y-.876),y,.054+.035*(y-.876),r,r)
    w.slot='upper'
    tube('sounding-oak',hand,[stave(.045,.018),stave(.876,.020),stave(1.55,.022),stave(1.64,.032)])
    tube('brass',hand,[stave(.028,.019),stave(.115,.021)])
    for y in (.43,.62,.75,1.04,1.21,1.40,1.55):
        tube('brass',hand,[stave(y,.026),stave(y+.018,.026)],8)
        w.slots['upper'][-1].limit=1
    w.slot='hair'
    loft('oilskin-hat',11,[(1.713,0,.006,.183,.153),(1.731,0,-.003,.202,.169),
                           (1.75,0,0,.118,.105),(1.827,0,-.015,.097,.087),(1.842,0,-.015,.071,.065)],20)
    loft('hat-binding',11,[(1.748,0,0,.122,.109),(1.772,0,-.004,.113,.105)],16)

def silk_hem(s, t, rest, n):
    # Five white reed heads and the red binding on Sen's cottage.
    # Work a spray at the breast and another between the shoulders.
    x, y, z = np.moveaxis(rest, -1, 0)
    dye = np.array([37, 111, 63])
    shade = .85 + .13*np.cos(2*pi*(6*s+.13*t)) + .12*n[...,1] + .08*n[...,2]
    cloth = dye*shade[...,None]

    def thread(colour, distance):
        coverage = np.clip(.5-distance*330, 0, 1)
        cloth[:] += (np.array(colour)-cloth)*coverage[...,None]

    hem = np.abs(y-1.182)
    thread((88,45,24), hem-.021)
    thread((244,181,72), hem-.016)
    thread((142,57,29), hem-.008)
    thread((255,239,171), hem+.021*np.abs(np.sin(40*pi*s))-.007)

    for tip, height in [(-.115,1.331), (.115,1.331), (-.059,1.373),
                        (.059,1.373), (0,1.404)]:
        track = tip*np.interp(y,[1.174,height-.036],[.08,1])
        stem = np.maximum(abs(x-track)-.006, np.maximum(1.187-y,y-height+.032))
        thread((243,186,75), stem)
        distance = np.hypot(x-tip, (y-height+.039)*.49)
        thread((61,38,26), distance-.025)
        thread((255,237,171), distance-.021)
        thread((255,255,242), np.hypot(x-tip+.005,(y-height+.033)*.44)-.013)
    knot = np.maximum(abs(x)-.064, abs(y-1.221-.3*abs(x))-.014)
    thread((82,31,16), knot-.005)
    thread((252,65,25), knot)
    return cloth*(.98+.047*np.cos(243*s+59*t))[...,None]


def paint(person,body,p,s,t,rest,xyz,n):
    if p.material in ('oilskin-hat','hat-binding','storm-cape','sounding-oak'):
        if p.material == 'storm-cape':
            return silk_hem(s, t, rest, n)
        if p.material == 'hat-binding':
            # A red ribbon with two lines of running stitch.
            trim = np.clip((.14-np.minimum(t,1-t))*25, 0, 1)
            trim += .29*(np.cos(124*s)>.12)
            return np.array([203,49,24])+np.clip(trim,0,1)[...,None]*[51,152,71]
        dye={'oilskin-hat':(41,83,49),'sounding-oak':(145,99,56)}[p.material]
        return np.array(dye)* (.92+.18*n[...,1]+.12*n[...,2]+.062*np.cos(41*s+3*t))[...,None]
    return garments.paint(person,body,p,s,t,rest,xyz,n)

def sound_depth(person,action,t,stance):
    if action!='read_gauge':return residents.job_motion(person,action,t,stance)
    joints,dy=residents.pose('idle',t,None);lift=sin(pi*t)**2
    joints[12]=(-.43*lift,-.17*lift);joints[13]=(-.88*lift,0)
    joints[11]=(.28*lift,.22*lift);joints[9]=(.10*lift,0)
    return joints,dy

if __name__=='__main__':
    residents.RESIDENTS['lockkeeper']=residents.Resident('Mara Senn','human_f',1580,(63,79,93),(186,147,82),(116,105,86),'read_gauge',.68)
    residents.build('lockkeeper',sys.modules[__name__],motion=sound_depth)
