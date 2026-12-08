"""Build the authoring inputs for the later profile integration from the reviewed audio catalogues."""
from pathlib import Path
import json,tomllib,sys
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'src/sound'
sys.path.insert(0,str(ROOT/'src/fx'))
from starter import SKILLS
sys.path.insert(0,str(ROOT/'src/item/starter'))
from arsenal import SETS

def assign():
    records=[cue for p in sorted((HERE/'bindings').glob('*.toml')) for cue in tomllib.loads(p.read_text())['cue']]
    index={Path(c['asset']).stem:c['id'] for c in records}
    if len(set(index.values()))!=len(records):raise ValueError("conflicting cue IDs or file names")
    def row(section,values):
        return [section,*[f'{key} = {json.dumps(value)}' for key,value in values.items()],'']
    lines=[]
    lines+=row('[audio]',{'blow_sound':index['blow'],'rain_sound':index['rain'],'wind_sound':index['snow-wind'],'bird_sound':index['bird-call']})
    lines+=row('[player]',{'sound_move':index['boot-contact-a'],'sound_breathe':index['player-breath'],'sound_struck':index['player-hit-a'],'sound_attack':index['sword-swing-a'],'sound_death_a':index['player-death-a'],'sound_death_b':index['player-death-b']})
    for c in records:
        n=Path(c['asset']).stem
        if c['event'].startswith('creature.') and n.endswith('-call'):
            species=n.removesuffix('-call')
            lines+=row(f'[creatures."{species}"]',{slot:index[species+'-'+cue] for slot,cue in [('sound_breathe','call'),('sound_attack','attack'),('sound_struck','hit'),('sound_death_a','death'),('sound_death_b','death'),('special','special')]})
        elif n.endswith('-greet'):
            role=n.removesuffix('-greet');lines+=row(f'[residents."{role}"]',{'greeting':index[n],'service':index[role+'-service']})
    weapon_cues = {
        'one_handed': ('sword-swing-a','sword-impact-a'),
        'two_handed': ('sword-swing-a','sword-impact-a'),
        'dagger': ('knife-swing-a','knife-impact-a'),
        'bow': ('bow-release','arrow-impact-a'),
        'staff': ('mace-swing-a','mace-impact-a'),
        'mace': ('mace-swing-a','mace-impact-a'),
        'shield': ('shield-block-a','shield-block-b'),
    }
    for kit, (_, arms) in SETS.items():
        material = {'tideguard':'mail','gatekeeper':'mail','dapple':'leather','ember-runner':'leather',
                    'stillwater':'cloth','ochre':'cloth','votive':'mail','hearth':'leather'}[kit]
        lines += row(f'[armour."{kit}"]', {'movement': index[material+'-a']})
        for arm in arms:
            swing, impact = weapon_cues[arm.stance]
            lines += row(f'[equipment."{arm.name}"]', {'stance':arm.stance,'swing':index[swing],'impact':index[impact]})
    grouped={}
    for c in records:grouped.setdefault(c['event'],[]).append(c['id'])
    for event,ids in sorted(grouped.items()):lines+=row('[[event]]',{'name':event,'variants':ids})
    (HERE/'events.toml').write_text('\n'.join(lines))
    effects=[];skills=[];next_id=701
    for role,family in SKILLS.items():
        for skill,stages in family.items():
            slots={'label':skill}
            for i,(stage,*_) in enumerate(stages):
                asset=f'fx/starter/{role}/{skill}-{stage}'
                data={'id':next_id,'label':skill+'-'+stage,'effect':asset+'.cseffect'}
                if i==0:data['sound']=index[skill+'-cast']
                if stage in {'hit','guard','target','ward'}:data['sound']=index[skill+'-resolve']
                if stage=='projectile':
                    data.update(line_length=.52 if role=='rogue' else .36,line_head=[204,233,208,210],line_tail=[62,134,143,0])
                effects+=row('[[row]]',data)
                slot={'hit':'target','guard':'target','ward':'target','crown':'release'}.get(stage,stage)
                slots[slot+'_effect']=next_id
                if stage=='cast':slots['cast_joints']=[14 if skill=='reedshot' else 17]
                if stage=='release' or stage=='crown':slots['release_joint']=-1 if stage=='crown' or skill=='gate-step' else 17
                if slot=='target':
                    slots['target_joint'] = {'guard': 9, 'hit': 1}.get(stage, -1)
                    slots['target_ground']=stage=='ward' or skill=='cinder-ring'
                if slot=='projectile':
                    slots['projectile_joint']=14 if skill=='reedshot' else 17
                    slots['projectile_motion']='arc' if skill=='reedshot' else 'point'
                    slots['projectile_speed']=13 if skill=='reedshot' else 9
                next_id+=1
            skills+=row('[[skill]]',slots)
    (ROOT/'src/fx/effects.toml').write_text('\n'.join(effects))
    (ROOT/'src/fx/skill-stages.toml').write_text('\n'.join(skills))
if __name__=='__main__':assign()
