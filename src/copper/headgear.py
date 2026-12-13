"""The ore hoist, double sluice, sample balance and pump paddles."""
from math import cos, sin, pi
from fittings import spar, OAK, IRON, BRONZE, ROPE, SLATE, PAINT


def spindle(m,x,y,z,r,d):
    spar(m,(x,y,z-d),(x,y,z+d),.77*r,OAK,12)
    for side in (-1,1):
        e = z+side*d
        spar(m,(x,y,e-.05),(x,y,e+.05),r,BRONZE,12)
        spar(m,(x,y,e-.14),(x,y,e+.14),.27*r,IRON,9)


def hoist(m):
    for side in (-1,1):
        x = side*.98
        for z in (-.89,.89):
            m.box(x,-.35,z,.22,5.31,.23,OAK)
            for h in (.45,2.15,4.11):
                m.box(x,h,z,.29,.16,.27,IRON)
            spar(m,(x,3.69,z),(x*.21,4.75,z),.089,BRONZE,5)
        spar(m,(x,1.4,.88),(x,2.68,-.88),.091,OAK,5)
        m.box(x,4.73,0,.24,.27,2.28,OAK)
        m.box(0,4.61,side*.79,2.71,.27,.24,OAK)
        m.box(0,.34,side*.73,2.2,.19,.31,OAK)
    spindle(m,0,4.51,0,.46,.21)
    spar(m,(0,4.51,-.93),(0,4.51,.93),.083,IRON)
    yield
    for side in (-1,1):
        x = side*.39
        spar(m,(x,3.56,0),(x,4.51,0),.037,ROPE,6)
        spar(m,(x,3.56,0),(side*.49,3.39,0),.05,IRON,5)
    m.loft([(3.02,0,0,.36,.36),(3.43,0,0,.58,.58)],9,PAINT)
    for h,r in ((3.08,.43),(3.41,.61)):
        m.loft([(h,0,0,r,r),(h+.065,0,0,r,r)],9,BRONZE)
    for j in range(8):
        a = j*pi/4
        m.loft([(2.92,.69*cos(a),.69*sin(a),.32,.33),
                (3.04+.23*sin(a*3),.69*cos(a),.69*sin(a),.17,.16)],6,SLATE)
    yield


def wheel(m):
    spindle(m,0,1.96,0,.37,.49)
    for i in range(16):
        angle = i*pi/8
        def point(a,r,z):
            return (r*cos(a),1.96+r*sin(a),z)
        for z in (-.365,.365):
            spar(m,point(angle,1.47,z),point(angle+pi/8,1.47,z),.072,IRON,5)
        board = [point(angle+(r-1.24)*.28,r,z) for r,z in
                 ((1.24,-.41),(1.81,-.41),(1.81,.41),(1.24,.41))]
        m.simple_face(board,PAINT)
        m.simple_face(board[::-1],PAINT)
        spar(m,board[1],board[2],.067,OAK,5)
    yield


def gate(m):
    for x in (-2.8,0,2.8):
        m.box(x,4.98,0,.26,1.83,.27,OAK)
        for z in (-.81,.81):
            spar(m,(x,5.62,0),(x,5.91,z),.07,BRONZE,5)
        m.loft([(6.49,x,0,.31,.31),(7.12,x,0,.045,.045)],6,BRONZE)
    for side in (-1,1):
        for j in range(13):
            x = (j-6)*.56
            def tile(u,v):
                return (x+u,6.63-.72*v,side*1.19*v)
            face = [tile(-.28,0),tile(.28,0),tile(.28,1),tile(-.28,1)]
            for p in (face,face[::-1]):
                m.simple_face(p,PAINT if j%3 else BRONZE)
        m.box(0,5.83,side*1.19,7.52,.14,.15,OAK)
    yield
    for x,y in ((-1.4,1.9),(1.4,3.27)):
        spindle(m,x,5.45,0,.4,.29)
        for z in (-.36,.36):
            for i in range(3):
                m.box(x,.55+i*.57,z,2.31,.127,.17,IRON)
            spar(m,(x,y,z),(x,5.43,z),.061,ROPE,6)
    yield


def balance(m):
    for x in (-1,1):
        m.box(x,.91,0,.11,1.74,.13,OAK)
        spar(m,(x,2.04,0),(x*.5,2.62,0),.066,IRON,5)
    m.box(0,2.54,0,2.47,.16,.21,OAK)
    m.box(0,1.82,0,.11,.84,.11,IRON)
    spar(m,(-.78,1.93,0),(.78,2.36,0),.074,BRONZE)
    for x,h in ((-.69,1.92),(.69,2.32)):
        for dx in (-.21,.21):
            spar(m,(x,h,0),(x+dx,h-.39,0),.023,ROPE,4)
        m.loft([(h-.51,x,0,.14,.14),(h-.38,x,0,.26,.26)],8,PAINT)
    yield


def fit(m,key):
    fixture = {"ore-hopper":hoist,"pump-wheel":wheel,"splitter-gate":gate,"sample-bench":balance}
    if key in fixture:
        yield from fixture[key](m)
