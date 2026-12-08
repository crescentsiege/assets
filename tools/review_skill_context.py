"""Clock the packaged stage effects in metre-scale actor scenes, including request travel."""
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib

import numpy as np
from PIL import Image, ImageChops
import review_a1 as viewer
from review_a3_sets import DEST
from review_a3_weapons import glb, rotation

sys.path.insert(0,str(viewer.ROOT/'src/fx'))
from starter import SKILLS

ACTORS = {
    'warrior':('lunar_human_m','tideguard','one_handed'),
    'rogue':('lunar_elf_f','dapple','dagger'),
    'mage':('lunar_elf_m','stillwater','staff'),
    'priest':('human_f/starter','votive','mace'),
}
TARGET='npc/hollow-warden/creature.cschr'
TURN=np.array([[0.,0,1],[0,1,0],[-1,0,0]])
CAMERA='''[viewport]
width=498
height=252
[camera]
position=[5.5,3.65,10.2]
look_at=[0,1.02,0]
up=[0,1,0]
vertical_fov_deg=24
near=0.04
far=50
[scene]
clear_colour="#25323c"
'''


def model(asset, action, fraction, joint):
    desc=tomllib.loads((viewer.PACKAGE/asset).read_text())
    clips=tomllib.loads((viewer.PACKAGE/desc['clips']).read_text())['clip']
    clip=next(c for c in clips if c['name']==action)
    index=round(clip['start']+(clip['end']-clip['start'])*fraction)
    rig,_=glb(viewer.PACKAGE/desc['skeleton'])
    anim,values=glb(viewer.PACKAGE/desc['timeline'])
    pose=[np.eye(4) for n in rig['nodes']]
    for mat,node in zip(pose,rig['nodes']):mat[:3,3]=node.get('translation',[0,0,0])
    anim=anim['animations'][0]
    for ch in anim['channels']:
        target=ch['target'];mat=pose[target['node']]
        val=values(anim['samplers'][ch['sampler']]['output'])[index]
        if target['path']=='rotation':mat[:3,:3]=rotation(val)
        elif target['path']=='translation':mat[:3,3]=val
    for i,node in enumerate(rig['nodes']):
        for child in node.get('children',[]):pose[child]=pose[i]@pose[child]
    return (asset,action,index),pose[joint][:3,3]


def obj(asset,position,angle,extra):
    return f'[[scene.objects]]\nasset={json.dumps(asset)}\nposition={json.dumps(list(map(float,position)))}\nheading={angle}\n{extra}\n'


def source(role,skill,stage):
    return viewer.PACKAGE/f'fx/starter/{role}/{skill}-{stage}.effect.toml'


def compose_flight(path, data, velocity, acceleration, arrival):
    # The viewer schedules fixed effects. Apply the request trajectory to each
    # part, so old particles keep their birth anchors while the emitter flies.
    import re
    def add(match):
        name,vector=match.groups()
        delta=velocity if name=='velocity' else acceleration
        return name+' = '+json.dumps((np.array(json.loads(vector))+delta).tolist())
    text=re.sub(r'^(velocity|acceleration) = (\[[^\n]*\])',add,data,flags=re.M)
    text=re.sub(r'^life = [^\n]+',f'life = {arrival}',text,count=1)
    path.write_text(text)


def setup(role,skill,stages,fixture):
    body,kit,stance=ACTORS[role]
    if skill=='reedshot':stance='bow'
    asset=f'chr/{body}/{kit}/equipped/{stance}.cschr'
    projectile=any(s[0]=='projectile' for s in stages)
    melee=skill in {'rim-strike','slipthorn'}
    action=('shoot_bow' if skill=='reedshot' else 'attack_'+stance if melee else 'skill_'+stance)
    caster,hand=model(asset,action,.55,14 if skill=='reedshot' else 17)
    target,anchor=model(TARGET,'idle',.25,9)
    origin=np.array([-4.,0.,0.]);start=origin+TURN@hand
    other=np.array([4.,0.,0.]);end=other+TURN.T@anchor
    objects=obj(caster[0],origin,math.pi/2,f'clip="{caster[1]}"\nframe={caster[2]}')
    objects+=obj(target[0],other,-math.pi/2,f'clip="{target[1]}"\nframe={target[2]}')
    flight=0.
    if projectile:
        delta=TURN.T@(end-start)
        if skill=='reedshot':
            g=9.8;speed=13.;h=math.hypot(delta[0],delta[2])
            angle=math.atan((speed**2-math.sqrt(speed**4-g*(g*h*h+2*delta[1]*speed**2)))/(g*h))
            flight=h/(speed*math.cos(angle))
            velocity=delta/flight;velocity[1]=speed*math.sin(angle);acc=np.array([0,-g,0])
        else:
            flight=np.linalg.norm(delta)/9;velocity=delta/flight;acc=np.zeros(3)
        compose_flight(fixture/(skill+'.effect.toml'),source(role,skill,'projectile').read_text(),velocity,acc,float(flight))
    return objects,origin,start,other,end,float(flight)


def render(role,store,channel):
    dest=DEST/('fx-'+role);dest.mkdir(exist_ok=True,parents=True)
    sections=[];prefix='fx/starter/'+role+'/'
    with tempfile.TemporaryDirectory(dir=store) as tmp:
        work=Path(tmp);pkg=work/'mount';fixture=pkg/'inspection';fixture.mkdir(parents=True)
        scenes={skill:setup(role,skill,stages,fixture) for skill,stages in SKILLS[role].items()}
        if any(fixture.iterdir()):
            (pkg/'package.toml').write_text(f'name="crescent.motion.{role}"\nversion="0.1.0"\n[depends]\n"crescent.base"="=0.1.0"\n')
            viewer.command('cs-pack','build',pkg,'--out',store)
            import time
            channel='motion-'+role
            viewer.command('cs-pack','release','--out',store,'--realm','crescent-dev','--channel',channel,'--number',str(int(time.time())),'--created','2026-12-02T04:00:00Z','--package','crescent.base@0.1.0','--package',f'crescent.motion.{role}@0.1.0')
        for skill,stages in SKILLS[role].items():
            actors,origin,hand,other,end,flight=scenes[skill]
            jobs=work/skill;captures=jobs/'captures';report=jobs/'report';rows=[];panels=[]
            for stage,shape,kind,*_ in stages:
                stem=skill+'-'+stage;doc=tomllib.loads(source(role,skill,stage).read_text());life=doc['life']
                point=hand
                if kind=='ground':point=origin if skill=='gate-step' else other
                elif stage in {'hit','guard'}:point=end if stage=='hit' else origin+[0,1.14,0]
                elif stage=='target':point=other
                elif stage=='crown':point=origin
                fx=prefix+stem+'.cseffect';rest=''
                fractions=[.06,.23,.43,.62,.82,.96]
                if stage=='projectile':
                    fx='inspection/'+skill+'.cseffect';life=flight
                    rest=obj(prefix+skill+'-hit.cseffect',end,math.pi/2,'trigger='+str(flight+.05))
                    fractions[-2:]=[.94,1+.42*tomllib.loads(source(role,skill,'hit').read_text())['life']/flight]
                times=[0]+[.05+f*life for f in fractions]+[.05+life+(1.3 if rest else .65)]
                folder=captures/stem;folder.mkdir(parents=True)
                text=f'id="{stem}"\nkind="sequence"\n'+CAMERA+actors+obj(fx,point,math.pi/2,'trigger=0.05')+rest
                for i,t in enumerate(times):
                    text+=f'[[frames]]\nfile="f{i}.png"\nt={t:.6f}\n'
                    Image.new('RGB',(1,1)).save(folder/f'f{i}.png')
                (folder/'capture.toml').write_text(text)
                reference=captures/(stem+'-reference');shutil.copytree(folder,reference)
                import re
                (reference/'capture.toml').write_text(re.sub(r"trigger=[^\n]+","trigger=9",text.replace('id="'+stem+'"','id="'+stem+'-reference"')))
                rows.append((stem,stage,times,doc))
            args=['cs-viewer',str(store),'--unsigned','--channel',channel,'--run-captures',str(captures),'--report',str(report)]
            first=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            if not (report/'report.json').exists():raise ValueError(first.stdout)
            reports={r['id']:r for r in json.loads((report/'report.json').read_text())['captures']}
            for stem,stage,times,doc in rows:
                paths=[report/f['artifacts']/'actual.png' for f in reports[stem]['frames'] if f.get('artifacts')]
                assert len(paths)==len(times),(stem,reports[stem])
                images=[Image.open(p).convert('RGB') for p in paths]
                refs=[report/f['artifacts']/'actual.png' for f in reports[stem+'-reference']['frames']]
                reference=[Image.open(p).convert('RGB') for p in refs]
                assert not ImageChops.difference(reference[-1],images[-1]).getbbox(),stem+' survives expiry'
                for i,p in enumerate(refs):shutil.copyfile(p,captures/(stem+'-reference')/f'f{i}.png')
                changed=[]
                for i,img in enumerate(images):
                    shutil.copyfile(paths[i],captures/stem/f'f{i}.png')
                    if i in (0,):continue
                    diff=np.max(np.abs(np.asarray(img,dtype=int)-np.asarray(reference[i],dtype=int)),axis=2)
                    changed.append(int((diff>8).sum()))
                    panels.append((f'{stage}   {times[i]-.05:.2f}s' if i<7 else stage+'   expired',captures/stem/f'f{i}.png'))
                assert max(changed)>20 and sum(x>5 for x in changed)>=3,(stem,changed)
                parts=doc['part'];caps=sum(p.get('particle',{}).get('max_particles',0) for p in parts)
                sections.append(f'| {stem} | {len(parts)} | {caps} | {doc["life"]:.2f} | {max(changed)} |')
            viewer.command(*args)
            viewer.sheet(dest/(skill+'.png'),skill.replace('-',' ').title()+'   ·   Bellwater training ground',panels,7,(415,210))
    textures=len(list((viewer.PACKAGE/prefix).glob('*.png')))
    (dest/'REVIEW.md').write_text('# '+role.title()+' effects in context\n\n'+
        ' · '.join(f'[{s}]({s}.png)' for s in SKILLS[role])+'\n\nFixed three-quarter camera. The equipped caster and hollow warden stand eight metres apart. The headings and hand positions come from the posed skeletons. Melee contact and ally-target stages are shown at the recipient for scale. For flight, the capture fixture applies the socket-to-target request trajectory to the production part velocities and schedules the original impact bundle on arrival. Every final tile matches the actor-only reference pixel for pixel.\n\n'+
        f'{textures} textures at 128×128, zero authored mesh triangles.\n\n| Stage | Parts | Particle pool | Life (s) | Peak changed pixels in samples |\n|---|---:|---:|---:|---:|\n'+'\n'.join(sections)+'\n')

if __name__=='__main__':render(sys.argv[1],Path(sys.argv[2]).resolve(),sys.argv[3])
