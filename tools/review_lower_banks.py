"""Rebuild the lower-bank reviewer packet from a stock, unsigned viewer release."""
from spawn_geometry import centre
import argparse
import csv
from pathlib import Path
import shutil
import subprocess
import sys
import json
import math
import tomllib
import wave

import numpy as np
from PIL import Image, ImageDraw
import review_a1 as viewer
from check_chalkbank import floor
from check_budgets import glb, sampler_loop, triangle_count
from check_lower_banks import ROOT, read, rows, rehearse, gear_counts, tables
sys.path.insert(0,str(ROOT/"src/lower_banks"))
from outfits import DESIGNS
from arms import ARMS, FAMILIES, PACKAGE

DEST=Path("/tmp/cs-review/a5-lower-banks")
WORK=ROOT/"out/a5/review"

def staged_actors(slug, eye):
    looks = {r['id']: r['character'] for r in read('package/tables/looks.toml')['row'] if 'character' in r}
    templates = rows('npc_templates')
    actors = []
    for spawn in read(f'src/zones/{slug}.cszsrv')['spawn']:
        position = centre(spawn, lambda x,z: floor(slug,x,z))
        if math.dist(position, eye) > 32:
            continue
        asset = looks[templates[spawn['template']]['look']]
        # A fixed sample of random-facing spawns keeps review cameras repeatable.
        heading = spawn.get('heading', 0.0)
        if heading == 'random':
            heading = 0.0
        actors.append(f'[[scene.objects]]\nasset="{asset}"\nposition={position}\n'
                      f'heading={heading}\nclip="idle"\nframe=4\n')
    return ''.join(actors)

def scene(name,slug,eye,focus,over=False):
    source=WORK/(name+".toml")
    size=(900,900) if over else (900,520)
    source.write_text(f'zone="zones/{slug}.cszone"\nzone_row={1 if slug=="reach" else 2}\ntime_of_day=36000\nweather={{preset=1,percent=0}}\n'
                      f'[viewport]\nwidth={size[0]}\nheight={size[1]}\n[camera]\nposition={eye}\nlook_at={focus}\n'
                      f'up={[0,0,1] if over else [0,1,0]}\nvertical_fov_deg={53 if over else 58}\nnear=0.05\nfar=480\n'
                      + ('' if over else staged_actors(slug, eye)))
    out=WORK/(name+".png")
    viewer.command("cs-viewer",viewer.STORE,"--unsigned","--channel",viewer.CHANNEL,"--capture",source,"--out",out)
    return out

def route():
    from check_sedge import reachable
    from collections import deque
    sys.path.insert(0,str(ROOT/"src/reach"))
    from landscape import ROAD,ground as reach_height
    sys.path.insert(0,str(ROOT/"src/sedge"))
    from land import ground as sedge_height
    mask=np.asarray(Image.open(ROOT/"src/zones/sedge-walk.png"))
    def traverse(a,b):
        todo=deque([a]);prev={a:None}
        while todo:
            x,z=p=todo.popleft()
            if p==b:break
            for k in ((x,z+1),(x+1,z),(x,z-1),(x-1,z)):
                if k not in prev and k in network:prev[k]=p;todo.append(k)
        t=b;path=[]
        while t is not None:path.append(t);t=prev[t]
        return path[::-1]
    network=reachable(mask,(25,49))
    far=[(25,49),(89,40),(109,33),(112,16)]
    deep=[(89,40),(70,87)]
    colours=("#ffe49e","#a6e3db")
    panels=[]
    for slug,ground in [('reach',reach_height),('sedge',sedge_height)]:
        half=450
        im=Image.open(scene(slug+"-over",slug,[64,151,64],[64,0,64],True)).convert("RGB")
        def project(pos):
            x,z=pos;unit=half/math.tan(math.radians(53)/2)/(151-ground(x,z))
            return (round(half-(x-64)*unit),round(half-(z-64)*unit))
        d=ImageDraw.Draw(im)
        if slug=='reach':
            ferry, = (w for w in read('package/zones/reach.cszsrv')['warp'] if w['to_zone']==2)
            marks=[((30,37),'Green'),((76,77),'Register'),(ferry['trigger']['circle'][:2],'Ferry arch')]
            paths=[list(ROAD[2:10])]
        else:
            marks=[(far[0],'Landing'),(far[1],'Gauge'),(far[-1],'Freight desk'),(deep[-1],'Wallows')]
            paths=[[p for a,b in zip(points,points[1:]) for p in traverse(a,b)] for points in [far,deep]]
        for points,col in zip(paths,colours):
            pix=list(map(project,points));d.line(pix,fill="#303637",width=5);d.line(pix,fill=col,width=2)
        for pt,title in marks:
            x,y=project(pt);d.ellipse((x-4,y-4,x+4,y+4),fill="#fae6a9",outline="#483728")
            lift=-20 if title in ('Register','Gauge') else 4
            d.text((x+6,y+lift),title,font=viewer.font(14),fill='white',stroke_width=2,stroke_fill='#3e382d')
        p=DEST/(slug+'-route.png');im.save(p);panels.append((slug.title(),p))
    viewer.sheet(DEST/'overheads.png','The lower banks · survey and freight routes',panels,2,(600,600))
    views=[]
    for title,slug,ground,x,z,tx,tz in [
        ('Bellwater ridge register','reach',reach_height,70,71,78,80),
        ('Across the shallow ford','sedge',sedge_height,110,32,112,16),
        ('Chalk freight desk','sedge',sedge_height,109,18,114,14),
        ('Toward the deep wallows','sedge',sedge_height,68,75,72.5,85.5)]:
        view=scene(title,slug,[x,float(ground(x,z))+1.6,z],[tx,float(ground(tx,tz))+.9,tz])
        views.append((title,view))
    viewer.sheet(DEST/'ground-views.png','Register, ford and freight desk · 1.60 m eye',views,2,(525,304))
    journal=[('Bellwater · new sheet',PACKAGE/'ui/lower-banks/register.png'),('Sedge · continued survey',PACKAGE/'ui/sedge/soundings.png')]
    viewer.sheet(DEST/'journal-maps.png','The lower-bank journal',journal,2,(512,512))
    shutil.copyfile(PACKAGE/'ui/lower-banks/wallow-stake.png',DEST/'wallow-stake.png')
    panels=[]
    for key,title in [('reed-skipper','Rushbank skipper · 5'),('bellcap-crawler','Reed-bed crawler · 7'),('slateback-boar','Deep-wallow boar · 9'),('quest-giver','Iven Teal · freight clerk')]:
        asset=f'npc/{key}/'+('resident.cschr' if key=='quest-giver' else 'creature.cschr')
        height=.96 if key=='quest-giver' else .52 if key=='slateback-boar' else .28
        viewer.capture_groups([(key,WORK,asset,'idle',4,30,[0,height,0],4.7 if key=='quest-giver' else 3.5,5,(330,360))])
        panels.append((title,WORK/(key+'.png')))
    viewer.sheet(DEST/'encounters.png','South-bank residents and encounters · reused looks',panels,4,(248,268))

def arms_and_fits(designs=DESIGNS, arms=ARMS, tier='towpath', collection='lockkeeper', dest=DEST, work=WORK):
    for key in designs:
        jobs=[];panels=[]
        for worn in sorted(PACKAGE.glob(f"chr/**/{key}/worn.cschr")):
            desc=tomllib.loads(worn.read_text());asset=str(worn.relative_to(PACKAGE));body=worn.parents[1].name
            label=body.replace('_',' ') if body!='starter' else 'lunar human f'
            folder=work/key/body
            clip=next(c for c in read('package/'+desc['clips'])['clip'] if c['name']=='idle')
            for title,angle in [('Front',0),('Quarter',37),('Back',176)]:
                jobs.append((title,folder,asset,'idle',clip['start']+4,angle,[0,1.05,0],5.35,3,(300,390)))
                panels.append((label+' · '+title,folder/(title+'.png')))
        viewer.capture_groups(jobs)
        viewer.sheet(dest/'fits'/(key+'.png'),key.title()+f' · four {collection} fits',panels,3,(240,309))
    for n,nation in enumerate(('Lunar','Solar')):
        jobs=[];panels=[]
        for key in list(designs)[n::2]:
            for file in sorted(PACKAGE.glob(f'chr/**/{key}/equipped/*.cschr')):
                desc=tomllib.loads(file.read_text());stance=file.stem
                clip=next(c for c in read('package/'+desc['clips'])['clip'] if c['name']=='stance_idle_'+stance)
                folder=work/'worn'/key;title=stance
                jobs.append((title,folder,str(file.relative_to(PACKAGE)),clip['name'],clip['start']+5,26,[0,1.03,.08],5.75,4,(340,430)))
                panels.append((key.title()+' · '+stance.replace('_',' '),folder/(title+'.png')))
        viewer.capture_groups(jobs)
        viewer.sheet(dest/(nation.lower()+'-mounts.png'),nation+' issue · hand mounts',panels,4,(240,304))
        jobs=[];panels=[]
        for form,name in zip(FAMILIES,arms[n]):
            folder=work/'plugs';kind={'shield':'shields','bow':'bows'}.get(form,'melee')
            mesh=f'item/{kind}/{tier}/{name}.glb'
            ys={'staff':.12,'greatblade':.48,'dagger':.15,'blade':.36,'mace':.23}
            dist={'staff':4.4,'greatblade':3.8,'bow':4.1,'blade':2.65,'dagger':1.55,'mace':1.9,'shield':2.2}[form]
            jobs.append((name,folder,mesh,None,0,21,[0,ys.get(form,0),0],dist,4,(300,360)))
            panels.append((name.replace('-',' ').title(),folder/(name+'.png')))
        viewer.capture_groups(jobs)
        viewer.sheet(dest/(nation.lower()+'-arms.png'),nation+' issue · seven fittings',panels,4,(227,265))

def write_ledgers():
    with (DEST/'mesh-ledger.csv').open('w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['mesh', 'LOD 0', 'LOD 1', 'LOD 2', 'LOD 3', 'diffuse px',
                         'min dressed LOD 0', 'max dressed LOD 0', 'compatible partners'])
        fits = {path: (low, high, count) for path, _, low, high, count in gear_counts()}
        assets = sorted(fits) + sorted(str(p.relative_to(PACKAGE)) for p in PACKAGE.glob('item/*/towpath/*.glb'))
        for path in assets:
            document = glb(path)
            counts = [sum(triangle_count(document, p) for p in mesh['primitives']) for mesh in document['meshes']]
            texture = PACKAGE / path.replace('.part.glb', '.png').replace('.glb', '.png')
            with Image.open(texture) as image:
                size = 'x'.join(map(str, image.size))
            writer.writerow([path, *counts, *([''] * (4 - len(counts))), size, *fits.get(path, ('', '', ''))])

    strings = read('src/profile/a5/strings/en/lower-banks.toml')
    quests = rows('quests')
    steps = tables('quest_steps')
    journal = ['# The lower-bank quest book', '']
    for zone, ids in [('Bellwater', range(5,12)), ('Sedge Ferry', range(12,19))]:
        journal.extend([f'## {zone}', '', '| Quest | Opens at level | Objective | XP | Copper |',
                        '|---|---:|---|---:|---:|'])
        for number in ids:
            quest = quests[number]
            rewards = [r for step in steps if step['quest'] == number for r in step['rewards']]
            xp, coins = (sum(r['count'] for r in rewards if r['kind'] == kind) for kind in ('experience','money'))
            journal.append(f"| {strings[quest['title']]} | {quest['level_min']} | {strings[quest['summary']]} | {xp} | {coins} |")
        journal.append('')
    (DEST/'quests.md').write_text('\n'.join(journal))

    with (DEST/'rehearsal.csv').open('w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['nation', 'class', 'final XP', 'final level', 'earned copper', 'remaining copper',
                         'arms purchase level', 'clothes purchase level', 'items purchased'])
        for nation, name in enumerate(('Lunar','Solar'), 1):
            for calling, role in enumerate(('Warrior','Rogue','Mage','Priest'), 1):
                _, _, xp, level, earned, left, gates, bought = rehearse(nation, calling)
                writer.writerow([name, role, xp, level, earned, left, *gates, ' '.join(map(str,bought))])

def media():
    write_ledgers()
    items=[r for r in rows('items').values() if 1200<=r['id']<=1231]
    sheet=Image.new('RGB',(8*148,4*104),'#23363a');d=ImageDraw.Draw(sheet)
    for i,row in enumerate(items):
        p=(PACKAGE/row['icon']).with_suffix('.png');ico=Image.open(p).convert('RGBA')
        x=i%8*148;y=i//8*104
        big=ico.resize((64,64),Image.Resampling.NEAREST);sheet.paste(big,(x+44,y+3),big);sheet.paste(ico,(x+5,y+30),ico)
        d.text((x+4,y+73),p.stem,font=viewer.font(12),fill='white')
    sheet.save(DEST/'item-icons.png')
    name='sound/ambience/lower-banks/south-bank-rushes.opus'
    idx=json.loads(subprocess.check_output(['cs-pack','inspect',viewer.STORE,'--package','crescent.base@0.1.0','--json']))
    digest=next(r['hash'] for r in idx if r['id']==name)
    blob=subprocess.check_output(['zstd','-dq','-c',viewer.STORE/'blobs'/digest[:2]/digest])
    audio=DEST/'south-bank-rushes.opus';audio.write_bytes(blob[blob.index(b'OggS'):])
    pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-loglevel','error','-i',audio,'-f','s16le','-']),'<i2').reshape(-1,2)
    assert len(pcm)==1152000 and np.max(abs(pcm[0].astype(int)-pcm[-1]))<=100
    assert sampler_loop((PACKAGE/name).with_suffix('.wav'))==(0,len(pcm))
    with wave.open(str(DEST/'south-bank-two-cycles.wav'),'wb') as wav:
        wav.setparams((2,2,48000,0,'NONE','not compressed'));wav.writeframes(pcm.tobytes()*2)
    print('Decoded wrap delta, int16:',(pcm[0].astype(int)-pcm[-1]).tolist())

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('group',choices=['route','gear','media'])
    parser.add_argument('store',type=Path);parser.add_argument('channel')
    args=parser.parse_args();viewer.STORE=args.store.resolve();viewer.CHANNEL=args.channel
    DEST.mkdir(parents=True,exist_ok=True);WORK.mkdir(parents=True,exist_ok=True)
    {'route':route,'gear':arms_and_fits,'media':media}[args.group]()
