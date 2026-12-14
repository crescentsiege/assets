"""Validate nursery, pennant and daily-draw joins against the shipping tables and profiles."""
from check_charter import ROOT,read,rows
from check_budgets import glb,primitives,triangle_count
from PIL import Image
from math import isfinite


def catalogue(kinds, items):
    profile = 'package/profile/'
    for name in ('stalls','world/stalls','ui/stalls','item_extras','world/item_extras','ui/item_extras',
                 'companions','world/companions'):
        assert read(profile+name+'.toml') == read('src/profile/m13/'+name+'.toml'), name
    for name in ('mall_offers','preview_items','fortune_cards','fortunes','fortune_weights'):
        assert read('package/tables/'+name+'.toml') == read('src/tables/'+name+'.toml'), name
    shared = read(profile+'stalls.toml')
    server = read(profile+'world/stalls.toml')
    assert set(shared['stall']) == {'enabled', 'places'} and shared['stall']['enabled']
    assert shared['mall'] == {'enabled': True} and server['mall'] == {'deliver': 'bag'}
    zones = server['stall']['forbidden_zones']
    assert len(zones) <= 256 and set(zones) <= rows('zones').keys()
    styles = server['stall']['styles']
    assert 1 <= len(styles) <= 16 and len({s['style'] for s in styles}) == len(styles)
    assert all(0 <= s['style'] <= 255 and 1 <= s['board'] <= 16 for s in styles)
    client = read(profile+'ui/stalls.toml')['mch']
    assert client['stall']['board_when'] == '!gm'
    assert {s['style'] for s in styles} == {s['style'] for s in client['stall']['styles']}
    registry = read('package/profile/ui/windows.toml')
    for style in client['stall']['styles']:
        peer = next(s for s in styles if s['style'] == style['style'])
        board = style['board']
        cells = client['cells'][board]['board']
        assert 0 <= style['board_cells'] <= 16 and style['board_cells'] == peer['board'] == len(cells)
        assert -(2**31) <= style['board_gap'] < 2**31 and isfinite(style['offset'])
        assert (ROOT/'package'/style['model']).is_file()
        layout = read('package/'+registry[board]['layout'])['root']
        assert set(cells) <= {n['id'] for n in layout['children'] if n['kind'] == 'area'}
    places = shared['stall']['places']
    assert 1 <= places <= 32
    for window in ('stall_setup', 'stall_buy'):
        assert len(client['cells'][window]['stall']) == len(client['cells'][window]['stall_counts']) == places

    offered = read('src/tables/mall_offers.toml')['row']
    cells = client['cells']['mall']['mall']
    assert len(offered) <= 1024 and len({r['id'] for r in offered}) == len(offered)
    assert len({(r['page'],r['place']) for r in offered}) == len(offered)
    for r in offered:
        assert 0 <= r['id'] < 2**32 and 1 <= r['price'] < 2**64
        assert 1 <= r['count'] <= 64 * items[r['item']]['stack_max']
        assert 0 <= r['page'] < 32 and 0 <= r['place'] < len(cells) <= 64
        assert 0 <= r.get('limit', 0) < 2**32

    strings = {k:v for p in (ROOT/'package/strings/en').glob('*.toml') for k,v in read(p).items()}
    # The board cannot open a stock confirmation without its localized question.
    board = {key: strings['board.sale.' + key] for key in
             ('confirm_register.buy', 'confirm_register.sell', 'confirm_trade', 'trade_sent', 'no_reply')}
    for key in ('confirm_register.buy', 'confirm_register.sell', 'confirm_trade'):
        assert '{fee}' in board[key], key
    assert all('{name}' in board[key] for key in ('confirm_trade', 'trade_sent'))
    assert board['no_reply']
    fortune = rows('fortunes')
    cards = read('src/tables/fortune_cards.toml')['row']
    weights = read('src/tables/fortune_weights.toml')['row']
    assert len(fortune) <= 1024 and len(cards) <= 256
    assert {r['fortune'] for r in weights} == fortune.keys()
    assert len({r['card'] for r in cards}) == len(cards)
    for card in cards:
        uv = card['uv']
        assert 0 <= card['card'] < 256
        assert len(uv['min']) == len(uv['max']) == 2
        assert all(0 <= lo < hi <= 1 for lo,hi in zip(uv['min'],uv['max']))
    for w in weights:
        row = fortune[w['fortune']]
        assert 0 <= row['id'] < 65536 and 0 <= row['stars'] <= 8
        assert strings[row['title']] and strings[row['text']]
        assert 0 < w['weight'] < 2**32 and rows('skills')[w['skill']]['aim'] == 'self'

    outfits = list(rows('preview_items').values())
    assert len(outfits) <= 4096 and {n for row in outfits for n in row['nations']} == {1, 2}
    for row in outfits:
        assert 0 <= row['tab'] <= 7 and 0 <= row['sub_tab'] <= 7 and 0 <= row['order'] < 65536
        assert len(row['with']) <= 8 and {row['item'], *row['with']} <= items.keys()
        assert len(row['nations']) <= 8 and set(row['nations']) <= {1, 2}
        assert strings[row['name']] and strings[row['text']]
    cue = read(profile+'ui/item_extras.toml')['ixc']['seal']['sound']
    assert cue in {r['asset'] for r in read('package/tables/sound.toml')['row']}
    assert (ROOT/'package'/cue).with_suffix('.wav').is_file()
    extras = read(profile+'item_extras.toml')
    extras_world = read(profile+'world/item_extras.toml')
    assert set(extras['fortune']) == {'enabled', 'cards'} and extras['fortune']['enabled']
    assert 1 <= extras['fortune']['cards'] <= 32
    assert set(extras_world['fortune']) == {'per_day'} and 0 <= extras_world['fortune']['per_day'] <= 255
    seal = extras['char_seal']
    assert set(seal) == {'enabled', 'seal_items', 'sealed_items', 'result'} and seal['enabled']
    for key in ('seal_items','sealed_items'):
        assert 1 <= len(seal[key]) <= 16 and set(seal[key]) <= items.keys()
    assert seal['result'] in seal['sealed_items'] and items[seal['result']]['stack_max'] == 1
    assert not items[seal['result']].get('no_trade', False)
    assert read('package/tables/companion_kinds.toml')['row'] == list(kinds.values())
    assert 1 <= len(kinds) <= 4096 and len({r['key'] for r in kinds.values()}) == len(kinds)
    defaults = {'familiar': {'assist','protect','loot'}, 'guard': {'hide','guard','hold','watch','formation','rest'}}
    for r in kinds.values():
        allowed = defaults[r['role']]
        stances = r.get('stances', allowed)
        assert stances and set(stances) <= allowed and r['stance'] in stances
        assert 1 <= r['id'] <= 65535 and 0 <= r['speed'] <= 50
        assert 1 <= r.get('level_max',1) <= 1000 and .5 <= r.get('follow_distance',3) <= 20
        assert all(0 <= r.get(stat+'_level',0) <= 100000 for stat in ('hp','mp','attack','defence'))
    assert 0 < items[702]['familiar_food'] <= 10000


def check():
    kinds=rows('companion_kinds');items=rows('items');effects=read('src/tables/skill_effects.toml')['row']
    catalogue(kinds, items)
    otter,guard=kinds[1],kinds[2]
    shared = read('src/profile/m13/companions.toml')['familiars']
    world = read('src/profile/m13/world/companions.toml')['familiars']
    assert set(shared) == {'slot', 'loot_supply'} and shared.keys().isdisjoint(world)
    assert set(world['zones']) <= rows('zones').keys()
    assert 0 <= world['satiety_start'] <= 10000 and 0 <= world['satiety_decay'] <= 10000
    assert 0 <= world['experience_percent'] <= 1000 and .2 <= world['loot_interval'] <= 10
    assert all(isfinite(world[k]) and world[k] >= 0 for k in ('loot_range','owner_range'))
    assert 0 <= read('src/profile/m13/world/companions.toml')['guards']['max'] <= 16
    assert otter['role']=='familiar' and guard['role']=='guard' and guard['stance']=='hold'
    assert items[700]['familiar']=='egg' and items[700]['familiar_kind']==otter['id']
    harness=items[otter['item']];assert harness['slots']==[shared['slot']] and harness['stack_max']==1
    assert rows('equipment_slots')[shared['slot']]['role']=='other' and items[702]['familiar_food']>0
    assert shared['loot_supply']=='number = 703' and 703 in items and rows('inventory_areas')[3]['kind']=='companion'
    for kind in kinds.values():
        if 'stances' in kind:
            stances = kind['stances']
            assert isinstance(stances, list) and 1 <= len(stances) <= 16, f"{kind['key']}: stances must contain 1–16 entries when given"
        tpl=rows('npc_templates')[kind['template']]
        look=next(r for r in read('package/tables/looks.toml')['row'] if r['id']==tpl['look'])
        desc=read('package/'+look['character']);clips=read('package/'+desc['clips'])['clip']
        # Preserve the original timing and size bounds for each companion.
        assert len(desc['parts'])>=4
        assert len(clips)==14 and all(c['rate']==30 for c in clips)
        lod=[0]*4
        for section in desc['parts'].values():
            part=glb(section)
            by_level={n['name']:n['mesh'] for n in part['nodes'] if 'mesh' in n}
            for i in range(4):
                lod[i]+=sum(triangle_count(part,p) for p in primitives(part,by_level[f'lod{i}']))
        lo,hi=(550,780) if kind['role']=='familiar' else (1200,1750)
        assert len(lod)==4 and lo<=lod[0]<=hi and lod==sorted(lod,reverse=True)
        with Image.open(ROOT/'package'/look['character'].replace('creature.cschr','hide.png')) as tex:assert tex.size==(512,512)
    assert {e['familiar_action'] for e in effects if e['kind']=='familiar'}=={'summon','dismiss'}
    assert any(e.get('companion')==guard['id'] for e in effects)
    assert rows('skills')[973]['required']<=otter['level_max'] and rows('skills')[973]['affects']=='owner'
    assert any(r['service']==2 and r['success']['familiar']=='hatch' for r in read('src/tables/service_recipes.toml')['row'])
    nursery = next(r for r in read('src/tables/item_services.toml')['row'] if r['id'] == 2)
    recipes = {r['success'].get('familiar'): r for r in read('src/tables/service_recipes.toml')['row'] if r['service'] == 2}
    rename = recipes['rename']
    assert nursery['text'] == 'optional' and rename['text'] == 'required'
    assert rename['success']['target'] == 'keep' and rename['success']['consume'] == [1]
    tag, = rename['materials']
    assert tag['count'] == 1 and any(r['shop'] == 3 and r['item'] == tag['item'] for r in read('src/tables/shop_items.toml')['row'])
    morph = recipes['transform']
    new_item = items[morph['success']['change_to']]
    tidecrest = kinds[new_item['familiar_kind']]
    assert morph['success']['target'] == 'change' and morph['success']['consume'] == [1]
    assert tidecrest['id'] != otter['id'] and tidecrest['template'] != otter['template']
    assert tidecrest['item'] == new_item['id'] and new_item['slots'] == harness['slots']
    assert new_item['stack_max'] == 1 and new_item['familiar'] == 'familiar'
    stone, = morph['materials']
    assert stone['count'] == 1 and items[stone['item']]['level_min'] == 4 and items[tag['item']]['level_min'] == 1
    assert any(r['shop'] == 3 and r['item'] == stone['item'] for r in read('src/tables/shop_items.toml')['row'])
    assert morph['match'][0]['condition'] == "familiar.kind = 1 & familiar.level >= 4"
    assert set(rows('skills')[973]['familiar_kinds']) == {otter['id'], tidecrest['id']}
    bird = kinds[4]
    egg = items[710]
    assert (egg['familiar'], egg['familiar_kind']) == ('egg', bird['id'])
    assert items[bird['item']]['familiar_kind'] == 4 and items[bird['item']]['slots'] == [shared['slot']]
    assert bird['stance'] == 'loot' and set(bird['stances']) == set(otter['stances'])
    assert any(r['shop'] == 3 and r['item'] == 710 and r['price'] == egg['price'] for r in read('src/tables/shop_items.toml')['row'])
    hatch, = (r for r in read('src/tables/service_recipes.toml')['row']
              if r['service'] == 2 and r['match'][0]['condition'] == 'number = 710')
    assert hatch['success']['familiar'] == 'hatch' and hatch['cost'] == 2 and hatch['chance'] == 1000000
    assert rename['match'][0]['condition'] == 'familiar.kind in [1, 3, 4]'
    assert nursery['inputs'][0]['accept'] == 'number in [700, 701, 709, 710, 711]'
    ability = rows('skills')[1340]
    assert ability['familiar_kinds'] == [4] and ability['required'] <= bird['level_max'] and ability['familiar_auto']
    assert any(r['skill'] == 1340 and r.get('stat') == 'mp' and r['amount'] == 6 for r in effects)
    cards={r['card']:r for r in read('src/tables/fortune_cards.toml')['row']}
    weights=read('src/tables/fortune_weights.toml')['row'];assert [r['weight'] for r in weights]==[5,3,2]
    for w in weights:
        f=rows('fortunes')[w['fortune']]
        with Image.open((ROOT/'package'/cards[f['card']]['picture']).with_suffix('.png')) as im:assert im.size==(256,256)
    blessing=next(e for e in effects if e['skill']==weights[1]['skill']);assert blessing['kind']=='over_time' and blessing['total']>0
    cfg=read('src/profile/m13/item_extras.toml');assert read('src/profile/m13/world/item_extras.toml')['fortune']['per_day']==1 and cfg['fortune']['cards']==3 and cfg['char_seal']['result'] in items
    assert rows('form_choices')[1]['skill']==975 and rows('forms')[1]['look']==321
    assert {i for r in rows('preview_items').values() for i in [r['item'],*r['with']]}==set(range(521,525))
    offers=rows('mall_offers');session=read('src/profile/m13/market-session.toml')
    assert offers[1]['item']==session['pennant'] and session['test_points']-offers[1]['price']==session['expected_points']
    registry=read('package/profile/ui/windows.toml')
    for key in ['sale_board','char_seal','fortune','mall','familiar_service','stall_setup','preview','showcase']:
        assert (ROOT/'package'/registry[key]['layout']).is_file()
    board = read('package/ui/layouts/sale_board.cslayout')['root']['children']
    by_id = {n['id']: n for n in board}
    frame, = (n for n in board if n['kind']=='window' and n['id']=='')
    assert by_id['string_page']['rect'][1] > frame['rect'][3]
    for kind in ('buy','sell'):
        headings = by_id['img_head_'+kind]
        for i, title in enumerate(('Trader','Notice','Price')):
            header = headings['children'][i]
            assert header['text']['literal'] == title
            assert headings['rect'][0]+header['rect'][0] == by_id[f'text_{i*6:02}']['rect'][0]
    stall = {n['id']:n['rect'] for n in read('package/ui/layouts/stall_setup.cslayout')['root']['children']}
    label, box = stall['text_title'], stall['edit_title']
    assert label[2] < box[0] or label[3] < box[1]
    def controls(node):
        yield node.get('id')
        for c in node.get('children',[]):yield from controls(c)
    menu=set(controls(read('package/ui/layouts/npc_menu.cslayout')['root']))
    assert all(c['control'] in menu for r in rows('npc_menus').values() for c in r['choices'])
    print('Market: four companions at four LODs with 30 Hz clips, nursery and loot conditions, eight wearable pennant fits, daily draw and four outfit parts checked.')
if __name__=='__main__':check()
