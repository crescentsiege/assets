"""Capture the Copper public approaches, shelf encounters, tools, worker fits and listen files."""
import math,shutil,sys
from pathlib import Path
from PIL import Image,ImageDraw
import review_a1 as viewer
import review_chalkbank as quarry
from check_copper import ROOT,QUAY,GATE,LOW,HAUL,rehearsal,read,tables
from sluices import ground,P
from plant import SIZES
DEST=Path('/tmp/cs-review/a5-copper');WORK=ROOT/'out/copper/views'
CAST=[('sluice-crab','creature',.38,4.1),('scale-back','creature',.85,7.65),
      ('ore-measurer','resident',1,5.34),('pump-fitter','resident',.96,5.28)]
def scene(key,eye,look,over=False):
    return quarry.render_scene(key,eye,look,over,True,zone='copper',row=7,height=ground,work=WORK,dest=DEST,hour=53900)
def route():
    overhead=scene('overhead',(128,128,300),(128,128,0),True)
    group=[('ore-quay',(32,45,1.65),(46,51,1.5)),('first-launder',(60,62,1.65),(87,74,1.6)),
           ('crab-pans',(108,95,1.65),(114,102,.38)),('pump-shed',(126,102,1.65),(136,94,1.8)),
           ('nesting-shelf',(160,187,1.65),(162,178,.82)),('haul-road',(103,161,1.65),(117,117,.3)),('pump-pan',(131,103,1.65),(117,117,.30)),
           ('splitter',(191,171,1.65),(202,173,2.2))]
    panels=[(k.replace('-',' ').title(),scene(k,a,b)) for k,a,b in group]
    viewer.sheet(DEST/'ground-views.png','Copper Sluices · cameras at 1.65 m',panels,2,(490,283))
    im=Image.open(overhead).convert('RGB');d=ImageDraw.Draw(im);alt=ground(128,128)+300
    def project(x,z):
        scale=450/math.tan(math.radians(51)/2)/(alt-ground(x,z))
        return round(450-(x-128)*scale),round(450-(z-128)*scale)
    for route,col in ((LOW,'#ffd093'),(HAUL,'#9ed4b6')):
        pts=[project(*p) for p in route];d.line(pts,fill='#45362d',width=6);d.line(pts,fill=col,width=2)
    for p,label in ((QUAY,'Ore quay'),((132,100),'Pump shed'),((162,178),'Nest shelf'),(GATE,'Splitter')):
        x,y=project(*p);d.ellipse((x-4,y-4,x+4,y+4),fill='#ffe1a7')
        d.text((x+6,y-8),label,font=viewer.font(16),fill='white',stroke_fill='#43352c',stroke_width=2)
    im.save(DEST/'quest-route.png')
def models():
    quarry.zone_models('copper',SIZES,CAST,WORK,DEST,'Copper Sluices · settling works','The two crews and nesting shelf','Current brace and shoulder roll')
def gear():
    from issue import DESIGNS,ARMS
    from review_lower_banks import arms_and_fits
    arms_and_fits(DESIGNS,ARMS,'sluice-guard','Sluice Guard',DEST,WORK)
def records():
    quarry.zone_records('copper',SIZES,[r[0] for r in CAST],'sluice-guard',1500,rehearsal,DEST)
    shutil.copyfile(P/'ui/copper/pan-survey.png',DEST/'journal.png')
    strings=read('src/profile/a5/strings/en/copper.toml')
    lines=['# Dispatches for the terrace','','| Contract | Min level | Objective | XP | Copper |','|---|---:|---|---:|---:|']
    for q in (q for q in tables('quests') if 41<=q['id']<=52):
        s,=[r for r in tables('quest_steps') if r['quest']==q['id'] and r['variant']==0]
        xp,cash=(sum(r['count'] for r in s['rewards'] if r['kind']==k) for k in ('experience','money'))
        lines.append(f"| {strings[q['title']]} | {q['level_min']} | {strings[q['summary']]} | {xp} | {cash} |")
    (DEST/'contracts.md').write_text('\n'.join(lines)+'\n')
def lamp_house():
    import review_fen as fen
    fen.route()
    shot=fen.scene('lamp-house-close',(204,174,1.65),(212,180,4.6))
    viewer.sheet(fen.DEST/'lamp-house-comparison.png','The third light · painting and built lamp house',
                 [('Register painting',fen.DEST/'third-light.png'),('From the splitter dispatch path',shot)],2,(490,460))
    from reedwork import SIZES as fen_props
    jobs=[];pieces=[]
    for name,(w,h,d) in fen_props.items():
        jobs.append((name,fen.WORK/'works',f'obj/blocking/fen/{name}.glb',None,0,32,[0,h*.44,0],max(h,w,d)*2.8,12,(360,350)))
        pieces.append((name.replace('-',' ').title(),fen.WORK/'works'/(name+'.png')))
    viewer.capture_groups(jobs);viewer.sheet(fen.DEST/'works.png','The lamp road and reed islands',pieces,4,(266,249),True)
    from check_fen import expedition
    quarry.zone_records('fen',fen_props,[r[0] for r in fen.CAST],'marsh-expedition',1400,expedition,fen.DEST)
if __name__=='__main__':
    viewer.CHANNEL=sys.argv[1];viewer.STORE=Path(sys.argv[2]).resolve()
    for p in (DEST,WORK):p.mkdir(parents=True,exist_ok=True)
    for name in sys.argv[3:] or ['route','models','gear','records']:
        {'route':route,'models':models,'gear':gear,'records':records,'lamp-house':lamp_house}[name]()
