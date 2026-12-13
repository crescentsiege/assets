"""Verify the multiplayer test fixtures against the release inputs."""
import math
import shlex
import tomllib
from datetime import datetime
from pathlib import Path

from PIL import Image
from quest_givers import giver_templates

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "package"


def document(path):
    with (PACKAGE / path).open("rb") as stream:
        return tomllib.load(stream)


def rows(table):
    return document(f"tables/{table}.toml")["row"]


def keyed(table):
    return {r["id"]: r for r in rows(table)}


def fixture(test, milestone):
    prefix = f"CS_M{milestone}_EXIT_"
    values = {}
    for line in (ROOT / "exit" / f"{test}.env").read_text().splitlines():
        tokens = shlex.split(line, comments=True)
        if tokens:
            assignment, = tokens
            key, value = assignment.split("=", 1)
            assert key.startswith(prefix) and key.removeprefix(prefix) not in values
            values[key.removeprefix(prefix)] = value
    return values


def numbers(value):
    return [int(n) for n in value.split(",")]


def spawn(zone, template, position=None):
    from spawn_geometry import bounds, clearance
    server = document(keyed("zones")[zone]["server"])
    matches = [r for r in server["spawn"] if r["template"] == int(template)]
    assert matches, (zone, template)
    if position:
        point = list(map(float, position.split(",")))
        assert any(r["position"] == point if "position" in r else
                   clearance(point[0], point[2], bounds(r)) == 0 for r in matches), (zone, template, point)


def menu(template):
    return {r["action"]: r["arg"] for r in keyed("npc_menus")[keyed("npc_combat")[int(template)]["menu"]]["choices"]}


def skills():
    f = fixture("T-SKS-16", 9)
    zone = int(f["ZONE"])
    stats = keyed("stats")
    assert len(stats) == len({r["key"] for r in rows("stats")}) == len(rows("stats"))
    for pool in ("free_stat_points", "free_skill_points"):
        assert pool in {r["key"] for r in stats.values()}, f"T-SKS-16 needs a stats row for {pool}"
    assert all(stats[r["id"]]["key"] == r["ui_key"] for r in rows("creation_stats"))
    for key in ("TRAINER", "MONSTER"):
        spawn(zone, f[key], f[key+"_XYZ"])
    assert "skill_reset" in menu(f["TRAINER"])
    assert keyed("npc_templates")[int(f["MONSTER"])]["attackable"]
    book, effects = keyed("skills"), rows("skill_effects")
    expected = {}
    for row in sorted(effects, key=lambda r: r["skill"]):
        if book[row["skill"]].get("classes") and row["kind"] not in {"familiar", "summon", "choice"}:
            expected.setdefault(row["kind"], row["skill"])
    assert expected == {k:int(v) for k,v in (x.split(":") for x in f["KIND_SKILLS"].split(","))}
    items = {int(k):keyed("items")[int(v)] for k,v in (x.split(":") for x in f["CLASS_ITEMS"].split(","))}
    spends = {sid:(page, count) for sid,page,count in
              (map(int,x.split(":")) for x in f["PAGE_SPENDS"].split(","))}
    for sid in {*expected.values(), *(int(f[x]) for x in ("INSTANT","TIMED","AREA","BUFF","DEBUFF","HEAL"))}:
        sk = book[sid]
        assert sk["mp_cost"] <= 20 + 5*int(f["LEVEL"])
        assert not sk["weapon"] or items[sk["classes"][0]]["kind"] in sk["weapon"]
        if sk.get("page"):
            assert spends[sid] == (sk["page"],sk["required"]) and sk["required"] <= int(f["LEVEL"])
    assert book[int(f["INSTANT"])]["cast_time"] == 0 < book[int(f["TIMED"])]["cast_time"]
    assert book[int(f["AREA"])]["aim"] == "ground"
    assert any(r["skill"] == int(f["HEAL"]) and r.get("amount",0)>0 for r in effects)
    for key,good in (("BUFF",True),("DEBUFF",False)):
        effect, = [r for r in effects if r["skill"] == int(f[key]) and r["kind"] == "status"]
        assert effect["beneficial"] == good and keyed("statuses")[effect["status"]]["visible"]
    ais = keyed("npc_combat")
    ranged,special,healer = [ais[int(f[k])] for k in ("RANGED","SPECIAL","HEALER")]
    assert ranged["attack_style"] == "ranged" and ranged["cast_skill"] == int(f["RANGED_SKILL"])
    assert special["special_skill"] == int(f["SPECIAL_SKILL"])
    assert math.ceil(math.log(.001)/math.log1p(-special["special_chance"]/10000)) == int(f["SPECIAL_STRIKES"])
    assert "healer" in healer["flags"] and healer["heal_skill"] == int(f["HEALER_SKILL"])


def quests():
    f = fixture("T-NQS-18", 10)
    zone, giver, level = (int(f[k]) for k in ("ZONE","GIVER","LEVEL"))
    for key in ("GIVER","KILL_HANDIN","ITEM_HANDIN"):
        spawn(zone,f[key],f[key+"_XYZ"])
    kill, item = [int(f[k]) for k in ("KILL_QUEST","ITEM_QUEST")]
    for q in (keyed("quests")[kill], keyed("quests")[item]):
        assert giver in giver_templates(q) and not q.get("requires") and level >= q["level_min"]
    ks, = [r for r in rows("quest_steps") if r["quest"] == kill]
    its, = [r for r in rows("quest_steps") if r["quest"] == item]
    k, = ks["kills"]; need, = its["needs"]
    assert (k["templates"], k["count"], ks["npc"]) == ([int(f["KILL_TEMPLATE"])], int(f["KILL_COUNT"]), int(f["KILL_HANDIN"]))
    assert (need["item"], need["count"], need["consume"], its["npc"]) == (int(f["ITEM"]),int(f["ITEM_COUNT"]),True,int(f["ITEM_HANDIN"]))
    assert "quests" in menu(its["npc"])
    totals = {kind:sum(r["count"] for s in (ks,its) for r in s["rewards"] if r["kind"] == kind)
              for kind in ("money","experience")}
    assert totals["money"] == int(f["REWARD_COINS_EACH"])
    assert totals["experience"] + k["count"]*math.ceil(keyed("npc_combat")[k["templates"][0]]["experience"]/2) == int(f["XP_EACH"])
    ordered_tips = sorted(rows("tips"), key=lambda row: row["id"])
    minimum_levels = [row["levels"][0] for row in ordered_tips]
    assert minimum_levels == sorted(minimum_levels), "BLC-032 stops at the first higher level"
    eligible = [row for row in ordered_tips if row["levels"][0] <= level <= row["levels"][1]]
    assert any(row["id"] == int(f["TIP"]) and row["quest"] == {"quest": kill, "status": "done"}
               for row in eligible)
    party = document("profile/world/quests_party.toml")
    assert party["party"]["share_range"] == int(f["PARTY_RANGE_M"]) and party["quests"]["kill_credit"] == "party"
    events = {r["id"]:r for r in document(document(keyed("zones")[zone]["server"])["events"])["event"]}
    npc = keyed("npc_combat")[int(f["STORY_NPC"])]
    assert npc["talk"] == "event" and npc["talk_arg"] == int(f["DIALOGUE"])
    choices = events[npc["talk_arg"]]["do"][0]["choices"]
    assert int(f["SCENE_EVENT"]) in [r["event"] for r in choices]
    assert events[int(f["SCENE_EVENT"])]["do"] == [{"op":"story_scene","to":"self","scene":int(f["SCENE"])}]
    assert int(f["SCENE"]) in keyed("story_scenes")
    clerk_menu = keyed("npc_menus")[int(f["PARTY_CLERK"])]
    dispatch = events[2216]
    assert clerk_menu["id"] == int(f["PARTY_CLERK"])
    assert any(r["action"] == "party_board" for r in clerk_menu["choices"])
    assert dispatch["id"] in [r["event"] for r in choices]
    assert dispatch["do"] == [{"op":"open","window":"menu","arg":clerk_menu["id"]}]
    town_points = document("profile/world/helper.toml")["town"]["points"]
    assert any(p["zone"] == int(f["FIELD_ZONE"]) and p["nation"] in (0, int(f["NATION"]))
               and p["to_zone"] == int(f["TOWN_ZONE"]) and p["area"] == numbers(f["TOWN_AREA"])
               for p in town_points)
    helper = document("profile/ui/helper.toml")["hlp"]["world_map"]
    assert any(int(f["FIELD_ZONE"]) in r["zones"] and r["page"] == int(f["MAP_PAGE"]) for r in helper["open"])
    assert any(n["kind"] == int(f["NOTE_KIND"]) for n in helper["note_kinds"])


def social():
    f = fixture("T-CSS-20", 11)
    spawn(int(f["ZONE"]),f["CLERK"],f["CLERK_XYZ"])
    assert {"clan_create","clan_symbol"} <= menu(f["CLERK"]).keys()
    live = fixture("m11-exit", 11)
    for field, rehearsal in (("ZONE", "ZONE"), ("ITEM", "ATTACHMENT"), ("NPC", "CLERK"),
                             ("XYZ", "CLERK_XYZ"), ("LEVEL", "LEVEL"), ("NATION", "NATION"),
                             ("POINTS", "B_POINTS"), ("LETTER_MONEY", "MAIL_COINS")):
        assert live[field] == f[rehearsal], field
    menu_id = keyed("npc_combat")[int(live["NPC"])]["menu"]
    assert keyed("npc_menus")[menu_id]["choices"][int(live["NPC_CHOICE"])]["action"] == "clan_create"
    settings = document("profile/social.toml")
    clans = settings["clans"]
    assert clans["create_npc"] and clans["create_level"] == int(f["LEVEL"]) and clans["create_cost"] == int(f["CREATE_FEE"])
    assert (clans["chief_duty"],clans["join_duty"]) == (int(f["CHIEF_DUTY"]),int(f["MEMBER_DUTY"]))
    assert clans["symbol"]["size"] == numbers(f["SYMBOL_SIZE"])
    assert "symbol" in keyed("clan_tiers")[int(f["SYMBOL_TIER"])]["features"]
    assert int(f["A_COINS"]) >= sum(int(f[k]) for k in ("CREATE_FEE","SYMBOL_FEE","POSTAGE","MAIL_COINS"))
    assert not keyed("items")[int(f["ATTACHMENT"])].get("no_trade")
    assert settings["mail"]["postage"]["item"] == int(f["POSTAGE"])
    assert all(keyed("rankings")[r]["every"] == int(f["RANK_INTERVAL_S"]) for r in numbers(f["RANKINGS"]))


def war():
    f = fixture("T-WAR-16", 12)
    defs = document("profile/war.toml")
    wars = {r["id"]:r for r in defs["war"]}
    contest = wars[int(f["WAR"])]
    assert contest["zones"] == [int(f["ZONE"])] and contest["nations"] == numbers(f["NATIONS"])
    assert (contest["min_level"],contest["arrival_protect"],contest["cap"],contest["reward_min_seconds"]) == tuple(int(f[k]) for k in ("ENTRY_LEVEL","PROTECTION_S","CAP_PER_NATION","ELIGIBLE_S"))
    duty = int(f["COMMANDER_DUTY"])
    assert defs["commander_duty"] == duty and contest["commanders"] == 1 and keyed("clan_duties")[duty]["external"]
    assert int(f["CLAN_POINTS"]) >= keyed("rankings")[int(f["CLAN_RANKING"])]["min_score"]
    timer = contest["timer"]
    assert (timer["kind"],timer["slot"]) == (int(f["TIMER_KIND"]), int(f["TIMER_SLOT"]))
    assert keyed("timer_kinds")[timer["kind"]]["format"] == "minutes_seconds"
    assert all(keyed("zones")[z]["home_nation"] == n for z,n in zip(numbers(f["HOME_ZONES"]),numbers(f["NATIONS"]),strict=True))
    objectives = {r["index"]:r for r in rows("war_objectives") if r["war"] == contest["id"] and r["kind"] == "monument"}
    for index, coords in zip(numbers(f["MONUMENT_INDICES"]),f["MONUMENT_XZ"].split(":"),strict=True):
        x,z = numbers(coords); x0,z0,x1,z1 = objectives[index]["area"]
        assert x0 <= x <= x1 and z0 <= z <= z1
    spawn(int(f["ZONE"]), f["BAILIFF"], f["BAILIFF_XYZ"])
    assert "board" in menu(f["BAILIFF"])
    sources = {section["section"]: section["source"] for section in defs["board"]["sections"]}
    heroes, kills = numbers(f["BOARD_SECTIONS"])
    assert sources[heroes] == f"war_heroes:{contest['id']}" and sources[kills] == f"war_kills:{contest['id']}"
    grounds = defs["clan_battle"]
    zone, = grounds["zones"]
    geometry = Path(keyed("zones")[zone]["zone"]).with_suffix(".zone.toml")
    areas = {area["code"]: area["geometry"] for area in document(geometry)["areas"]}
    codes = [*grounds["areas"], grounds["stands"]]
    assert len(set(codes)) == 3
    check_walk(zone, *[",".join(map(str, areas[code]["center"])) for code in codes])
    for zone, npc, position in zip(numbers(f["HOME_ZONES"]), numbers(f["TREASURY_NPCS"]),
                                   f["TREASURY_XYZ"].split(":"), strict=True):
        spawn(zone, npc, position)
        assert "treasury" in menu(npc)
    for nation, zone, npc, shop in zip(numbers(f["NATIONS"]), numbers(f["TAX_ZONES"]),
                                       numbers(f["NATIONAL_VENDOR_NPCS"]), numbers(f["NATIONAL_SHOPS"]), strict=True):
        spawn(zone, npc)
        seller = keyed("npc_combat")[npc]
        assert (seller.get("shop") or menu(npc)["shop"]) == shop
        assert keyed("zones")[zone]["tax_nation"] == nation
    castle, = defs["castle"]
    assert (castle["id"],castle["war"],castle["objective"],castle["fee"]) == tuple(int(f[k]) for k in ("CASTLE","SIEGE","SIEGE_OBJECTIVE","SIEGE_FEE"))
    assert int(f["ZONE"]) in castle["towns"][int(f["CASTLE_TOWN"])]
    wave = wars[int(f["WAVE_WAR"])]
    assert wave["zones"] == [int(f["WAVE_ZONE"])]
    assert [tuple(map(int,r.split(":"))) for r in f["WAVES"].split(",")] == [tuple(r[k] for k in ("at","template","count","x","z")) for r in rows("war_waves") if r["war"] == wave["id"]]


def check_walk(zone, *coordinates):
    recipe_file = Path(document(keyed('zones')[zone]['server'])['walk_grid']).with_suffix('.walk.toml')
    recipe = tomllib.loads((ROOT/'src'/recipe_file).read_text())
    points = [numbers(point) for point in coordinates]
    with Image.open(ROOT/'src'/recipe['image']) as mask:
        for point in points:
            pixel = tuple(math.floor((v-o)/recipe['cell']) for v,o in zip(point,recipe['origin']))
            assert mask.getpixel(pixel)
    return points


def familiars():
    f = fixture("T-FMS-12", 13)
    number = lambda key: int(f[key])
    zone = number('ZONE')
    world = document('profile/world/companions.toml')['familiars']
    shared = document('profile/companions.toml')['familiars']
    assert zone in world['zones']
    spawn(zone, f['KEEPER'], f['KEEPER_XYZ'])
    assert menu(f['KEEPER'])['service'] == number('SERVICE')
    recipe, = (r for r in rows('service_recipes') if (r['service'], r['id']) == (number('SERVICE'), number('RECIPE')))
    assert recipe['match']==[{'role':0, 'condition':f"number = {f['EGG']}"}] and not recipe['materials']
    assert recipe['cost']==number('HATCH_COPPER') and recipe['chance']==1000000 and recipe['success']['familiar']=='hatch'
    items, kinds = keyed('items'), keyed('companion_kinds')
    familiar, guard = (kinds[number(key)] for key in ('FAMILIAR_KIND','GUARD_KIND'))
    assert number('EGG') == min(r['id'] for r in items.values() if r.get('familiar')=='egg' and kinds[r['familiar_kind']].get('item'))
    assert items[number('EGG')]['familiar_kind'] == familiar['id']
    assert familiar['template'] == number('FAMILIAR_TEMPLATE') and familiar['stance'] == f['START_STANCE']
    assert number('HARNESS') == familiar['item'] and items[familiar['item']]['slots'] == [number('WORN_SLOT')] == [shared['slot']]
    assert world['satiety_start'] == number('START_SATIETY') and items[number('FEED')]['familiar_food'] == number('FEED_GAIN')
    assert min(10000, 100*number('SET_SATIETY_PERCENT')+number('FEED_GAIN')) == number('AFTER_FEED')
    assert shared['loot_supply'] == f"number = {f['PANNIER']}" and number('PANNIER') in items
    assert keyed('inventory_areas')[number('COMPANION_AREA')]['kind']=='companion' and f['LOOT_STANCE'] in familiar['stances']
    effects, book = rows('skill_effects'), keyed('skills')
    for key, action in [('SUMMON','summon'),('DISMISS','dismiss')]:
        assert number(key) == min(r['skill'] for r in effects if r['kind']=='familiar' and r['familiar_action']==action)
    assert number('GUARD_SKILL') == min(r['skill'] for r in effects if r['kind']=='summon')
    effect, = (r for r in effects if r['skill']==number('GUARD_SKILL') and r['kind']=='summon')
    assert (effect['companion'],effect['duration'],guard['template']) == (guard['id'], number('GUARD_DURATION_S'), number('GUARD_TEMPLATE'))
    assert guard['stances'] == f['GUARD_STANCES'].split(',') and next(s for s in guard['stances'] if s not in ('hide','rest')) == f['ATTACK_STANCE']
    used = [book[number(key)] for key in ('SUMMON','DISMISS','GUARD_SKILL')]
    assert number('LEVEL') == max(r['required'] for r in used) and all(not r.get('item') for r in used)
    positions = check_walk(zone, f['A_XZ'], f['MONSTER_XZ'])
    assert math.dist(*positions) <= world['loot_range']
    monster = keyed('npc_combat')[number('MONSTER')]
    assert keyed('npc_templates')[number('MONSTER')]['attackable'] and monster['experience'] == number('OWNER_XP')
    assert number('COMPANION_XP') == number('OWNER_XP')*world['experience_percent']//100 > 0
    assert any(r['table']==monster['drop_table'] and r['kind']=='item' and r['value']==number('LOOT_ITEM') and
               r['chance']==number('LOOT_CHANCE')>=500000 for r in rows('drop_entries'))
    assert items[number('LOOT_ITEM')]['stack_max']>1


def stalls():
    f = fixture("T-MCS-09",13)
    number = lambda key: int(f[key])
    zone = number('ZONE')
    settings = document('profile/world/stalls.toml')
    spawn(zone, f['FACTOR'], f['FACTOR_XYZ'])
    assert 'mall' in menu(f['FACTOR']) and zone not in settings['stall']['forbidden_zones']
    assert settings['mall']['deliver'] == f['MALL_DELIVERY'] == 'bag'
    style, = (r for r in settings['stall']['styles'] if r['style']==number('STYLE'))
    assert style['board'] == number('BOARD_PLACES')
    points = check_walk(zone, f['A_XZ'], f['B_XZ'])
    assert math.dist(*points) <= 10
    item = keyed('items')[number('STALL_ITEM')]
    assert not item.get('no_trade') and item['stack_max']>=number('GIVE_COUNT')>=number('LIST_COUNT')>=number('BUY_COUNT')
    assert number('GIVE_COUNT')-number('BUY_COUNT')==number('SELLER_LEFT')
    assert number('UNIT_PRICE')*number('BUY_COUNT')==number('B_COPPER')==200 and number('FEE')==0
    offers = rows('mall_offers')
    offer = min(offers,key=lambda r:r['id'])
    assert (offer['id'],offer['item'],offer['count'],offer['price']) == tuple(number(k) for k in ('OFFER','MALL_ITEM','MALL_COUNT','POINTS'))
    assert offer['limit']-1==number('MALL_LEFT') and any(keyed('items')[r['item']]['stack_max']>1 for r in offers)


def sale_board():
    f = fixture("T-BLS-09", 13)
    zones = [int(f[key]) for key in ("ZONE", "B_ZONE")]
    assert zones[0] != zones[1]
    for zone in zones:
        assert document(keyed("zones")[zone]["server"])
    item = keyed("items")[int(f["ITEM"])]
    assert not ({"no_trade"} & set(item.get("flags", []))) and not item.get("lifetime", 0)
    board = document("profile/boards.toml")["sale_board"]
    assert board["enabled"] and int(f["PRICE"]) > 0
    assert int(f["SELL_FEE"]) == board.get("fees", {}).get("sell", 0) <= int(f["A_COPPER"])
    assert int(f["TRADE_FEE"]) == board.get("trade_fee", 0)
    assert int(f["B_COPPER"]) >= int(f["PRICE"]) + int(f["TRADE_FEE"])


def extras():
    f = fixture("T-IXS-09",13)
    number = lambda key: int(f[key])
    zone=number('ZONE')
    for key in ('PILOT','FACTOR'):
        spawn(zone,f[key],f[key+'_XYZ'])
    assert 'fortune' in menu(f['PILOT']) and 'char_seal' in menu(f['FACTOR'])
    book, effects = keyed('skills'), rows('skill_effects')
    choices = keyed('form_choices')
    eligible = {r['list'] for r in choices.values() if r.get('skill')}
    choice=min((r for r in effects if r['kind']=='choice' and r['choice_list'] in eligible),key=lambda r:r['skill'])
    row=choices[number('CHOICE_ROW')]
    assert (choice['skill'],choice['choice_list'],row['list'],row['skill'])==(number('CHOICE_SKILL'),number('CHOICE_LIST'),number('CHOICE_LIST'),number('FORM_SKILL'))
    assert max(book[choice['skill']]['required'],row['group'])==number('LEVEL')
    assert all(not book[s].get('item') for s in (choice['skill'],row['skill']))
    transformed, = [e for e in effects if e["skill"] == row["skill"] and e["kind"] == "transform"]
    assert transformed["form"] == number("FORM") and transformed["duration"] == number("FORM_S")
    carrier = keyed("statuses")[transformed["status"]]
    assert carrier["visible"] and carrier["repeat"] == "replace" and carrier["max_instances"] == 1
    assert transformed["beneficial"] and transformed["mods"] == [{"value":"defence","add":1,"percent":100}]
    profile=document('profile/item_extras.toml')
    world=document('profile/world/item_extras.toml')
    assert profile['fortune']['enabled'] and 0<=number('PICK')<number('CARDS')==profile['fortune']['cards']
    assert world['fortune']['per_day']==number('PER_DAY')==1
    assert datetime.fromisoformat(f['CLOCK']).date()<datetime.fromisoformat(f['NEXT_DAY']).date()
    assert [(r['fortune'],r['weight'],r['skill']) for r in rows('fortune_weights')]==[tuple(map(int,r.split(':'))) for r in f['FORTUNE_WEIGHTS'].split(',')]
    seal=profile['char_seal']
    assert seal['enabled'] and number('BLANK_SEAL') in seal['seal_items'] and number('BOUND_SEAL') in seal['sealed_items']
    assert number('BOUND_SEAL')==seal['result'] and number('SEAL_COST')==world.get('char_seal',{}).get('cost',0)
    assert number('A2_LEVEL')>=world.get('char_seal',{}).get('min_level',1)
    assert keyed('items')[number('A2_ITEM')]['stack_max']>=number('A2_ITEM_COUNT')
    assert {number('B_FREE_SLOT'),number('A2_SLOT')}=={1}




def war_limits():
    f = fixture("T-WAR-13", 12)
    p = document("profile/war.toml")
    for group, fields in {
        "ruler": {"plan_max":"PLAN_BYTES","intro_max":"INTRO_BYTES","order_max":"ORDER_BYTES",
                  "nominees":"NOMINEES","senators":"SENATORS"},
        "report": {"charge_max":"REPORT_BYTES","repeat_hours":"REPORT_REPEAT_H","consents":"REPORT_CONSENTS",
                   "flag_days":"REPORT_FLAG_D","keep_days":"REPORT_KEEP_D"},
        "arena": {"rooms":"ROOMS","group_size":"GROUP_SIZE","stake_max":"STAKE_MAX","stake_step":"STAKE_STEP"}
    }.items():
        for setting, variable in fields.items():
            assert p[group][setting] == int(f[variable]), (group,setting)
    assert p["ruler"]["item"] == int(f["ITEM"]) in keyed("items")
    assert keyed("rankings")[p["ruler"]["senator_ranking"]]["partition"] == "nation"


def match_places():
    import struct
    f = fixture("T-WAR-16", 12)
    p = document("profile/war.toml")
    duel, arena = p["duel"], p["arena"]
    home = int(f["DUEL_FROM_ZONE"])
    assert home in duel["zones"] and duel["same_zone"] and duel["no_party"]
    check_walk(home, *f["DUEL_FROM_XZ"].split(":"))
    assert duel["answer_time"] == int(f["DUEL_ANSWER_S"]) and duel["max_seconds"] == int(f["DUEL_MAX_S"])
    assert duel["arenas"] == [int(f["DUEL_ZONE"])]
    assert arena["stadium_zones"] == [int(f["ARENA_ZONE"])]
    assert arena["stadiums"] == len(arena["stadium_zones"]) == len(arena["stands"])
    assert arena["rules"] == len(arena["rule_kinds"]) and set(arena["rule_kinds"]) == {"chief","survival"}
    npc = int(f["ARENA_CLERK"])
    spawn(int(f["ARENA_LOBBY_ZONE"]),npc)
    assert "arenas" in menu(npc)
    for id_ in duel["arenas"] + arena["stadium_zones"]:
        zone = keyed("zones")[id_]
        srv = document(zone["server"])
        assert keyed("hostility")[zone["hostility"]]["players"] == "all"
        assert {b["nation"] for b in srv["bind"]} == {1,2} and not srv.get("spawn")
        assert all(keyed("respawn_points")[b["id"]]["zone"] == id_ for b in srv["bind"])
        grid = (PACKAGE / srv["walk_grid"]).read_bytes()
        ox, oz, cell, width, height, _ = struct.unpack_from("<3f3I",grid,40)
        def clear(x,z):
            col, row = math.floor((x-ox)/cell), math.floor((z-oz)/cell)
            return 0 <= col < width and 0 <= row < height and grid[64+row*width+col] != 0
        assert clear(srv["start"]["position"][0],srv["start"]["position"][2])
        assert all(clear(b["position"][0],b["position"][2]) for b in srv["bind"])
        if id_ in duel["arenas"]:
            for x1,z1,x2,z2 in duel["areas"]:
                assert all(clear(x,z) for x in range(int(x1),int(x2)+1) for z in range(int(z1),int(z2)+1))
        else:
            areas = document(zone["zone"].replace(".cszone",".zone.toml"))["areas"]
            places = {a["code"]: a["geometry"]["center"] for a in areas}
            assert all(clear(*places[code]) for code in [0,1,*arena["stands"]])
    event, = [w for w in p["war"] if w["id"] == int(f["WAVE_WAR"])]
    assert [(s["action"],s["at"]) for s in event["steps"]] == [
        ("gather",int(f["GATHER_S"])),("waves",int(f["WAVE_START_S"]))]
    assert "waves_after" not in event
    assert p["ruler"]["vote_min_level"] == int(f["VOTE_LEVEL"])
    assert "election" in menu(int(f["ELECTION_NPC"]))
    wkc = document("profile/wkc.toml")["wkc"]
    registry = document("profile/ui/windows.toml")
    for page in wkc["election"]["pages"]:
        for button in page["buttons"]:
            action = button["action"].split(":",1)
            if action[0] == "window":
                assert (PACKAGE / registry[action[1]]["layout"]).is_file()
            elif action[0] == "choice":
                assert action[1] in wkc["ruler_choice"]
    keys = document("strings/en/weir.toml")
    def check_strings(value):
        if isinstance(value,dict):
            for child in value.values():
                check_strings(child)
        elif isinstance(value,list):
            for child in value:
                check_strings(child)
        elif isinstance(value,str) and value.startswith("weir."):
            assert value in keys, value
    check_strings(wkc)
    check_strings(p)


if __name__ == "__main__":
    for name, check in (("T-SKS-16",skills),("T-NQS-18",quests),("T-CSS-20",social),("T-WAR-16",war),
                        ("T-WAR-13",war_limits),("T-WAR-16 match places",match_places),
                        ("T-FMS-12",familiars),("T-MCS-09",stalls),("T-IXS-09",extras),("T-BLS-09",sale_board)):
        check()
        print(f"{name} scenario references passed")
