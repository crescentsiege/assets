"""Verify charter-session preconditions and final-shape references before engine integration."""
import tomllib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(p):return tomllib.loads((ROOT/p).read_text())
def rows(name):return {r['id']:r for r in read(f'src/tables/{name}.toml')['row']}
def check():
    session=read('src/profile/m11/charter-session.toml')
    profile=read('src/profile/m11/social.toml')['clans'];duties=rows('clan_duties');tiers=rows('clan_tiers')
    permissions = set("invite remove appoint notice disband transfer alliance symbol points_method clan_war donate".split())
    features = set("symbol alliance donate points_method clan_war clan_battle alt_page".split())
    for table, column, allowed in ((duties, "permissions", permissions), (tiers, "features", features)):
        for row in table.values():
            flags = row.get(column, [])
            assert 1 <= row["id"] <= 254 and isinstance(flags, list)
            assert len(flags) == len(set(flags)) and set(flags) <= allowed
    chief=duties[profile['chief_duty']];member=duties[profile['join_duty']]
    assert chief['chief'] and chief['max']==1 and 'appoint' in chief['permissions']
    assert member['permissions']==['donate'] and duties[3]['appointable'] and 'invite' in duties[3]['permissions']
    assert 'appoint' not in duties[3]['permissions'] and 'donate' in tiers[profile['create_tier']]['features']
    names=read('src/profile/m11/strings/en/charter.toml') | read('package/strings/en/exit.toml')
    assert all(r['label'] in names for r in [*duties.values(),*tiers.values()])
    assert profile['create_level']<=session['level'] and session['chief_money']>=profile['create_cost']
    assert session['gm_seed'].split() == ['points', session['donor'], str(session['national_points'])]
    assert session['expected_month_after_donation'] == session['national_points_month'] == session['national_points']
    assert session[profile['points_counter']]-session['donation']==session['expected_balance']
    assert session['expected_points']==session['donation'] and {'symbol','alliance'}<=set(tiers[session['expected_tier']]['features'])
    assert session['attachment'] in {r['id'] for r in read('package/tables/items.toml')['row']} and read('src/profile/m11/social.toml')['mail']['postage']['item']==session['quartermaster_postage']
    ranking = rows('rankings')[1]
    assert ranking['subject'] == 'clan' and ranking['score'] == 'points' and ranking['partition'] == 'nation'
    assert ranking['every'] == 900 and not ranking.get('at_midnight', False)
    settings = read('src/profile/m11/social.toml')['rankings']
    mark, = (m for m in settings['marks'] if m['ranking'] == ranking['id'])
    assert (mark['ranking'], mark['nation'], mark['from'], mark['to']) == (ranking['id'], 0, 1, ranking['clan_places'])
    assert any(t['mark']==mark['mark'] and (ROOT/'package'/t['texture']).with_suffix('.png').is_file()
               for t in settings['mark_textures'])
    clerk=rows('npc_combat')[210];assert {c['action'] for c in rows('npc_menus')[clerk['menu']]['choices']}=={'clan_create','clan_symbol'}
    print('Charter Hall: clerk, appointment permissions, parcel fixture, donation balance and two national ranking partitions checked.')
if __name__=='__main__':check()
