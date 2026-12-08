from math import cos, sin, pi
from build import WOOD, HIDE, ALLOY, EDGE, stock

LEFT = False
COLOURS = ((69,48,35),(172,109,55),(133,150,124),(94,70,51))

def sculpt(m):
    stock(m,-.14,.38,.024,WOOD)
    stock(m,-.105,.094,.029,HIDE)
    # Three cast ribs leave three open sound ports around the resonating tongue.
    for i in range(3):
        a=2*pi*i/3
        rings=[(.35,.026,.031),(.39,.070,.055),(.46,.103,.039),
               (.54,.081,.037),(.58,.027,.036)]
        m.rings([(y,r*cos(a),r*sin(a),w,w) for y,r,w in rings],6,ALLOY)
    m.rings([(.36,0,0,.012,.012),(.468,0,0,.016,.016),
             (.49,0,0,.026,.026),(.51,0,0,.008,.008)],6,EDGE)
    m.rings([(.564,0,0,.060,.060),(.586,0,0,.047,.047),
             (.608,0,0,.016,.016)],6,ALLOY)
    return .35,.608
