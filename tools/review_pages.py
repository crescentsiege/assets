"""Render elective stage, alternate-kit and simultaneous cast strips from the staged bindings."""
import argparse
import csv
import math
from pathlib import Path
import shutil
import time

import numpy as np
from PIL import Image, ImageDraw
import review_a1 as viewer
import review_warrior as sheets
from check_lower_banks import read, rows, tables
from review_skill_context import CAMERA, model, obj, TARGET, TURN, compose_flight

KITS = {
    'rogue':('lunar_elf_f/linewalker','solar_human_f/knotrunner'),
    'mage':('lunar_elf_m/leadsman','solar_beast_m/sunplumb'),
    'priest':('human_f/starter/ferrylight','solar_human_m/banksinger'),
}


def arrow_rows(delta):
    """Centres of shaft-length connected marks in the control-subtracted frame."""
    mask = Image.fromarray((delta > 38).astype('uint8')).copy()
    heights = []
    for y, x in zip(*np.nonzero(np.asarray(mask))):
        point = (int(x), int(y))
        if mask.getpixel(point) != 1:
            continue
        ImageDraw.floodfill(mask, point, 2)
        ys, xs = np.where(np.asarray(mask) == 2)
        if np.ptp(xs) >= .05 * mask.width:
            heights.append(float(ys.mean()))
        ImageDraw.floodfill(mask, point, 0)
    return sorted(heights)


def check_sprite_colour(groups, captures, destination):
    # Include the alternate kits and simultaneous casts. Ignore unmodified actor
    # pixels so a pale face or bright rim on a shield cannot dominate the result.
    def pixels(folder, frame):
        with Image.open(captures/folder/f'f{frame}.png') as image:
            return np.asarray(image.convert('RGB'), dtype='int16')

    with (destination/'sprite-colour.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['sequence','frame','changed','near_white','separate_arrows'])
        for sequences in groups.values():
            for sequence in sequences:
                opening = 0
                for frame in range(5):
                    rendered = pixels(sequence, frame)
                    delta = np.abs(rendered - pixels(sequence+'-actors', frame)).max(axis=2)
                    changed = rendered[delta > 12]
                    white = np.count_nonzero(changed.min(axis=1) >= 242)
                    if white > max(8, .05 * len(changed)):
                        raise ValueError(f'{sequence} frame {frame}: {white}/{len(changed)} effect pixels near white')
                    count = ''
                    if sequence == 'rain-on-tin-projectile' and frame in (3, 4):
                        rows = arrow_rows(delta)
                        count = len(rows)
                        if count != 3 or min(np.diff(rows)) < 3 or rows[-1] - rows[0] <= opening:
                            raise ValueError(f'{sequence} frame {frame}: expected three opening shafts, found {rows}')
                        opening = rows[-1] - rows[0]
                    writer.writerow([sequence,frame,len(changed),white,count])


def stage_comparisons(role, captures, destination, baseline):
    stages = {'rogue': [('rain-on-tin-projectile', 'Rain on Tin · three-arrow flight'),
                        ('bank-runner-release', 'Bank Runner · release')],
              'mage': [('lensfall-cast', 'Lensfall · faceted glass cast')]}
    for stage,title in stages.get(role, []):
        sheet=Image.new('RGB',(1502,1174),'#19222a')
        pen=ImageDraw.Draw(sheet)
        pen.text((8,10), title,font=viewer.font(22),fill='#f4dfb9')
        for half,folder in enumerate((baseline/stage,captures/stage)):
            for frame in range(6):
                x,y=4+frame%3*500,45+half*560+frame//3*280
                label='expiry' if frame==5 else f'frame {frame+1}'
                pen.text((x,y),('After' if half else 'Before')+' · '+label,font=viewer.font(16),fill='#dddfda')
                with Image.open(folder/f'f{frame}.png') as source:
                    sheet.paste(source.convert('RGB'),(x,y+23))
        sheet.save(destination/(stage+'-comparison.png'))


def render(role, store, channel, supplemental, baseline=None):
    dest=Path('/tmp/cs-review')/('a5-'+role)
    work=viewer.ROOT/'out'/('a5-'+role)/'review'
    dest.mkdir(parents=True,exist_ok=True)
    work.mkdir(parents=True,exist_ok=True)
    sheets.WORK=work
    viewer.STORE=store
    fx,stats=rows('effects'),rows('statuses')
    skills=[s for s in tables('skills') if s['icon'].startswith(f'ui/icons/electives/{role}/')]
    groups,labels={},{}
    cue_ids=[]
    base='crescent.base@0.1.0'
    product='crescent.elective.'+role
    fixture='crescent.socket.'+role
    dependencies=[base]
    if supplemental:
        preview=work/'preview'
        for folder in ('fx','ui/icons','sound'):
            path=Path(folder)/'electives'/role
            shutil.copytree(viewer.PACKAGE/path,preview/path,dirs_exist_ok=True)
        manifest=(viewer.PACKAGE/'package.toml').read_text().split('[audio]')[0]
        (preview/'package.toml').write_text(manifest.replace('crescent.base',product))
        viewer.command('cs-pack','build',preview,'--out',store)
        dependencies.append(product+'@0.1.0')
    flights=work/'socket'
    flights.mkdir(exist_ok=True)
    fixture_deps='\n'.join(f'"{p.split("@")[0]}"="=0.1.0"' for p in dependencies)
    (flights/'package.toml').write_text(f'name="{fixture}"\nversion="0.1.0"\n[depends]\n{fixture_deps}\n')
    spawn=0.06

    camera=CAMERA.replace('look_at=[0,1.02,0]','look_at=[0.65,1.02,0]').replace('vertical_fov_deg=24','vertical_fov_deg=27')

    def show(key,actors,effects,ages,titles,group):
        sheets.compare_sequence(key,actors,effects,[spawn+t for t in ages],camera)
        sheets.compare_sequence(key+'-actors',actors,'',[spawn+t for t in ages],camera)
        groups.setdefault(group,[]).append(key)
        labels[key]=titles

    for skill in skills:
        name=Path(skill['icon']).stem
        source={k:fx[skill[k+'_effect']] for k in ('cast','release','projectile','target') if k+'_effect' in skill}
        status=stats.get(skill['id'],{})
        if 'effect' in status:source['held']=fx[status['effect']]
        cue_ids.append(next(r['sound'] for r in source.values() if 'sound' in r))
        for alt,kit in enumerate(KITS[role]):
            if role=='rogue':
                stance='bow' if skill['weapon']==[5] or (alt and 5 in skill['weapon']) else 'dagger'
            else:stance='staff' if role=='mage' else ('shield' if alt else 'mace')
            char=f'chr/{kit}/equipped/{stance}.cschr'
            # The entity profile resolves a right-hand mace before a left shield.
            clip_stance='mace' if role=='priest' else stance
            action=skill['release_action']+'_'+clip_stance
            start=np.array([-4.,0,0])
            gap=2 if alt and skill['range'] and skill['range']<3 else 8
            end=start+[gap,0,0]
            is_friend=skill['affects'] in ('friends','friends_other','party')
            close=skill['aim']=='around_self'
            ally=start+[2.5,0,.8] if close else end
            target_pos=ally if is_friend else end
            victim='chr/lunar_human_m/ropewatch/equipped/shield.cschr' if is_friend else TARGET
            pose='stance_idle_shield' if is_friend else 'idle'
            def pose_actor(asset,clip,where,turn,joint):
                (label,act,frame),local=model(asset,clip,.52,max(0,joint))
                return (obj(label,where,turn,f'clip="{act}"\nframe={frame}'),
                        where+(TURN if turn>0 else TURN.T)@local if joint>=0 else where)
            joint=skill.get('projectile_joint',skill.get('release_joint',17))
            caster,hand=pose_actor(char,action,start,math.pi/2,joint)
            target,contact=pose_actor(victim,pose,target_pos,-math.pi/2,skill.get('target_joint',-1))
            if is_friend and close:
                target+=pose_actor(TARGET,'idle',end,-math.pi/2,-1)[0]
            if close and not is_friend:
                target+=pose_actor(TARGET,'idle',start+[2.4,0,.5],-math.pi/2,-1)[0]
            actors=caster+target
            initial_actors=actors
            if 'cast' in source:
                cj=skill['cast_joints'][0]
                casting,cast_socket=pose_actor(char,skill['cast_action']+'_'+clip_stance,start,math.pi/2,cj)
                initial_actors=casting+target
            if skill['aim']=='ground':contact=end
            delay=skill['cast_time']
            travel=0
            if 'projectile' in source:
                local=TURN.T@(contact-hand)
                travel=float(np.linalg.norm(local)/skill['projectile_speed'])
            combined=''
            end_time=0
            for phase,binding in source.items():
                asset=binding['effect']
                path=(viewer.PACKAGE/asset).with_suffix('.effect.toml')
                life=read(str(path))['life']
                point={'cast':cast_socket if 'cast' in source else hand,
                       'release':start if skill.get('release_joint')==-1 else hand,
                       'projectile':hand,'target':contact,'held':target_pos}[phase]
                offset=0 if phase=='cast' else delay+(travel if phase in ('target','held') else 0)
                headings=[math.pi/2]
                if phase=='projectile':
                    unique=name+('-solar' if alt else '-lunar')
                    recipe=flights/'flights'/(unique+'.effect.toml')
                    recipe.parent.mkdir(exist_ok=True)
                    compose_flight(recipe,path.read_text(),local/travel,np.zeros(3),travel)
                    asset='flights/'+unique+'.cseffect'
                    count=skill.get('projectile_count',1)
                    headings=[math.pi/2+(i-(count-1)/2)*skill.get('projectile_spread',0) for i in range(count)]
                    life=travel
                sample=''.join(sheets.part(asset,point,a,spawn) for a in headings)
                combined+=''.join(sheets.part(asset,point,a,spawn+offset) for a in headings)
                end_time=max(end_time,offset+life)
                if not alt:
                    ages=[life*f for f in (.04,.23,.48,.71,.91)]+[life+1.0]
                    titles=[f'{phase}  {t:.2f}s' for t in ages[:-1]]+['expired']
                    show(name+'-'+phase,initial_actors if phase=='cast' else actors,sample,ages,titles,name)
            if alt:
                # Include flight and arrival even when a long-lived status follows.
                onset=delay+travel
                ages=[.05,max(.10,delay+.45*travel),max(.22,onset+.09),max(.42,onset+.35),max(onset+.54,end_time*.87),end_time+1.1]
                titles=[f'{stance} {gap}m  {t:.2f}s' for t in ages[:-1]]+['expired']
                show(name+'-alternate',actors,combined,ages,titles,name)
            if not alt and name in ('bank-runner','coal-breath','flood-bell'):
                # Two simultaneous fires with independent origins and one held band per recipient.
                second=start+[2.5,0,.8]
                partner,_=pose_actor(char,action,second,-math.pi/2,-1)
                crowd=caster+partner+pose_actor(TARGET,'idle',end,-math.pi/2,-1)[0]
                fire=source['release']['effect']
                parts=sheets.part(fire,start,math.pi/2,spawn)+sheets.part(fire,second,-math.pi/2,spawn)
                if 'held' in source:
                    for pos in (start,second):parts+=sheets.part(source['held']['effect'],pos,math.pi/2,spawn)
                life=max(read(str((viewer.PACKAGE/b['effect']).with_suffix('.effect.toml')))['life']
                         for b in source.values())
                ages=[.09,.32,.59,.82,max(.96,life*.86),life+1.1]
                show('party',crowd,parts,ages,[f'{t:.2f}s' for t in ages[:-1]]+['expired'],'party')

    if (flights/'flights').is_dir():
        viewer.command('cs-pack','build',flights,'--out',store)
        dependencies.append(fixture+'@0.1.0')
    # Each inspection release is independent of the shipping channel.
    channel='elective-review-'+role if supplemental or len(dependencies)>1 else channel
    args=[item for pkg in dependencies for item in ('--package',pkg)]
    if supplemental or len(dependencies)>1:
        viewer.command('cs-pack','release','--out',store,'--realm','crescent-dev','--channel',channel,
                       '--number',str(time.time_ns()//1_000_000),'--created','2026-12-02T23:00:00Z',*args)
    tool=['cs-viewer',str(store),'--unsigned','--channel',channel,'--run-captures',str(work/'captures'),
          '--report',str(work/'report')]
    sheets.measure(tool,groups,labels,role.title()+' electives',work,dest)
    check_sprite_colour(groups,work/'captures',dest)
    if baseline is not None:
        stage_comparisons(role,work/'captures',dest,baseline)
    sheets.listening(skills,cue_ids,product+'@0.1.0' if supplemental else base,dest)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('role',choices=KITS)
    parser.add_argument('store',type=Path)
    parser.add_argument('channel')
    parser.add_argument('--supplemental',action='store_true')
    parser.add_argument('--before',type=Path,help='directory of original stock capture sequences for paired sheets')
    args=parser.parse_args()
    render(args.role,args.store.resolve(),args.channel,args.supplemental,args.before)
