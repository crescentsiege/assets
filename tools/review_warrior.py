"""Capture the Warrior electives at eight metres, plus a legal-range alternate weapon cast."""
import argparse
import json
import math
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib
import wave

import numpy as np
from PIL import Image, ImageChops, ImageDraw
import review_a1 as viewer
import review_lower_banks as banks
from review_skill_context import CAMERA, TARGET, TURN, model, obj
from check_lower_banks import read, rows, tables

ROOT = viewer.ROOT
DEST = Path('/tmp/cs-review/a5-warrior')
WORK = ROOT/'out/a5-warrior/review'
sys.path.insert(0,str(ROOT/'src/sedge'))
from land import ground


def actor(asset, action, facing, position):
    (name, clip, frame), hand = model(asset, action, .52, 9 if asset == TARGET else 17)
    scene = obj(name, position, facing, f'clip="{clip}"\nframe={frame}')
    return scene, position + (TURN if facing>0 else TURN.T) @ hand


def part(asset, position, heading, time):
    return obj(asset, position, heading, f'trigger={time}')


def compare_sequence(name, actors, effects, times, camera=CAMERA):
    folder = WORK/'captures'/name
    capture = f'id="{name}"\nkind="sequence"\n'+camera+actors+effects
    for i,t in enumerate(times):
        capture += f'[[frames]]\nfile="f{i}.png"\nt={t:.6f}\n'
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'capture.toml').write_text(capture)
    for i in range(len(times)):
        # cs-viewer preserves the rendered alpha if its reference also has alpha.
        Image.new('RGBA',(1,1)).save(folder/f'f{i}.png')


def effect_strips():
    tool = ['cs-viewer',str(viewer.STORE),'--unsigned','--channel',viewer.CHANNEL,'--run-captures',
            str(WORK/'captures'),'--report',str(WORK/'report')]
    fx = rows('effects')
    statuses = rows('statuses')
    skills = [r for r in tables('skills') if 981<=r['id']<=986]
    groups = {}
    labels = {}
    assets = {'shield':'chr/lunar_human_m/ropewatch/equipped/shield.cschr',
              'two_handed':'chr/solar_beast_f/haulguard/equipped/two_handed.cschr'}
    for skill in skills:
        name=Path(skill['icon']).stem
        groups[name]=[]
        attachments=[(k,fx[skill[k+'_effect']]['effect']) for k in ('cast','release','target') if k+'_effect' in skill]
        status=statuses.get(skill['id'],{})
        if 'effect' in status:
            attachments.append(('held',fx[status['effect']]['effect']))
        for stage,asset in attachments+[('alternate',fx[skill['release_effect']]['effect'])]:
            stance='two_handed' if stage=='alternate' else 'shield'
            act=skill.get('cast_action','skill') if stage=='cast' else skill['release_action']
            gap=2 if stage=='alternate' and name in ('wedge-tap','flange-break','last-rivet') else 8
            start=np.array([-4.,0.,0.])
            end=start+[gap,0,0]
            allies=skill['affects'] in ('friends_other','party')
            recipient=assets['two_handed'] if allies else TARGET
            action='stance_idle_two_handed' if allies else 'idle'
            actors,hand=actor(assets[stance],act+'_'+stance,math.pi/2,start)
            friend=start+[3.2,0,.5] if name=='lockwall' else end
            actors+=actor(recipient,action,-math.pi/2,friend)[0]
            if name=='lockwall':actors+=actor(TARGET,'idle',-math.pi/2,end)[0]
            life=read(str((viewer.PACKAGE/asset).with_suffix('.effect.toml')))['life']
            if stage in ('target','held'):
                point=friend if allies else end
                heading=math.pi/2  # Forward follows the incoming cast at contact.
            else:
                slot='release' if stage=='alternate' else stage
                point=hand if skill.get(slot+'_joint')==17 else start
                heading=math.pi/2
            trigger=.06
            times=[trigger+life*f for f in (.045,.22,.46,.70,.91)]+[trigger+life+.72]
            name_id=name+'-'+stage
            compare_sequence(name_id,actors,part(asset,point,heading,trigger),times)
            compare_sequence(name_id+'-actors',actors,'',times)
            groups[name].append(name_id)
            label=stage if stage!='alternate' else f'greatblade {gap}m'
            labels[name_id]=[f'{label}  {t-trigger:.2f}s' for t in times[:-1]]+[label+'  expired']

    # Two party members cast from separate anchors, with both full-duration
    # instances attached to the affected bodies after fire.
    start=np.array([-4.,0.,0.]);friend=np.array([-.8,0,.5]);end=np.array([4.,0.,0.])
    actors=actor(assets['shield'],'guard_shield',math.pi/2,start)[0]
    actors+=actor(assets['two_handed'],'guard_two_handed',-math.pi/2,friend)[0]
    actors+=actor(TARGET,'idle',-math.pi/2,end)[0]
    wall=skills[2]
    release=fx[wall['release_effect']]['effect']
    held=fx[statuses[wall['id']]['effect']]['effect']
    effects=''.join(part(release,p,a,.06)+part(held,p,a,.12) for p,a in [(start,math.pi/2),(friend,-math.pi/2)])
    times=[.15,.43,.79,1.42,7.94,8.85]
    for key,parts in [('party',effects),('party-actors','')]:
        compare_sequence(key,actors,parts,times)
    groups['party']=['party']
    labels['party']=[f'{t:.2f}s' for t in times[:-1]]+['expired']
    measure(tool,groups,labels,'Warrior electives',WORK,DEST)


def measure(tool,groups,labels,title,WORK,DEST):
    first=subprocess.run(tool,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    report=WORK/'report/report.json'
    if not report.exists():
        raise RuntimeError(first.stdout)
    results={c['id']:c for c in json.loads(report.read_text())['captures']}
    measures=[]
    for name,ids in groups.items():
        panels=[]
        for key in ids:
            def actual(capture):
                return [WORK/'report'/f['artifacts']/'actual.png' for f in results[capture]['frames']]
            activity=[]
            for i,(path,ref) in enumerate(zip(actual(key),actual(key+'-actors'),strict=True)):
                img=Image.open(path).convert('RGB')
                bare=Image.open(ref).convert('RGB')
                delta=np.asarray(ImageChops.difference(img,bare)).max(axis=2)
                activity.append(int((delta>8).sum()))
                if i==5 and delta.any():raise ValueError(key+' persists after expiry')
                panels.append((labels[key][i],path))
                shutil.copyfile(path,WORK/'captures'/key/f'f{i}.png')
                shutil.copyfile(ref,WORK/'captures'/(key+'-actors')/f'f{i}.png')
            if sum(v>5 for v in activity)<3:raise ValueError((key,activity))
            measures.append([key,*activity])
        viewer.sheet(DEST/(name+'.png'),name.replace('-',' ').title()+'   ·   '+title,panels,6,(330,167))
    viewer.command(*tool)
    (DEST/'frame-counts.csv').write_text('stage,t1,t2,t3,t4,t5,expired\n'+'\n'.join(','.join(map(str,r)) for r in measures)+'\n')


def listening(skills=None, sound_ids=None, package='crescent.base@0.1.0', dest=DEST):
    sheet=Image.new('RGB',(642,197),'#202e39')
    pen=ImageDraw.Draw(sheet)
    listen=dest/'listen'
    listen.mkdir(exist_ok=True)
    manifest=json.loads(viewer.command('cs-pack','inspect',viewer.STORE,'--package',package,'--json'))
    hashes={r['id']:r['hash'] for r in manifest}
    durations={}
    if skills is None:
        skills=[r for r in tables('skills') if 981<=r['id']<=986]
        sound_ids=range(1120,1126)
    for i,(skill,sound_id) in enumerate(zip(skills,sound_ids,strict=True)):
        name=Path(skill['icon']).stem
        image=Image.open((viewer.PACKAGE/skill['icon']).with_suffix('.png')).convert('RGBA')
        x=107*i
        sheet.paste(image,(x+3,31),image)
        big=image.resize((64,64),Image.Resampling.NEAREST)
        sheet.paste(big,(x+39,11),big)
        pen.text((x+4,83),name.replace('-',' '),font=viewer.font(15),fill='#ffe5b6')
        # Preview the staged SKC-061 six-segment cover at half remaining.
        preview=image.resize((48,48),Image.Resampling.NEAREST)
        cover=Image.new('RGBA',preview.size)
        fan=ImageDraw.Draw(cover)
        for segment in range(3):
            a,b=[k*math.tau/6 for k in (segment,segment+1)]
            fan.polygon([(24,24),(24+24*math.sin(a),24-24*math.cos(a)),
                         (24+24*math.sin(b),24-24*math.cos(b))],fill=(244,97,97,140))
        preview.alpha_composite(cover)
        sheet.paste(preview,(x+5,138),preview)
        pen.text((x+57,151),f'{skill["cooldown"]/2:g}s',font=viewer.font(13),fill='white')
        path=rows('sound')[sound_id]['asset']
        with wave.open(str((viewer.PACKAGE/path).with_suffix('.wav')),'rb') as src:
            durations[name]=src.getnframes()/src.getframerate()
        pen.text((x+4,106),f'{durations[name]:.2f} s',font=viewer.font(13),fill='white')
        h=hashes[path]
        blob=subprocess.check_output(['zstd','-dqc',viewer.STORE/'blobs'/h[:2]/h])
        (listen/(name+'.opus')).write_bytes(blob[blob.index(b'OggS'):])
    sheet.save(dest/'icons.png')
    return durations


def polish(channel, before_channel):
    banks.WORK=WORK/'banks'
    banks.WORK.mkdir(parents=True,exist_ok=True)
    swatch=Path('package/chr/solar_beast_f/banksinger/upper.png')
    previous=subprocess.check_output(['git','show','6c4ac2a:'+swatch.as_posix()],cwd=ROOT)
    original=subprocess.check_output(['git','lfs','smudge'],input=previous,cwd=ROOT)
    details=[]
    for label,source in [('Before',io.BytesIO(original)),('After',ROOT/swatch)]:
        with Image.open(source) as image:
            patch=image.convert('RGB').crop((18,215,213,410)).resize((390,390),Image.Resampling.NEAREST)
        path=banks.WORK/(label+'-threads.png');patch.save(path)
        details.append((label+' · 2× source texels',path))
    viewer.sheet(DEST/'banksinger-detail.png','Banksinger · cut linen panel',details,2,(399,399))
    pairs={name:[] for name in ('solar-linen','wallow-approach')}
    for label,release in [('Before',before_channel),('After',channel)]:
        viewer.CHANNEL=release
        for kit in ('haulguard','knotrunner','sunplumb','banksinger'):
            asset=f'chr/solar_beast_f/{kit}/worn.cschr'
            folder=banks.WORK/label
            viewer.capture_groups([(kit,folder,asset,'idle',4,26,[0,1.0,0],4.85,3,(420,520))])
            pairs['solar-linen'].append((label+' · '+kit,folder/(kit+'.png')))
        for title,x,z,tx,tz in [('From the path',68,75,72.5,85.5),('Near the wallow',67,78,72.5,85.5)]:
            scene=banks.scene(label+title,'sedge',[x,float(ground(x,z))+1.60,z],[tx,float(ground(tx,tz))+1.05,tz])
            pairs['wallow-approach'].append((label+' · '+title,scene))
    jobs=[]
    panels=[]
    for body in ('solar_human_f','solar_human_m','solar_beast_f','solar_beast_m'):
        for kit in ('haulguard','knotrunner','sunplumb','banksinger'):
            folder=banks.WORK/'fittings'/body
            jobs.append((kit,folder,f'chr/{body}/{kit}/worn.cschr','idle',4,26,[0,1.,0],4.85,3,(320,390)))
            panels.append((body.removeprefix('solar_').replace('_',' ')+' · '+kit,folder/(kit+'.png')))
    viewer.capture_groups(jobs)
    viewer.sheet(DEST/'solar-fits.png','Solar towpath linen · all sixteen fittings',panels,4,(248,304))
    for key,panels in pairs.items():
        side=len(panels)//2
        viewer.sheet(DEST/(key+'.png'),key.replace('-',' ').title()+' · matched cameras',panels,side,
                     (335,416) if side==4 else (520,302))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('group',choices=['fx','polish','audio'])
    parser.add_argument('store',type=Path)
    parser.add_argument('channel')
    parser.add_argument('--before',default='review-a5-lower-banks')
    args=parser.parse_args()
    viewer.STORE=args.store.resolve();viewer.CHANNEL=args.channel
    WORK.mkdir(parents=True,exist_ok=True);DEST.mkdir(parents=True,exist_ok=True)
    if args.group=='fx':effect_strips()
    elif args.group=='polish':polish(args.channel,args.before)
    else:listening()
