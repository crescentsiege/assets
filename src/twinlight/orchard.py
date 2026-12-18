"""Orchard wall fragments, lanterns and lake outcrops around Bellrest."""
import math
import random

from landmarks import LIME, TILE, BRONZE, TIMBER, RED, BLUE, GILT, SHADE, GLOW, cloth_panel
from shapes import export


def coping(mesh,seed):
    # Dry-stone orchard walls. Alternate joints and lean the caps slightly.
    rng = random.Random(seed)
    for side in (-1,1):
        mesh.box(side*2,-.32,0,.54,1.45,.69,LIME)
        mesh.box(side*2,1.13,0,.66,.18,.79,TILE)
    mesh.box(0,-.38,0,3.6,1.2,.49,SHADE)
    yield
    for row in range(3):
        left = -1.83
        while left<1.78:
            right = left+rng.uniform(.58,1.23)
            if right>1.49:
                right = 1.83
            mesh.box((left+right)/2,row*.36-.21,0,right-left-.026,.34,rng.uniform(.53,.7),LIME)
            left = right
    for j in range(7):
        mesh.box((j-3)*.495,.85,0,.48,rng.uniform(.13,.2),.75,BRONZE if j==3 else TILE)
    yield


def light(mesh,cloth):
    # Keep the bright square above the star. Even at a distance, the
    # masonry below the banner picks up the blue-green of the roof.
    mesh.box(0,-.3,0,.87,1.55,.87,TILE)
    mesh.box(0,1.23,0,.4,2.6,.4,TIMBER)
    mesh.box(0,3.5,0,.8,1,.8,GLOW)
    mesh.loft([(4.5,0,0,.93,.93),(5.16,0,0,.16,.16)],8,TILE)
    cloth_panel(mesh,.75,1.64,0,1.06,1.55,.08,cloth)
    if cloth == BLUE:
        # Looking north from the skippers, the banner is edge-on
        # behind the post. Set a matching star into its back plate.
        mesh.box(-.224,1.59,0,.12,1.54,.87,BRONZE)
        cloth_panel(mesh,-.299,1.64,0,.042,1.44,.78,cloth)
    yield
    mesh.box(.6,3.22,0,1.82,.14,.14,BRONZE)
    for y,w in [(.16,1.03),(1.13,1.01),(3.41,1.04),(4.39,1.02)]:
        mesh.box(0,y,0,w,.15,w,BRONZE)
    for x in (-.41,.41):
        for z in (-.41,.41):
            mesh.box(x,3.43,z,.08,1.1,.08,TIMBER)
    mesh.loft([(5.09,0,0,.1,.1),(5.23,0,0,.21,.21),(5.56,0,0,.02,.02)],8,GILT)
    # Step out below the lower brass band and inset the timber socket.
    mesh.box(0,-.27,0,.99,.44,.99,SHADE)
    for y in (.30,1.05):
        mesh.box(0,y,0,.94,.09,.94,SHADE)
    mesh.box(0,1.27,0,.61,.13,.61,SHADE)
    yield


def models():
    atlas='obj/blocking/twinlight/chimes.ktx2'
    for i,name in enumerate(('pear-wall','plum-wall','apple-wall')):
        export('twinlight',name,lambda m:coping(m,810+i),
               lambda m:m.box(0,-.38,0,4.54,1.52,.68,LIME),atlas)
    for colour,name in ((RED,'ember-light'),(BLUE,'lake-light')):
        export('twinlight',name,lambda m:light(m,colour),
               lambda m:m.box(0,-.3,0,.87,4.5,.87,LIME),atlas)


def scatter(add,walk,pear,blooms,camps,soil):
    rng=random.Random(42207)
    stones=('pear-wall','plum-wall','apple-wall')
    for index,(a,b) in enumerate(((0,-1),(1,0),(0,1),(-1,0))):
        def place(name,d,t,scale,yaw,sink=0):
            x,z=256+a*d-b*t,256+b*d+a*t
            if any(abs(x-u)<17 and abs(z-v)<17 for group in camps.values() for u,v in group):
                return
            if walk[int(z),int(x)]:
                # The lamp beds extend across the inner loop. Slide each
                # stray clump along its verge onto the grass, clear of
                # the walls. The pairs follow the gates clockwise from
                # north, left and right as seen walking out of Bellrest.
                if name in blooms and soil[round(z),round(x)] == 4:
                    offsets = [(-8,7),(6,-7),(-8,6),(-9,-9)]
                    shift = offsets[index][int(t>0)]
                    x,z = x+a*shift,z+b*shift
                    assert walk[int(z),int(x)] and soil[round(z),round(x)] == 0
                add(name,x,z,scale,yaw,sink)
        for side in (-1,1):
            gate=49+(index*3)%5
            name='ember-light' if side>0 else 'lake-light'
            yaw=math.degrees(math.atan2(-a,-b))+(180 if side>0 else 0)
            # Hang the cloth west of the pole so the return camera clears it.
            if index==0 and side<0:
                yaw -= 148
            place('blocking/twinlight/'+name,gate,6.5*side,1.13,yaw)
            for j in range(3):
                d=gate+3+j*4.54
                place('blocking/twinlight/'+stones[(j+index)%3],d,8.2*side,1,
                      90 if b else 0)
            for d in (gate-6,gate+6,gate+15):
                place(rng.choice(pear),d+rng.randint(-3,3),side*rng.randint(11,16),
                      rng.uniform(1.02,1.42),rng.randrange(360))
            for j in range(3):
                place('decor/thickets/'+rng.choice(('broom','ground-rose','berry-mound')),
                      gate-4+11*j,side*7.4,rng.uniform(1.1,1.65),rng.randrange(360),.03)
            for _ in range(9):
                place(rng.choice(blooms),rng.uniform(gate-11,gate+24),side*rng.uniform(4.7,7),
                      rng.uniform(.9,1.5),rng.randrange(360),.02)

    # Off-shore stone follows the scalloped foot of the ridge. Rotate the
    # longer faces along the shore and leave openings between groups.
    for z in range(123,391,9):
        x=21+5*math.cos(z/15)+3*math.sin(z/5)
        shape=rng.choice(('tor/bluff','tor/brow','tor/pulpit','tor/slate-ladder',
                          'limescar/ice-step','limescar/undercliff','limescar/grey-fan'))
        add('blocking/'+shape,x,z,rng.uniform(1.14,1.83),rng.randrange(58,133),1.7)
        if rng.random()<.48:
            # Preserve the shore scatter sequence when moving the firs
            # to the rock caps generated by headlands.build.
            rng.uniform(1.32,2.18)
            rng.randrange(360)
    # Set rush clumps on the wet side of the sand. Flower stems stay higher.
    for z in range(124,389,6):
        start=next(x for x in range(56,135) if walk[z,x])
        if start<60:
            continue
        for offset in (-.9,1.4):
            name=rng.choice(('marsh/wick-tail','marsh/fen-flag','marsh/wax-rush',
                             'marsh/silver-bulrush','shallows/moss-cap','shallows/wet-ledge'))
            add('decor/'+name,start+offset,z+rng.uniform(-1,1),rng.uniform(1.22,1.82),rng.randrange(360),.04)
