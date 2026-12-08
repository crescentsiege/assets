"""Check the Warrior page budgets and cross-domain bindings in the prospective profile."""
import tomllib
import wave

from PIL import Image


def check_warrior(root, tables):
    skills = [tables['skills'][i] for i in range(981,987)]
    caps = [tables['skill_pages'][i]['max'] for i in (1,2)]
    assert caps == [7,7]
    settings = tomllib.loads((root/'src/profile/m9/skills.toml').read_text())
    assert settings['hotkeys']['cooldown']['shape'] == 'fan'
    margins = settings['skills']
    assert margins['range_margin'] == margins['range_margin_ground'] == 0
    assert margins['range_target_radius'] and not margins['range_caster_radius'] and margins['range_tolerance']==1
    expected = [('target','friends_other',10),('target','enemies',12),('around_self','party',0),
                ('target','enemies',2.35),('around_self','enemies',0),('target','enemies',2.55)]
    assert [(s['aim'],s['affects'],s['range']) for s in skills] == expected
    effects = tables['skill_effects']
    assert [effects[982,n]['kind'] for n in (0,1)] == ['taunt','status']
    assert all(effects[982,n]['affects']=='npcs' for n in (0,1))
    for number in (984,986):
        assert effects[number,0]['kind']=='strike' and effects[number,1]['after_hit']
    for number in (983,985):
        area=effects[number,0]
        assert area['center']=='caster' and area['radius']==tables['skills'][number]['aim_radius']
    textures=set()
    stages=[]
    audio=set()
    for s in skills:
        for hand in (1200,1202,1208,1210):
            item=tables['items'][hand]
            assert item['kind'] in s['weapon'] and s['weapon_hand']=='right'
        bound=[tables['effects'][s[tag]] for tag in ('cast_effect','release_effect','target_effect') if tag in s]
        status=tables['statuses'].get(s['id'],{})
        if 'effect' in status:
            bound.append(tables['effects'][status['effect']])
        for binding in bound:
            data=tomllib.loads((root/'package'/binding['effect']).with_suffix('.effect.toml').read_text())
            stages.append(binding['id'])
            for p in data['part']:
                textures.update(p['frames'])
            if 'sound' in binding:
                assert binding['id']==s['release_effect']
                cue=tables['sound'][binding['sound']]['asset']
                audio.add(cue)
                with wave.open(str((root/'package'/cue).with_suffix('.wav'))) as wav:
                    assert wav.getframerate()==48000 and wav.getnchannels()==1 and .2<=wav.getnframes()/48000<=2
    assert len(audio)==6 and len(stages)==len(set(stages))
    assert len([i for i in stages if i < 2201]) == 13
    assert len([t for t in textures if t.startswith('fx/electives/warrior/')]) == 3
    for asset in textures:
        with Image.open((root/'package'/asset).with_suffix('.png')) as im:
            assert im.size==(128,128)
    print('Warrior: six electives, two seven-point pages, four weapon/nation combinations, 13 stages, three shared charts and six mono signatures.')
