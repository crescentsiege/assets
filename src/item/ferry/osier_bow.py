from build import WOOD, HIDE, ALLOY, EDGE, stock

LEFT = True
COLOURS = ((49,43,45),(148,101,56),(213,193,141),(172,146,95))

def sculpt(m):
    for side in (-1,1):
        rows=[(0,0,.023,.024),(.19,-.018,.037,.022),(.41,.018,.041,.019),
              (.58,.102,.033,.015),(.69,.172,.021,.012)]
        m.rings(sorted((side*y,x,0,w,d) for y,x,w,d in rows),7,WOOD)
        m.rings(sorted([(side*.68,.168,0,.022,.013),(side*.76,.196,0,.015,.010),
                        (side*.81,.162,0,.012,.008)]),6,EDGE)
        m.rings(sorted([(side*.685,.170,0,.024,.016),(side*.699,.177,0,.024,.015)]),5,ALLOY)
    stock(m,-.105,.105,.032,HIDE)
    m.rings([(-.81,.162,0,.0028,.0028),(.81,.162,0,.0028,.0028)],4,HIDE)
