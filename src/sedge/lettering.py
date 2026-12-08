"""Single-stroke engraver's capitals for the sounding chart on a 3 by 5 grid."""
from PIL import ImageDraw
STROKES={
'A':'05 10 20 35/13 23','B':'05 00 20 31 22 02/22 33 24 05',
'C':'30 10 01 04 15 35','D':'05 00 20 31 34 25 05','E':'30 00 05 35/02 22',
'F':'05 00 30/02 22','G':'30 10 01 04 15 35 32 22','H':'00 05/30 35/02 32',
'I':'00 20/10 15/05 25','J':'10 30 34 25 15 04','K':'00 05/30 02 35',
'L':'00 05 35','M':'05 00 12 20 30 35','N':'05 00 35 30','O':'10 20 31 34 25 15 04 01 10',
'P':'05 00 20 31 22 02','Q':'10 20 31 34 25 15 04 01 10/23 35',
'R':'05 00 20 31 22 02/12 35','S':'30 10 01 12 23 34 25 05','T':'00 30/20 25',
'U':'00 04 15 25 34 30','V':'00 15 25 30','W':'00 05 13 25 35 30',
'X':'00 35/30 05','Y':'00 12 30/12 15','Z':'00 30 05 35',
'0':'10 20 31 34 25 15 04 01 10','2':'01 10 20 31 05 35'}
def ink(draw,xy,text,size,colour,halo=None):
    x,y=xy;step=size/5
    paths=[]
    for ch in text.upper():
        if ch!=' ':
            for segment in STROKES[ch].split('/'):
                paths.append([(round(x+int(i)*step*.82),round(y+int(j)*step)) for i,j in segment.split()])
        x+=step*(2.6 if ch==' ' else 4.1)
    width=max(1,round(step*.64))
    if halo:
        for path in paths:draw.line(path,fill=halo,width=width+3,joint='curve')
    for path in paths:draw.line(path,fill=colour,width=width,joint='curve')
