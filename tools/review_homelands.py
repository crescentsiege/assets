"""Capture each service court and travel approach from the stock world renderer."""
from pathlib import Path
import sys
import review_a1 as viewer
from review_chalkbank import render_scene
sys.path.insert(0,str(viewer.ROOT/'src/homelands'))
from land import terrain_sampler, TOWNS
from check_homelands import accessible, read

DEST=Path('/tmp/cs-review/a6-towns')
SHOTS={
    'stillmere': [
        ('Weigh house on the quay',(89,99),(62,88,3.5)),
        ('Mill inlet and forge bridge',(111,116),(105,103,1.2)),
        ('The market from the west landing',(38,109),(70,95,3)),
        ('Upper terrace above the lake',(104,90),(88,102,1.3)),
    ],
    'embercut': [
        ('The lower switchback',(95,59),(81,75,3.0)),
        ('Caravan turn and canyon wall',(118,62),(82,67,2.4)),
        ('Market road from the middle terrace',(73,81),(113,54,1.4)),
        ('Cistern and service court',(106,90),(86,94,2.5)),
    ],
}
def capture(town):
    dest=DEST/town;work=viewer.ROOT/'out/a6-towns'/town
    for folder in (dest,work):folder.mkdir(exist_ok=True,parents=True)
    ground=terrain_sampler(town)
    def shot(name,eye,focus,over=False):
        return render_scene(name,eye,focus,over,False,zone=town,row=9+TOWNS.index(town),
            work=work,dest=dest,height=ground,hour=49700)
    start=tuple(read(f'src/zones/{town}.cszsrv')['start']['position'][::2])
    accessible(town,[start,*[eye for _,eye,_ in SHOTS[town]]])
    shot('overhead',(96,96,231),(96,96,0),True)
    if town=='stillmere':
        shot('terraces',(96,147,29),(76,94,1))
    else:
        shot('terraces',(50,34,34),(101,86,3))
    pics=[(title,shot('view-'+str(i),(*eye,1.65),focus)) for i,(title,eye,focus) in enumerate(SHOTS[town],1)]
    viewer.sheet(dest/'eye-level.png',('Stillmere Quay' if town=='stillmere' else 'Embercut Court')+' · 1.65 m',pics,2,(520,301))
if __name__=='__main__':
    viewer.CHANNEL=sys.argv[1];viewer.STORE=Path(sys.argv[2]).resolve()
    for town in TOWNS:capture(town)
