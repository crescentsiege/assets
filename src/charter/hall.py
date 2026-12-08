"""Lockkeeper's Hall. The two aisles meet at an open, south-facing charter door."""
from craft import *
from finishes import plaster,postal_horn,shell
from shapes import WOOD,ROOF,PLASTER,STONE,WINDOW,CLOTH
MAT='obj/blocking/village/building-materials.ktx2'
GROUP='charter'
WALLS=[(-4.15,0,.30,6.4),(4.15,0,.30,6.4),(0,-3.05,8.0,.30),
       (-2.74,3.05,2.57,.30),(2.74,3.05,2.57,.30)]
def walls(m):
    for x,z,w,d in WALLS:m.box(x,-.65,z,w,3.67,d,PLASTER)
def collision(m):
    for x,z,w,d in WALLS:m.box(x,-.65,z,w,3.67,d,WOOD)

def hall(m):
    walls(m)
    for s in (-1,1):
        gable=[(-4.55,2.9,s*3.5),(4.55,2.9,s*3.5),(0,5.03,s*3.5)][::s]
        m.simple_face(gable,PLASTER)
        m.simple_face([(x,y,z-.10*s) for x,y,z in reversed(gable)],PLASTER)
        roof=[(0,5.15,-3.66),(0,5.15,3.66),(s*4.72,2.87,3.66),(s*4.72,2.87,-3.66)][::s]
        m.face(roof,ROOF)
        m.face([(x,y-.12,z) for x,y,z in reversed(roof)],WOOD)
    yield
    for x,z,w,d in WALLS:
        m.box(x,-.70,z,w+.10,.96,d+.10,STONE)
        m.box(x,2.66,z,w+.10,.31,d+.10,WOOD)
    for z in (-3.17,3.17):
        for x in (-4.14,-1.4,1.4,4.14):m.box(x,.08,z,.21,2.94,.24,WOOD)
        m.box(0,2.84,z,8.64,.27,.29,WOOD)
        for s in (-1,1):spar(m,(0,4.96,z),(s*4.38,2.96,z),.14,WOOD,6)
    yield
    for z in (-2.9,0,2.9):
        m.box(0,2.99,z,8.27,.19,.22,WOOD)
        for s in (-1,1):
            spar(m,(s*2.85,2.99,z),(s*4.0,1.96,z),.13,WOOD,6)
            if z!=0:m.box(s*4.27,1.06,z*.52,.16,1.22,1.13,WINDOW)
    for s in (-1,1):m.box(s*2.78,1.09,3.22,1.13,1.17,.09,WINDOW)
    for z in (-3.28,3.28):
        for x in (-2.78,2.78):
            m.box(x,1.61,z,1.17,.09,.09,WOOD);m.box(x,1.08,z,.09,1.18,.09,WOOD)
    yield

def desk(m):
    m.box(0,.73,0,2.62,.18,.88,WOOD)
    for x in (-1.09,1.09):m.box(x,0,0,.23,.74,.66,WOOD)
    yield
    m.box(0,.19,-.24,2.22,.19,.19,WOOD)
    m.box(-.46,.91,0,.68,.08,.48,CLOTH)
    for x in (.60,.89):m.loft([(.91,x,0,.11,.11),(1.01,x,0,.12,.12),(1.02,x,0,.045,.045),(1.22,x,0,.053,.053)],8,STONE)
    yield
def pigeonholes(m):
    m.box(0,0,-.20,1.7,1.88,.14,WOOD)
    for y in (0,.58,1.15,1.76):m.box(0,y,0,1.83,.12,.65,WOOD)
    yield
    for x in (-.85,-.28,.28,.85):m.box(x,0,0,.09,1.84,.62,WOOD)
    for j in range(7):
        x=(j%3-1)*.57;m.box(x,.12+j//3*.58,.09,.35,.11+.05*(j%2),.35,CLOTH)
    yield
def board(m):
    m.box(0,1.13,0,1.82,1.35,.15,WOOD)
    for x in (-.74,.74):m.box(x,0,0,.16,2.64,.2,WOOD)
    yield
    for j in range(5):
        m.box(-.59+j*.29,1.32+(j%2)*.24,.093,.24,.57,.044,PLASTER)
    m.box(0,2.40,0,2.05,.16,.39,ROOF)
    yield

def placard(m):
    m.box(0,0,0,1.42,1.42,.12,0)
    for x in (-.61,.61):
        for y in (.10,1.2):m.box(x,y,.062,.06,.06,.03,0)
    yield
def build():
    f=folder('obj/blocking/charter');ui=folder('ui/charter')
    emblem('seal',(34,78,74),(230,198,134)).save(f/'charter-seal.png')
    postal_horn().save(f/'post-horn.png')
    plaster(f/'limewash.png')
    shell(f/'lockkeepers-hall.glb',hall,collision,WALLS,MAT)
    for name,fn,w,h,d in [('charter-desk',desk,2.62,.9,.88),('letter-press',pigeonholes,1.83,1.88,.65),('roll-of-names',board,2.05,2.52,.38)]:
        export(GROUP,name,fn,lambda m:m.box(0,0,0,w,h,d,WOOD),MAT,BuildingSurface())
    # Hang both faces as part of the room, using placements on its actual front and rear walls.
    for name in ('charter-seal','post-horn'):
        export(GROUP,name,placard,lambda m:m.box(0,0,0,1.42,1.42,.12,0),f'obj/blocking/charter/{name}.ktx2',FullSheet())
    atlas=Image.new('RGB',(192,32))
    for i,mark in enumerate(('keys','reed','key','parcel','seal','rank')):
        glyph=emblem(mark,(40,64,65),(239,206,135),32)
        atlas.paste(glyph,(32*i,0))
        glyph.save(ui/(mark+'.png'))
    atlas.save(ui/'charter-marks.png')
    for name,notes,seconds,grain,decay in [
        ('charter-stamp',[(0,87,1),(.063,241,.45)],.43,1.4,18),
        ('parcel-seal',[(0,381,.6),(.14,171,1),(.19,540,.33)],.63,.84,13),
        ('rank-notice',[(0,548,.62),(.15,731,.81),(.32,916,1)],1.24,.06,6.5)]:
        cue(GROUP,name,notes,seconds,grain,decay)
if __name__=='__main__':build()
