"""Capture the three lamp pools and the dry route in the stock viewer."""
import math,shutil,sys
from pathlib import Path
from PIL import Image,ImageDraw
import review_a1 as viewer
import review_chalkbank as quarry
from check_fen import ROOT,BIND,HOUSE,LAMP,DRY
from mire import ground,P
DEST=Path('/tmp/cs-review/a5-lantern-fen');WORK=ROOT/'out/fen/views'
def scene(key,eye,look,over=False,actors=True):
    return quarry.render_scene(key,eye,look,over,actors,zone='fen',row=6,height=ground,work=WORK,dest=DEST,hour=57200)
def route(bare=False):
    overhead=scene('survey-before-population' if bare else 'overhead',(128,128,294),(128,128,0),True)
    if bare:return
    shots=[('reedwright',(39,43,1.65),(30,52,2)),('first-pool',(55,60,1.65),(97,92,1)),
           ('middle-lamps',(104,96,1.65),(151,133,.9)),('medicine-island',(48,140,1.65),(46,147,1.3)),
           ('fenback-pool',(175,151,1.65),(182,152,.78)),('dry-approach',(186,194,1.65),(212,180,4)),
           ('last-lamp',(196,174,1.65),(211,180,3.7))]
    panels=[(k.replace('-',' ').title(),scene(k,e,l)) for k,e,l in shots]
    viewer.sheet(DEST/'ground-views.png','Lantern Fen · 1.65 m eye height',panels,2,(495,283))
    im=Image.open(overhead).convert('RGB');d=ImageDraw.Draw(im);alt=ground(128,128)+294
    def pt(x,z):
        scale=450/math.tan(math.radians(51)/2)/(alt-ground(x,z))
        return round(450-(x-128)*scale),round(450-(z-128)*scale)
    for path,col in [(LAMP,'#ffd181'),(DRY,'#9de0c6')]:
        xy=[pt(x,z) for x,z in path];d.line(xy,fill='#242e2a',width=6);d.line(xy,fill=col,width=2)
    for point,name in [(BIND,'Reedwright'),((46,146),'Medicine island'),(HOUSE,'Lamp house')]:
        x,y=pt(*point);d.ellipse((x-4,y-4,x+4,y+4),fill='#fff2bd');d.text((x+7,y-12),name,font=viewer.font(16),fill='white',stroke_width=2,stroke_fill='#303c39')
    im.save(DEST/'quest-route.png')

CAST=[('lamp-gnat','creature',.40,2.95),('fenback','creature',.72,6.4),
      ('reedwright','resident',.95,5.1),('lamp-nurse','resident',1.00,5.2)]
def models():
    from reedwork import SIZES
    quarry.zone_models('fen',SIZES,CAST,WORK,DEST,'The lamp road and reed islands',
                       'Island trades and pool wildlife','Fan opening and splash strike')
def gear():
    from oilskins import DESIGNS,ARMS
    from review_lower_banks import arms_and_fits
    arms_and_fits(DESIGNS,ARMS,'marsh-expedition','Marsh Expedition',DEST,WORK)
def records():
    from check_fen import expedition
    from reedwork import SIZES
    from check_lower_banks import rows,tables,read
    from review_a3_ui import render
    quarry.zone_records('fen',SIZES,[r[0] for r in CAST],'marsh-expedition',1400,expedition,DEST)
    shutil.copyfile(P/'ui/fen/pool-chart.png',DEST/'journal.png')
    scene=rows('story_scenes')[22]
    layout=read('package/ui/layouts/story_top.cslayout')['root']
    bg=next(control for control in layout['children'] if control['id']=='img_background')
    bg.update(texture=scene['backdrop'],uv=scene['backdrop_uv'])
    strings=read('src/profile/a5/strings/en/fen.toml');panels=[]
    for i,caption in enumerate(scene['captions'],1):
        still=DEST/f'scene-{i}.png'
        render(layout,P/'fonts',{'str_story':strings[caption['text']]}).crop((0,128,1024,768)).save(still)
        panels.append((f"{caption['start']:.1f}–{caption['end']:.1f} seconds",still))
    viewer.sheet(DEST/'scene.png','The third light · restored register',panels,1,(720,450))
    shutil.copyfile(P/'ui/fen/third-light.png',DEST/'third-light.png')
    lines=['# The lamp-house register','','| Contract | Level | Objective | XP | Copper |','|---|---:|---|---:|---:|']
    for q in (q for q in tables('quests') if 29<=q['id']<=40):
        steps=sorted((s for s in tables('quest_steps') if s['quest']==q['id'] and s['variant']==0),key=lambda s:s['step'])
        xp,cash=(sum(r['count'] for s in steps for r in s['rewards'] if r['kind']==kind) for kind in ('experience','money'))
        lines.append(f"| {strings[q['title']]} | {q['level_min']} | {strings[q['summary']]} | {xp} | {cash} |")
    (DEST/'contracts.md').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    viewer.CHANNEL=sys.argv[1];viewer.STORE=Path(sys.argv[2]).resolve()
    for f in (DEST,WORK):f.mkdir(exist_ok=True,parents=True)
    for group in sys.argv[3:] or ['route','models','gear','records']:
        if group=='--bare':route(True)
        else:{'route':route,'models':models,'gear':gear,'records':records}[group]()
