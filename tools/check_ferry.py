"""Check final-shape M8 source joins before the engine registers the transaction tables."""
from pathlib import Path
import tomllib


def check_ferry(root, keyed, visuals):
    package = root / 'package'
    strings = {}
    for folder in (package/'strings/en', root/'src/profile/m8/strings/en'):
        for source in folder.glob('*.toml'):
            if source.name != 'provenance.toml':
                strings.update(tomllib.loads(source.read_text()))

    def need(condition, message):
        if not condition:
            raise ValueError(f'Bellwater field trade: {message}')

    need(len(visuals) == len(keyed['item_looks']), 'duplicate model and body')
    stock = keyed['shop_items']
    for place, number in enumerate([501,502,503,504,521,522,523,524,530], 5):
        row = stock[1,0,place]
        need(row['item'] == number and row['price'] == keyed['items'][number]['price'], f'stock {place}')
    service = keyed['item_services'][1]
    need(service['preview'] and service['confirm'] in strings, 'Temper preview')
    need({r['role'] for r in service['inputs'] if r['required'] == 1} == {0,1}, 'Temper inputs')
    outcomes = {r['id']:r for r in service['outcomes']}
    need(outcomes[1]['sound'] in keyed['sound'], 'proof sound')
    need(all(r['text'] in strings for r in outcomes.values()), 'outcome text')
    forge = keyed['npc_menus'][keyed['npc_combat'][203]['menu']]
    need(any(c['action'] == 'service' and c['arg'] == service['id'] and c['label'] in strings
             for c in forge['choices']), 'smith service choice')

    for i in range(4):
        issue, proof = (keyed['items'][n+i] for n in (501,511))
        need(issue['model'] == proof['model'] and issue['classes'] == proof['classes'] == [i+1, i+5], 'weapon fit')
        plug = tomllib.loads((package/visuals[issue['model'],0]['plug']).read_text())
        need(plug['joint'] == ('hand_l' if i == 1 else 'hand_r') and ('trail' in plug) == (i != 1),
             f'plug for {issue["id"]}')
        recipe = keyed['service_recipes'][1,i+1]
        target, material = recipe['match']
        need(target == {'role':0,'condition':f'number = {501+i} & player.level >= 3'}
             and material == {'role':1,'condition':'number = 530'}, 'recipe selection')
        need(recipe['materials'] == [{'item':530,'count':1}] and recipe['cost'] == 4
             and recipe['chance'] == 1000000, 'temper charge')
        changed = recipe['success']
        need(changed['target'] == 'change' and changed['change_to'] == proof['id'] and changed['consume'] == [1]
             and changed['full_durability'] and changed['outcome'] in outcomes, 'temper result')
        need(recipe['failure']['target'] == 'keep' and not recipe['failure']['consume'], 'failed temper')
        produced = keyed['production'][1,i]
        need((produced['item'],produced['weight'],produced['nation']) == (issue['id'],1,0)
             and produced['level_min'] == produced['level_max'] == 4, 'field issue production')
    for n in range(521,525):
        garment = keyed['items'][n]
        fits = {body for model,body in visuals if model == garment['model']}
        need(fits == set(garment['races']) and len(fits) == 4, f'eligible bodies for {n}')
        for body in fits:
            need((package/visuals[garment['model'],body]['part']).is_file(), f'fitted part for {n}/{body}')
    for n in (*range(501,505),*range(511,515),*range(521,525),530):
        row = keyed['items'][n]
        need(row['name'] in strings and (package/Path(row['icon']).with_suffix('.png')).is_file(), f'item {n}')
    for (table,index), drop in keyed['drop_entries'].items():
        domain = {'item':'items','table':'drop_tables','produce':'production'}[drop['kind']]
        key = (drop['value'],0) if domain == 'production' else drop['value']
        need(table in keyed['drop_tables'] and key in keyed[domain], f'drop reference {table}/{index}')
    # ISV-100 consumes entries by index. The nested draw is immediate, and
    # fixed counts leave the next random value for the next eligible entry.
    entries = keyed['drop_entries']
    for table in range(301, 309):
        config = keyed['drop_tables'][table]
        need(config['mode'] == 'each' and config['rolls'] == 1, f'outer roll {table}')
        indices = sorted(index for number, index in entries if number == table)
        need(indices == ([0] if table < 305 else [0, 1]), f'draw indices {table}')
        need(entries[table,0]['value'] == 410+table-301, f'first salvage {table}')
    for table, chance in [(305,250000), (306,300000), (307,120000), (308,120000)]:
        gate = entries[table,1]
        result = ('item',530) if table < 307 else ('table',310)
        need((gate['kind'], gate['value']) == result and gate['chance'] == chance, f'second draw {table}')
    need(keyed['drop_tables'][310]['mode'] == 'one_of' and keyed['drop_tables'][310]['rolls'] == 1,
         'one weighted child draw')
    need([(entries[310,i]['kind'],entries[310,i]['value'],entries[310,i]['chance']) for i in (0,1)] ==
         [('item',530,3),('produce',1,1)], 'weighted child outcomes')
    need(all(d['count_min'] == d['count_max'] == 1 for d in entries.values() if 301 <= d['table'] <= 310),
         'fixed ferry item counts')
    areas = keyed['inventory_areas']
    need(areas[0]['kind']=='worn' and areas[1]['size']==32 and areas[2]['size']==96
         and areas[2]['pages']==4 and not areas[2]['weight'], 'storage capacity')

    # Both halves can be bought separately. Check the catalogue pairings as
    # well as the eight complete outfits rendered by the viewer.
    check_separate_pieces(package, keyed, visuals)


def check_separate_pieces(package, keyed, visuals):
    from functools import cache
    from check_budgets import glb, primitives, triangle_count

    @cache
    def counts(asset):
        doc = glb(asset)
        meshes = {node.get('name'):node.get('mesh') for node in doc['nodes']}
        return tuple(sum(triangle_count(doc, p) for p in primitives(doc, meshes[f'lod{i}']))
                     for i in range(4))

    for race, row in keyed['races'].items():
        base = tomllib.loads((package/row['select_character']).read_text())['parts']
        fixed = tuple(map(sum, zip(*(counts(path) for slot,path in base.items() if slot not in ('upper','lower')))))
        candidates = {slot:[(0,base[slot])] for slot in ('upper','lower')}
        for item in keyed['items'].values():
            if item.get('category') != 'armour' or (item.get('races') and race not in item['races']):
                continue
            for slot_id, slot in ((2, 'upper'), (3, 'lower')):
                if slot_id in item['slots']:
                    candidates[slot].append((item['id'],visuals[item['model'],race]['part']))
        for upper_id, upper in candidates['upper']:
            for lower_id, lower in candidates['lower']:
                if upper_id not in (521, 523) and lower_id not in (522, 524):
                    continue
                full, *lods = map(sum,zip(fixed,counts(upper),counts(lower)))
                if not (1500 <= full <= 3000 and all(abs(n/full-r) <= .10 for n,r in zip(lods,(.60,.30,.12)))):
                    raise ValueError(f'Ferry outfit {race}/{upper}/{lower} exceeds the character budget')
