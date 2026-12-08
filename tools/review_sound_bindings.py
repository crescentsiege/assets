"""Check the pre-integration event assignments against the released sound and effect assets."""
import json
from pathlib import Path
import subprocess
import tomllib

from review_a1 import ROOT, PACKAGE
from review_a3_sets import DEST


def read(path):
    return tomllib.loads(path.read_text())


def review(store):
    manifest = json.loads(subprocess.check_output([
        'cs-pack', 'inspect', str(store), '--package', 'crescent.base@0.1.0', '--json']))
    assets = {entry['id']: entry['kind'] for entry in manifest}
    sound = ROOT / 'src/sound'
    cues = [cue for path in sorted((sound / 'bindings').glob('*.toml'))
            for cue in read(path)['cue']]
    ids = {cue['id'] for cue in cues}
    assert len(ids) == len(cues) == 126
    assert all(assets[cue['asset']] in {'audio', 'sound'} for cue in cues)

    assignments = read(sound / 'events.toml')
    assert set().union(*(row['variants'] for row in assignments['event'])) == ids
    for group, count in [('creatures',8), ('residents',6), ('equipment',16), ('armour',8)]:
        rows = assignments[group]
        assert len(rows) == count, group
        for name, values in rows.items():
            assert all(value in ids for key, value in values.items() if key != 'stance'), name
    for name in ('audio','player'):
        assert set(assignments[name].values()) <= ids

    stages = read(ROOT / 'src/fx/effects.toml')['row']
    skills = read(ROOT / 'src/fx/skill-stages.toml')['skill']
    stage_ids = {row['id'] for row in stages}
    assert len(stage_ids) == len(stages) == 19 and len(skills) == 8
    assert all(assets[row['effect']] == 'effect' for row in stages)
    assert all(row['sound'] in ids for row in stages if 'sound' in row)
    assert {value for skill in skills for key,value in skill.items() if key.endswith('_effect')} == stage_ids

    libraries = sorted(PACKAGE.glob('**/*.csclips'))
    inspected = 0
    for library in libraries:
        for clip in read(library)['clip']:
            markers = {e['kind']:e['frame'] for e in clip['events']}
            name = clip['name']
            if name in {'idle', 'die'}:
                assert 'sound0' in markers, (library, name)
            elif name in {'walk','run','walk_back'}:
                assert markers['sound0'] < markers['sound1'], (library, name)
            elif name in {'attack','attack2'} or name.startswith('attack_') and 'moving' not in name:
                assert markers['sound0'] < markers['hit0'], (library, name)
            if 'trail_start' in markers:
                assert markers['trail_start'] < markers['hit0'] < markers['trail_end'], (library, name)
            inspected += 1

    folder = DEST / 'sound-bindings'
    folder.mkdir(exist_ok=True)
    (folder / 'REVIEW.md').write_text(
        '# Starter event assignments\n\n'
        f'{len(cues)} distinct cues and {len(stages)} effect stages resolve in the package manifest. '
        f'{len(skills)} skills, 16 equipment pieces, eight armour sets, six residents and eight creatures have authored assignments. '
        f'Checked {inspected} clips across {len(libraries)} timeline libraries for breath, gait, attack, trail and death markers. '
        'The assignments are source inputs for profile integration. This set adds zero mesh triangles and zero textures.\n')
