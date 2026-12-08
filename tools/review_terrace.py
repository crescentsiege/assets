"""Capture the public terrace, Gatewarden issue, camp ledger and captioned finale."""
import csv
import math
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw
import review_a1 as viewer
import review_chalkbank as quarry
from check_terrace import ROOT, CAMP, OUTLET, WEST, EAST, read, rows, tables, rehearsal
from banks import ground, P
from camp import SIZES

DEST = Path('/tmp/cs-review/a5-terrace')
WORK = ROOT/'out/terrace/views'
CAST = [('silt-heron','creature',.9,4.9), ('outlet-drake','creature',.84,7.1),
        ('wire-reader','resident',1,5.3), ('outlet-smith','resident',1,5.3)]

def scene(key,eye,focus,over=False):
    return quarry.render_scene(key,eye,focus,over,True,zone='terrace',row=8,height=ground,
                               work=WORK,dest=DEST,hour=53000)

def route():
    overhead=scene('overhead',(96,96,225),(96,96,0),True)
    shots=[('camp',(35,29,1.65),(24,38,1.4)),('paired-datums',(42,45,1.65),(48,50,1.3)),
           ('west-float',(57,84,1.65),(78,77,.5)),('east-wire',(100,125,1.65),(111,119,2)),
           ('silt-heron',(78,93,1.65),(83,97,.85)),('outlet-west',(128,128,1.65),(134,132,1.0)),
           ('outlet-east',(148,158,1.65),(154,154,1.0)),('old-outlet',(162,147,1.65),(158,139,2.75)),
           ('ferry-return',(170,157,1.65),(157,143,1.8))]
    panels=[(key.replace('-',' ').title(),scene(key,eye,focus)) for key,eye,focus in shots]
    viewer.sheet(DEST/'ground-views.png','Siltglass outer terrace · 1.65 m eye height',panels,3,(410,241))
    im=Image.open(overhead).convert('RGB');draw=ImageDraw.Draw(im)
    def pixel(x,z):
        scale=450/math.tan(math.radians(51)/2)/(ground(96,96)+225-ground(x,z))
        return round(450-(x-96)*scale),round(450-(z-96)*scale)
    for path,col in [(WEST,'#ffe1a0'),(EAST,'#a5e4da'),([OUTLET,(171,158)],'#ded1fe')]:
        pts=[pixel(*p) for p in path]
        draw.line(pts,fill='#3d4342',width=6);draw.line(pts,fill=col,width=2)
    for p,label,dx,dy in [(CAMP,'Sounding camp',7,0),((63,80),'West float',8,0),
                          ((111,119),'East wire',8,0),(OUTLET,'Old outlet',8,0),
                          ((171,158),'Ferry return',3,-20)]:
        x,y=pixel(*p);draw.ellipse((x-4,y-4,x+4,y+4),fill='#fff2bc')
        draw.text((x+dx,y+dy),label,font=viewer.font(16),fill='white',stroke_width=2,stroke_fill='#344440')
    im.save(DEST/'quest-route.png')

def models():
    quarry.zone_models('terrace',SIZES,CAST,WORK,DEST,'Sounding camp and the old outlet',
                       'The two banks and camp crew','Folded-neck thrust and crest spray')

def gear():
    from warden import DESIGNS, ARMS
    from review_lower_banks import arms_and_fits
    arms_and_fits(DESIGNS,ARMS,'gatewarden','Gatewarden',DEST,WORK)

def proofs():
    items=rows('items')
    page=Image.new('RGB',(880,336),'#29363a');draw=ImageDraw.Draw(page)
    with (DEST/'proof-recipes.csv').open('w') as out:
        writer=csv.writer(out);writer.writerow(('issue','proof','minimum level','material','price','chance per million'))
        for i,r in enumerate(r for r in tables('service_recipes') if r['service']==3):
            issue=items[1599+r['id']];stamp=items[r['success']['change_to']]
            x=(i%4)*220+7;y=(i//4)*84+5
            for offset,item in [(0,issue),(72,stamp)]:
                path=(P/item['icon']).with_suffix('.png')
                with Image.open(path) as orig: icon=orig.convert('RGBA').resize((48,48),Image.Resampling.NEAREST)
                page.paste(icon,(x+offset,y),icon)
            draw.text((x+51,y+14),'→',font=viewer.font(15),fill='white')
            draw.text((x,y+50),Path(issue['icon']).stem,font=viewer.font(14),fill='white')
            writer.writerow((issue['id'],stamp['id'],stamp['level_min'],r['materials'][0]['item'],r['cost'],r['chance']))
    page.save(DEST/'proofs.png')

def records():
    from review_a3_ui import render
    quarry.zone_records('terrace',SIZES,[v[0] for v in CAST],'gatewarden',1600,rehearsal,DEST)
    proofs()
    for key,name in [('datum-chart','journal'),('common-warning','common-warning')]:
        shutil.copyfile(P/f'ui/terrace/{key}.png',DEST/(name+'.png'))
    strings=read('src/profile/a5/strings/en/terrace.toml')
    story=rows('story_scenes')[23]
    layout=read('package/ui/layouts/story_top.cslayout')['root']
    bg=next(n for n in layout['children'] if n['id']=='img_background')
    bg.update(texture=story['backdrop'],uv=story['backdrop_uv'])
    captions=[]
    for i,c in enumerate(story['captions'],1):
        file=DEST/f'scene-{i}.png'
        render(layout,P/'fonts',{'str_story':strings[c['text']]}).crop((0,128,1024,768)).save(file)
        captions.append((f"{c['start']:.1f}–{c['end']:.1f} seconds",file))
    viewer.sheet(DEST/'scene.png','The common warning at the old outlet',captions,1,(720,450))
    lines=['# The terrace contracts','','| Contract | Level | Objective | XP | Copper |','|---|---:|---|---:|---:|']
    for q in (r for r in tables('quests') if 53<=r['id']<=64):
        step,=[s for s in tables('quest_steps') if s['quest']==q['id'] and s['variant']==0]
        xp,cash=(sum(r['count'] for r in step['rewards'] if r['kind']==k) for k in ('experience','money'))
        lines.append(f"| {strings[q['title']]} | {q['level_min']} | {strings[q['summary']]} | {xp} | {cash} |")
    (DEST/'contracts.md').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    viewer.CHANNEL=sys.argv[1];viewer.STORE=Path(sys.argv[2]).resolve()
    for folder in (DEST,WORK):folder.mkdir(parents=True,exist_ok=True)
    for group in sys.argv[3:] or ['route','records','gear','models']:
        {'route':route,'models':models,'gear':gear,'records':records}[group]()
