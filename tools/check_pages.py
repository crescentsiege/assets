"""Check staged page investments, weapon eligibility and the shared art/audio budgets."""
import tomllib
import wave

from PIL import Image


def check_pages(root, tables):
    package=root/'package'
    for directory in sorted((package/'fx/electives').iterdir()):
        role=directory.name
        if role=='warrior':
            continue
        skills=sorted((r for r in tables['skills'].values() if r['icon'].startswith(f'ui/icons/electives/{role}/')),
                      key=lambda r:(r['tree'],r['order']))
        assert len(skills)==6 and [r['required'] for r in skills]==[3,5,7]*2
        class_id = skills[0]['classes'][0]
        assert all(tables['skill_pages'][r['page']]['max']==7 and r['classes']==[class_id, class_id+4] for r in skills)
        assert len([r for r in tables['skills'].values() if class_id in r.get('classes',[])
                    and (r.get('page') or r['required'] <= 30)])==12
        paths=set()
        cues=set()
        charts=set()
        for s in skills:
            # Check the actual equipped Sedge item kinds and hand slots in both nations.
            for kind in s['weapon']:
                for nation_base in (1200,1208):
                    hand_items=[tables['items'][i] for i in range(nation_base,nation_base+8)]
                    usable=[item for item in hand_items if item['kind']==kind and class_id in item['classes']]
                    assert usable
                    hand=s.get('weapon_hand','either')
                    if hand!='either':
                        assert any((0 if hand=='right' else 1) in item['slots'] for item in usable)
            if s['aim']=='around_self':
                assert s['aim_radius']>0
            else:
                assert s['range']>0
            payload=[r for (sid,_),r in tables['skill_effects'].items() if sid==s['id']]
            assert payload and all(r.get('radius',0)==s.get('aim_radius',0) for r in payload)
            if any(r.get('after_hit') for r in payload):
                assert payload[0]['kind']=='strike'
            for r in payload:
                if r['kind']=='over_time':
                    ticks=int(r['duration']/r['interval'])
                    assert ticks>0 and r['total']%ticks==0
            bindings=[tables['effects'][s[k]] for k in ('release_effect','cast_effect','projectile_effect','target_effect') if k in s]
            status=tables['statuses'].get(s['id'],{})
            if 'effect' in status:bindings.append(tables['effects'][status['effect']])
            for binding in bindings:
                path=(package/binding['effect']).with_suffix('.effect.toml')
                paths.add(path)
                data=tomllib.loads(path.read_text())
                assert data['life']>=.4
                for part in data['part']:charts.update(part['frames'])
                if 'sound' in binding:
                    asset=tables['sound'][binding['sound']]['asset']
                    with wave.open(str((package/asset).with_suffix('.wav'))) as audio:
                        assert audio.getframerate()==48000 and audio.getnchannels()==1
                        assert .2<=audio.getnframes()/48000<=2
                    cues.add(asset)
        assert len(paths)<=18 and {p for p in paths if p.parent == directory}==set(directory.glob('*.effect.toml')) and len(cues)==6
        charts = {c for c in charts if (package/c).parent == directory}
        assert len(charts)<=3
        assert {(package/c).with_suffix('.png') for c in charts}==set(directory.glob('*.png'))
        for c in charts:
            with Image.open((package/c).with_suffix('.png')) as im:assert im.size in ((128,128),(256,256))
        print(f'{role.title()}: six new skills, {len(paths)} stages, {len(charts)} shared sheets and {len(cues)} signatures.')
