"""Twinlight's active profile. The old campaign is retained as a separate build target."""
import json
import tomllib

from world import RESIDENTS, CAMPS


def publish(source, write, props):
    # The catalogue also supplies the archive. Select local story keys only
    # after applying the Vale's replacements to its tables and profile.
    outputs = {}
    compile_vale(source,outputs.__setitem__,props)
    # The raised orbit is the entry view. Keep the usual zoom and pitch ranges.
    outputs['profile/controls/controls.toml'] += (
        '\n\n[camera.orbit]\ndistance_start = 8.5\npitch_start = 0.53')
    # The compact field has direct shortcuts. Retain the travel desk, commands
    # and exit menu on the keyboard when their three labels leave the HUD.
    actions = (('window_open','status'), ('window','inventory'), ('window','skills'),
               ('window','helper'), ('window','world_map'), ('server','board'),
               ('window','settings'))
    buttons = ['[taskbar]\nexp_overlap = 0']
    for i,(action,window) in enumerate(actions):
        buttons.append('[[taskbar.buttons]]\n'+props(dict(control=f'btn_{i:02d}',action=action,arg=window)))
    hud = outputs['profile/hud.toml'].replace('zoom = 2.5','zoom = 4.0\nstart_visible = true')
    start, end = hud.index('[windows.task_bar.ids]'), hud.index('[minimap]')
    outputs['profile/hud.toml'] = hud[:start]+'\n\n'.join(buttons)+'\n\n'+hud[end:]
    for name,key in (('helper','KeyJ'), ('party_board','KeyP'), ('command_list','KeyL'),
                     ('task_bar_sub','KeyV'), ('exit_menu','F10')):
        outputs['profile/controls/bindings.toml'] += (
            '\n\n[[bind]]\n'+props(dict(action='window:'+name, keys=[key])))
    outputs['profile/controls/bindings.toml'] += (
        '\n\n[[bind]]\n'+props(dict(action='hud.minimap',keys=['KeyN'])))
    story = {
        'banks', 'canyon', 'chalk', 'commission', 'copper', 'fen', 'ferry',
        'hushsalt', 'mere', 'npc', 'quay', 'quest', 'terrace', 'travel', 'weir', 'zone',
    }
    # The runtime also requests global UI keys directly. Restrict pruning to
    # known local dialogue, guide text and object names from earlier zones.
    def values(data):
        if isinstance(data,dict):
            for item in data.values():
                yield from values(item)
        elif isinstance(data,list):
            for item in data:
                yield from values(item)
        elif isinstance(data,str):
            yield data

    used = set()
    for path,body in outputs.items():
        if path.startswith(('profile/', 'tables/')) and path.endswith('.toml'):
            used.update(values(tomllib.loads(body)))
    for path,body in outputs.items():
        if path.startswith('strings/en/'):
            group = path.removeprefix('strings/en/').removesuffix('.toml')
            if group in story or group == 'guide':
                lines = []
                for key,value in tomllib.loads(body).items():
                    local = group in story or key.startswith((
                        'guide.charter', 'guide.errand', 'guide.signal.', 'guide.tip.',
                        'guide.dispatch', 'guide.route', 'guide.recruit', 'guide.landing',
                        'guide.otter', 'guide.section', 'guide.page', 'guide.topic', 'guide.band', 'guide.register'))
                    if not local or key in used:
                        lines.append(json.dumps(key)+' = '+json.dumps(value,ensure_ascii=False))
                if not lines:
                    continue
                body = '\n'.join(lines)
        write(path,body)


def compile_vale(source, write, props):
    def read(path):
        return tomllib.loads((source/path).read_text())

    def rows(name):
        return read(f'tables/{name}.toml')['row']

    def table(name,records):
        write(f'tables/{name}.toml','\n\n'.join('[[row]]\n'+props(r) for r in records))

    def edit(path, replacements, *, body=None):
        text = (source/path).read_text() if body is None else body
        for before,after in replacements.items():
            assert before in text, (path,before)
            text = text.replace(before,after)
        write(path,text)

    def lines(path,changes,extra=''):
        body = []
        for line in (source/path).read_text().splitlines():
            key = line.partition(' = ')[0]
            if key in changes:
                if changes[key]:
                    body.append(key+' = '+changes[key])
            else:
                body.append(line)
        write(path,'\n'.join(body)+extra)

    strings = {}
    def text(key,value):
        strings['vale.'+key] = value
        return 'vale.'+key

    omitted = {'quest_scripts','war_objectives','war_waves','story_scenes','schedules'}
    for folder in ('profile','tables','strings'):
        for file in sorted((source/folder).rglob('*')):
            if not file.is_file() or file.stem in omitted or 'front' in file.parts[:-1]:
                continue
            write(file.relative_to(source).as_posix(),file.read_text())
    # Single neutral field. Zone 1 keeps the realm start and map opening rules identical.
    zone = text('name','Twinlight Vale')
    chart = 'ui/twinlight/vale.ktx2'
    table('zones',[dict(id=1,name=zone,label=zone,minimap=chart,zone='zones/twinlight.cszone',
                        environment='environment/twinlight.csenv',server='zones/twinlight.cszsrv',
                        hostility=1,talk_other_nations=True,music_town=5)])
    lines('strings/en/nation.toml',{
        '"nation.n1.history"':'"The lake towns keep the watch for the Lunar Accord. In Bellrest they share the guard with their highland neighbours."',
        '"nation.n2.history"':'"The highland courts ride under the sun disc of the Solar Dominion. In Bellrest their caravans supply both nations."'})
    lines('strings/en/race.toml',{
        '"race.n1.human.help"':'"Accord humans tend the orchards of Bellrest and fish on Glasswater. Choose any of the four classes."',
        '"race.n2.beastfolk.help"':'"Horned beastfolk guide travellers along the sunlit ridges above the Vale. Choose any of the four classes."'})
    table('hostility',[rows('hostility')[0]])
    table('quest_maps',[dict(id=1,image=chart,area=[0,0,512,512],zones=[1])])
    table('world_map_pages',[dict(rows('world_map_pages')[0],title=text('atlas','Vale atlas')),
          dict(rows('world_map_pages')[1],title=zone,zones=[1],npc_marks=True,minimap_zones=[1],world=[0,0,512,512])])
    table('nations',[dict(r,select_scene='profile/front/scenes/twinlight.toml') for r in rows('nations')])
    for name in ('nation_homes','respawn_points'):
        table(name,[dict(id=n,nation=n,zone=1,area=[x-.4,243.6,x+.4,244.4],heading=0.0)
                    for n,x in enumerate((254,258),1)])
    # At one metre per cell, seven eight-cell patches keep the square
    # and the approaches to its gates on the tiled, shaded surface.
    edit('profile/profile.toml', {'profile_api="2.0"':'profile_api="3.0"',
                                  '"strings", "ui"':'"strings", "terrain", "ui"'})
    write('profile/terrain.toml','fixed_detail = 7')
    write('profile/characters.toml','[[start]]\nnation=1\nzone=1\n\n[[start]]\nnation=2\nzone=1')
    # Closing a full-screen map restores these windows unconditionally.
    # The old countdown has no contest in the Vale to give it a value.
    edit('profile/ui.toml', {'    { window = "war_timer" },\n':''})
    write('profile/war.toml','war = []\ncastle = []')
    lines('profile/wkc.toml',{k:None for k in ('objective_sound','objective_flags','war_map','siege',
          'duel','arena','titles','election','ruler','ruler_choice','treasury','introduction','board')})
    write('profile/world/helper.toml','[town]\npoints=[]')
    edit('profile/world/quests_party.toml', {'[quests]':'[quests]\nnpc_list_done = false'})
    edit('profile/world/companions.toml',{'zones = [1, 2, 3, 4]':'zones = [1]'})
    edit('profile/world/stalls.toml',{'forbidden_zones = [3, 4]':'forbidden_zones = []'})
    lines('profile/ui/helper.toml',{'open':('[{zones=[1],areas=[],page=2}]\n'
                                            'npc_mark = { image = "ui/twinlight/resident.ktx2", '
                                            'hover_image = "ui/twinlight/resident-hover.ktx2", size = 7 }'),
                                    'links':'[{area="index/weir",highlight="index/highlight",page=2}]'})
    # All ten contracts open by prerequisite and use level one as their
    # lower bound. Keep the next marker visible through the Vale level cap.
    # One contract at a time can be offered. Use one full summary per page.
    # Keep the board query and the labels in step with the Vale's level cap.
    lines('profile/quests_party.toml',{'level_bands':'[[1, 5], [6, 10]]'})
    lines('profile/ui/quests_party.toml',{'fit':'true',
                                         'level_texts':'["guide.board.all", "guide.band0", "guide.band1"]',
                                         'zones':'[{text="guide.board.all"},{zone=1,text="vale.name"}]',
                                         'zone_names':'[{zone=1,text="vale.name"}]'},
          extra='\n\n[nqp.viewer]\ndialogue_close = true\n\n[nqp.guide]\nper_page = 1\n\n[nqp.markers]\nbelow = 10\n\n[nqp.complete]\n'
                'progress = true\ny = 74\nfade_in = 0.12\nhold = 4.0\nfade_out = 0.55')
    progress = read('strings/en/quests.toml')
    progress.update({
        'quests.progress.title': '{title}',
        'quests.progress.kill': '{name} : {done} / {count}',
        'quests.progress.item': '{name} : {done} / {count}',
        'quests.progress.kills_done': 'Completed · Ready to hand in',
        'quests.progress.items_done': 'Completed · Ready to hand in',
    })
    write('strings/en/quests.toml','\n'.join(json.dumps(k)+' = '+json.dumps(v,ensure_ascii=False)
                                               for k,v in sorted(progress.items())))
    # Nation zero alone is not an alliance. Mark only village residents
    # as neutral for the target, name plate and minimap in the Vale.
    lines('profile/hud.toml',{'y':'176', 'tips':(
        '["vale.tip","vale.travel"]\n\n'
        '[notices.next_contract]\n'
        'show = "chat"\nchannel = "say"\n\n'
        '[vitals]\n'
        'gain_colour = 0xff97dfff\n'
        'loss_colour = 0xffffb5a5\n\n'
        '[relation]\n'
        'neutral_types = [{ zones = [1], nations = [0], uses = ["name","target"], min_type = 200 }]\n\n'
        '[target]\n'
        'marker = "ui/twinlight/focus.glb"\n'
        'ring_part = 0\n'
        'marker_classes = [{ width = 3.1, height = 0.65, lift = 0.06 }]\n'
        'colours = [{ when = "npc_enemy", colour = 0xffffaaa0 }, '
        '{ when = "npc_neutral", colour = 0xff83efb0 }, '
        '{ when = "player_ally", colour = 0xff89dfff }, '
        '{ when = "player_enemy", colour = 0xffffaaa0 }]\n\n'
        '[plate]\n'
        'npc_colours = [{ when = "npc_enemy", colour = 0xffff8080 }, '
        '{ when = "npc_neutral", colour = 0xff83efb0 }]')})
    text('tip','Talk to Lio below the bell tower. The guard captain is by the red pennants.')
    text('travel','Glasswater lies west, the Crown Elm east and Split Crown north.')
    table('helper_messages',[dict(rows('helper_messages')[2],text='vale.tip')])
    # BLC-032 checks XP gains as well as quest changes. Gate each lesson
    # on its own quest update. First steps goes straight to ready.
    # The moth hunt starts active and leads west to Sen on hand-in.
    lines('profile/ui/boards.toml',{},extra='''
[blc.tips]
role = "ui"
effect = "outline"
y = 86
first_gap = 49
line_gap = 32
title_size = 23.0
line_size = 14.0
colour = 0xff70faff
hold = 7.0

[blc.story]
fill = true''')
    table('tips',[dict(id=2,title='vale.q2.title',
                       lines=[text('red_return','Follow red to the tower, then blue west.'),
                              text('moths','Turn right at the last flag. Move close.'),
                              text('select','Press Z. Check for Waxwing moth. Press R.')],
                       levels=[1,10],experience=[0,4294967295],quest=dict(quest=2,status='active')),
                  dict(id=3,title=text('turn','Turn around'),
                       lines=[text('edge','Move the mouse to the left edge.'),
                              text('red_path','Click the road by the red pennants.'),
                              text('captain','Head northeast to Captain Tavi.')],
                       levels=[1,10],experience=[0,4294967295],quest=dict(quest=1,status='ready')),
                  dict(id=4,title='vale.q3.title',
                       lines=[text('pella_west','West to Pella.'),
                              text('go_north','Go north.'),
                              text('find_sen','Find Sen.')],
                       levels=[1,10],experience=[0,4294967295],quest=dict(quest=2,status='done')),
                  dict(id=5,title='vale.q5.title',
                       lines=[text('tower_east','Go east past the tower.'),
                              text('anvil_right','Look right for the anvil.'),
                              text('forge_ask','Speak to Orin at the forge.')],
                       levels=[1,10],experience=[0,4294967295],quest=dict(quest=4,status='done')),
                  dict(id=6,title='vale.q6.title',
                       lines=[text('flag_north','Go north past the flag.'),
                              text('scout_blue','Look for the blue awning.'),
                              text('scout_ask','Nara stands to its left.')],
                       levels=[1,10],experience=[0,4294967295],quest=dict(quest=5,status='done'))])
    # The short guide and its journal tree share six pages. Keep these keys
    # stable for the existing commands and render each window's line breaks.
    guide = {
        '"guide.board.parties"':'"Parties"',
        '"guide.menu.crew"':'"Invite to party"',
        '"guide.cat2"':'"Market"',
        '"guide.cmd.atlas"':'"Open the Vale atlas."',
        '"guide.section1"':'"Field guide"',
    }
    pages = [
        ('First steps','Right-click Lio at the bell tower. Turn around and follow the red pennants northeast to Captain Tavi.'
                       '|Follow red back to the tower, then blue west. Turn right at the last blue pennant. Defeat two moths and return to Tavi.'
                       '|After reporting, go west past the tower. Turn north at Pella’s indigo stall. Ask Sen at the green cottage about Reed silk.'
                       '|Press M and choose Find. Click a name to mark it on the map. Point at a pale dot to see a name.'),
        ('Merchant and inn','Take the west road to Pella’s indigo stall. Right-click Pella and choose Buy or sell. If you see a quest list, choose Other business first.'
                            '|To store spare items, go southeast from the bell tower. Look for the gold key over the inn doors.'
                            '|Right-click Enna and choose Store items.'),
        ('Healer and smith','Go southwest past the well. Look for a roll of linen over the cottage door. Right-click Ves and choose Field dressings.'
                            '|To mend your gear, follow the east road to the anvil on your right. Right-click Orin and choose Repair gear. If you see a quest list, choose Other business first.'
                            '|Press I for inventory. Leave two spaces for Orin’s fitted clothes.'),
        ('Two road loops','Both loops meet the north and south roads. Follow the spokes back to the bell tower.'
                          '|Go east from Nara’s blue awning to the inner loop. For Bellcap crawlers, cross by the gold shell. For the orchard, turn south at the white blossom.'
                          '|Glasswater lies west, the Crown Elm east. Take the north road to the outer loop. Turn west at the horns for rams or go straight to the twin peaks of Split Crown.'),
        ('Out in the fields','Press J. In Contracts, double-click a hunt. Choose Details to find the camp or Location to see where to hand in.'
                             '|Move close. Z targets the nearest enemy. Check its name, then press R to attack.'
                             '|After a fight, right-click the ground bundle and choose Take all. Check your pack with I.'
                             '|Moths and skippers live near town. Crawlers and boars roam farther out. Look for rams and drakes beyond the outer loop.'),
        ('Travelling together','Press P for the Party board. At Nara’s blue awning, choose Other business from the quest list, then Party board.'
                                 '|Each traveller needs a bell pin from the rams. Turn east at the lamp by the canopy flag. Give Nara your pin. Speak to her again and choose First light.'
                                 '|After Hushback, check that each of you has a dawn clapper. Go south past both loops to Lio at the bell tower. You can finish the story alone.'),
    ]
    for i,(title,body) in enumerate(pages,1):
        guide[f'"guide.page{i}.title"'] = json.dumps(title)
        guide[f'"guide.page{i}.body"'] = json.dumps(body,ensure_ascii=False)
        guide[f'"guide.topic{i}.body"'] = json.dumps(body.replace('|','<br>'),ensure_ascii=False)
    lines('strings/en/guide.toml',guide)
    table('help_pages',[r for r in rows('help_pages') if r['id']<=6])
    # The journal has no chapter buttons. Only the first root opens.
    topics = [dict(id=1,kind='menu',title='guide.section1',order=1)]
    topics.extend(dict(r,parent=1) for r in rows('help_topics') if 11<=r['id']<=16)
    table('help_topics',topics)
    scene = read('profile/front/scenes/stillmere.toml')
    marks = scene.pop('slots')
    moves = scene.pop('moves')
    tracks = [f'profile/front/camera/twinlight-{i}.toml' for i in range(3)]
    scene.update(zone='zones/twinlight.cszone',opening=tracks[0])
    body = [props(scene)]
    for i,slot in enumerate(marks):
        x,z = 251+i*5,272
        body.append('[[slots]]\n'+props(dict(slot,position=[x,12,z])))
        write(tracks[i],props(dict(format=1,keys_per_second=30,eye=[[x,13.3,z+3.55]],look_at=[[x,12.91,z]])))
    for move in moves:
        body.append('[[moves]]\n'+props(dict(move,path=tracks[move['to']])))
    write('profile/front/scenes/twinlight.toml','\n\n'.join(body))

    labels = {i:f"[{job.title()}] {name}" for i,(name,job,_,_) in RESIDENTS.items()}
    labels.update({302:'Waxwing moth',301:'Reed skipper',305:'Bellcap crawler',304:'Reedbank boar',
                   306:'Scree ram',307:'Hushback',308:'Pool drake'})
    # NQS-005 lists relevant contracts first. A permanent quest button
    # in the service window would also show up when that list is empty.
    services = {201:('Buy or sell','shop',1), 203:('Repair gear','repair',0),
                204:('Field dressings','shop',2), 206:('Store items','storage',0),
                217:('Party board','party_board',0)}
    # Only these three residents offer both a contract and a service.
    # The contract list hides the service behind Other business.
    greetings = {
        201: 'Selling spare silk? Choose Other business, then Buy or sell.',
        203: 'Need repairs? Choose Other business, then Repair gear.',
        217: 'Looking for company? Choose Other business, then Party board.',
    }
    menus = []
    for tid,(caption,action,arg) in services.items():
        choice = dict(control='choice_1',label_control='choice_1_label',
                      label=text(f'choice{tid}_1',caption),action=action,arg=arg)
        menus.append(dict(id=tid,window='npc_menu',title=f'vale.actor{tid}',choices=[choice]))
    table('npc_menus',menus)
    table('shops',rows('shops')[:2])
    table('shop_items',[r for r in rows('shop_items') if r['shop'] in (1,2) and r['item']==400])
    levels = {302:1,301:2,305:5,304:6,306:8,307:10,308:9}
    for i,level in levels.items():
        labels[i] += f" ({level})"
    companions = {r['template'] for r in rows('companion_kinds')}
    templates = [r for r in rows('npc_templates') if r['id'] in companions]
    templates.extend(dict(r,name=text(f'actor{i}',labels[i]),level=levels.get(i,1))
                     for r in rows('npc_templates') if (i:=r['id']) in labels)
    for row in templates:
        if row['id'] in RESIDENTS:
            row.update(type=200,nation=0)
        if row['id'] == 217:
            row['look'] = 217
    table('npc_templates',templates)
    races = rows('races')
    table('races',[dict(r,face_count=3,hair_count=3) for r in races])
    players = {r['looks'] for r in races}
    active = players | {r['look'] for r in templates+rows('forms')}
    looks = []
    for row in rows('looks'):
        if row['id'] not in active:
            continue
        if row['id'] in players:
            folder = row['character'].rsplit('/',1)[0] + '/choices/'
            row.update(face_pattern=folder+'head{nn}.part.glb',
                       hair_pattern=folder+'hair{nn}.part.glb')
        elif row['id'] == 205:
            # Nara retains the scout's chart and coat. Lio keeps the tower's ID.
            looks.append(dict(row, id=217, label='scout'))
            row.update(label='bell-keeper', character='npc/bell-keeper/resident.cschr')
        elif row['id'] == 307:
            row.update(label='hushback',character='npc/hushback/creature.cschr')
        looks.append(row)
    table('looks',looks)
    # Project nearly straight down. An odd mask puts a filtered sample
    # under the actor's centre even when only a few texels cover the feet.
    path = 'profile/entities/entities.toml'
    contact = dict(texture_size=19, quad_size=4.6, alpha=0.60, scale=0.48,
                   elevation=[1.55,1.59], lift=0.025, lod_offset=1, lod_max=3)
    write(path,(source/path).read_text().rstrip()+'\n\n[shadow]\n'+props(contact))
    controls = 'profile/controls/controls.toml'
    no_collision = read(controls)['move']['npc_never_collide']
    lines(controls,{'npc_never_collide':json.dumps([i for i in no_collision if i in active])})
    # An empty filter would bind a retired action to every actor of that kind.
    bindings = []
    for binding in read('profile/entities/bindings.toml')['binding']:
        if 'looks' in binding:
            binding['looks'] = [i for i in binding['looks'] if i in active]
            if 205 in binding['looks']:
                binding['looks'].append(217)
            if not binding['looks']:
                continue
        bindings.append('[[binding]]\n'+props(binding))
    write('profile/entities/bindings.toml','\n\n'.join(bindings))
    combat = [r for r in rows('npc_combat') if r['id'] in companions]
    for row in rows('npc_combat'):
        tid = row['id']
        if tid not in labels:
            continue
        if tid in RESIDENTS:
            row = dict(id=tid,hp_max=50,attack=0,defence=2,experience=0,aggression='peaceful',
                       flags=['invulnerable'],talk='quests')
            if tid in services:
                row.update(talk='auto',menu=tid)
                if tid in greetings:
                    row['quest_portrait'] = tid
                    row['quest_text'] = text(f'greeting{tid}',greetings[tid])
        else:
            level = levels[tid]
            if tid == 302:
                for key in ("cast_skill","attack_style","attack_range"):
                    row.pop(key,None)
            row.update(hp_max=12+5*level,attack=2+level,defence=min(level,5),experience=level+2,
                       aggression='passive',search_range=0,chase_range=10)
            if tid==307:
                row.update(hp_max=165,attack=14,experience=20,money_min=5,money_max=9)
        combat.append(row)
    table('npc_combat',combat)
    table('drop_tables',[r for r in rows('drop_tables') if r['id'] in CAMPS])
    table('drop_entries',[dict(r,chance=1000000) for r in rows('drop_entries')
                          if r['table'] in CAMPS and r['index']==0])
    goods = rows('items')
    for item in goods:
        i = item['id']
        if i == 400:
            item['description'] = text('dressing_help',
                                       'Restores 9 HP. Wait 6 seconds between uses.'
                                       '|Right-click in your pack to use.|Drag to a numbered slot for quick use.')
        if i in (410,415,416):
            name,icon,task,where = {
                410: ('Reed silk tuft','silk','Reed silk','Sen at the green cottage'),
                415: ('Bell pin','pin','The broken ring','Nara at the northeast awning'),
                416: ('Dawn clapper','clapper','First light','Lio at the bell tower'),
            }[i]
            # Keep the return route with the item while it is in the pack.
            route = {
                410: 'Go north to the west road.|Turn east to Pella, then north to Sen.',
                415: 'From the fork, go east to the north road.|Go south to the lamp, then east to Nara.',
                416: 'Follow the road south past both loops.|Look for the tower in Bellrest square.',
            }[i]
            item.update(name=text(icon,name),icon=f'ui/twinlight/{icon}.ktx2',
                        description=text(icon+'_help',f'{task}|Give one to {where}.|{route}'))
        if 1316<=i<1332:
            # Two national cuts of each class fit. Both have the same stats.
            job,part = divmod(i-1316,4)
            name = ('Bell guard','Pathfinder','Star reader','Lamp keeper')[job]
            piece = ('coat','leggings')[part%2]
            item.update(name=text(f'kit{i}',f'{name} {piece}'),level_min=5,grade=1,
                        defence=9-(job!=0)-part%2,price=17-part%2,durability_max=60)
    # Apply Orin's level-five conversion before selecting the Vale stock.
    # The retired services upgrade equipment from the later campaigns.
    stock = [r for r in goods if r.get('level_min',0)<=10]
    models = {r['model'] for r in stock if r.get('model')}
    models.update(r['plug_model'] for r in rows('clan_cloaks') if r.get('plug_model'))
    # The kill and the dropped item are separate requirements. Give
    # each unillustrated kill its own display row, out of the loot pools.
    targets = {301: 'skippers', 302: 'moths', 304: 'boars', 305: 'crawlers', 306: 'a ram', 307: 'Hushback'}
    for tid, name in targets.items():
        stock.append(dict(id=4000+tid, name=text(f'target{tid}',f'Defeat {name}'),
                          icon=f'ui/twinlight/targets/{tid}.ktx2', category='other'))
    table('items',stock)
    table('item_looks',[r for r in rows('item_looks') if r['model'] in models])
    services = [r for r in rows('item_services') if r['key'] in ('temper','hatch')]
    keep = {r['id'] for r in services}
    table('item_services',services)
    table('service_recipes',[r for r in rows('service_recipes') if r['service'] in keep])
    # Vale uses direct item numbers, so its seven finds have explicit rarity
    # bands. A crafted outfit carries its grade. The same title is used in
    # the bag, bundle, merchant and equipment views.
    colours = (
        ('number = 416',0xffffce68),                 # the final encounter
        ('number in [415,417] | grade >= 3',0xff81caff),
        ('number in [410,413,414] | grade >= 1',0xff86edb0),
        ('default',0xfffffbee),
    )
    palette = ', '.join('{ when = "' + key + '", colour = ' + hex(rgb) + ' }' for key,rgb in colours)
    title = '{ text = "{name}", style = "title" }'
    # Filter the matching window sections along with the service rows.
    keep_sections = {f"[iwn.services.{r['key']}]" for r in services}
    path = 'profile/ui/items.toml'
    sections = (source/path).read_text().strip().split('\n\n')
    sections = [part for part in sections if not part.startswith('[iwn.services.')
                or part.splitlines()[0] in keep_sections]
    edit(path,{
        '[iwn]':'[iwn]\nfail_colour = 0xffffb5a5',
        title:title[:-2]+', colours = ['+palette+'] }',
        '[iwn.shop]':'[iwn.loot]\nnotice_item_colour = true\n\n[iwn.shop]',
    }, body='\n\n'.join(sections))
    # Server pickup events use fixed string IDs, including the solo receiver.
    messages = read('strings/en/items.toml')
    messages.update({
        'items.loot.self':'Picked up {item} × {count}.',
        # IWN-014. A shop that does not buy returns wrong_state. The
        # same code can mean a stale session, so name only the buyer.
        'items.code.shop_sell.wrong_state':'Sale failed. Visit Pella at the west market.',
        # IWN-011 checks the purse locally before sending a purchase.
        'items.code.not_enough_money':'Not enough copper.',
        'items.shop.bought':'Bought {count} × {item} for {price} copper.',
        'items.shop.sold':'Sold {count} × {item} for {price} copper.',
        'items.loot.notice':'{taker} collected {item} × {count} for {receiver}.',
        'items.loot.notice_money':'{receiver} gained {count:int:grouped} copper.',
    })
    write('strings/en/items.toml','\n'.join(
        json.dumps(k)+' = '+json.dumps(v,ensure_ascii=False) for k,v in sorted(messages.items())))
    effects = rows('effects')
    for effect in effects:
        if effect['id'] in (1301,1302,1303):
            effect['effect'] = effect['effect'].replace('/sedge/','/twinlight/')
    effects.append(dict(id=1304,label='vale-level',effect='fx/twinlight/level.cseffect',sound=2421))
    table('effects',effects)
    write('profile/effects.toml',(source/'profile/effects.toml').read_text().rstrip()
          +'\n\n[events.level_up]\nids = [1304]\nchoice = "first"')
    sites = {i:(x,z) for i,(_,_,x,z) in RESIDENTS.items()}
    sites.update({i:v[0] for i,v in CAMPS.items()})
    sites[305],sites[306] = CAMPS[305][2],CAMPS[306][1]
    # Each caption describes the marked site, even for a creature with
    # several camps. Give directions from a landmark visible on the map.
    directions = {
        201: 'From Sen’s green cottage, walk south to Pella’s indigo stall. From the well, take the west road to the market.',
        202: 'At the tower click the road by the red pennants northeast to Tavi. From the moth pin follow blue pennants east to the tower.',
        203: 'Take the east road out of the square. Look for the forge on your right.',
        204: 'Go southwest from the well to the cottage on the edge of the square.',
        205: 'Lio stands north of the bell tower. From Split Crown go south past both loops to Bellrest. Right-click Lio to talk.',
        206: 'Head southeast from the bell tower to the inn. Enna can store your spare items.',
        207: 'From Tavi go west past the tower. At the skipper pin go north to the lantern, east to Pella. Reed stones lead north to Sen’s green cottage.',
        217: 'Nara is north of the forge, southwest of the blue awning. Follow red pennants past Tavi or go east at the lamp on the north road.',
        301: 'Walk south from Sen to Pella. Go west to the tall lantern with a gold star on blue. Turn south to the skippers.',
        302: 'Follow blue pennants west past Pella. At the last flag take the blue moth stones north to the meadow.',
        304: 'Go east from Nara. Turn south at the inner loop by the white blossom sign. Cross the east road to the pear orchard.',
        305: 'Go east from Nara’s blue awning. Cross the inner loop by the gold shell. Look for Bellcaps north of the east road.',
        306: 'Go west from Nara to the lamp. Take the north road. Turn west at the outer loop. At the fork, follow the horns uphill.',
        307: 'Go west from Nara to the lamp. Follow the north road past both loops. Look for the twin peaks at Split Crown.',
        308: 'Take the outer loop northeast and look for the clearing beyond the bend.',
    }
    assert directions.keys() == sites.keys()
    finds,locations = [],[]
    for tid,(x,z) in sites.items():
        kind = 'npc' if tid in RESIDENTS else 'monster'
        title = f'vale.actor{tid}'
        finds.append(dict(id=tid,page=2,kind=kind,name=title,x=x,z=z))
        locations.append(dict(id=tid,template=tid,kind=kind,name=title,description=title,
                              caption=text(f'directions{tid}',directions[tid]),
                              portrait=tid,zone=1,map_mark=kind=='npc',points=[dict(nation=0,x=x,z=z)],show_point=True))
    table('world_map_finds',finds)
    table('quest_locations',locations)
    table('portraits',[dict(id=tid,first=f'ui/twinlight/portraits/{tid}.ktx2')
                       for tid in sorted(sites)])
    table('quest_headings',[dict(id=1,title=text('heading','The silent bell'),order=1)])
    quests,steps = [],[]
    # The ready text is visible before the player presses Hand in. Done
    # records leave the tracker, and the reward window only lists rewards.
    # Name the next giver here as well as in the closing conversation.
    to_sen = ('Reed silk · West past the tower to Pella’s indigo stall.<br>'
              'Follow reed stones north to Sen’s green cottage.')
    handoffs = [
        'Turn northeast. Follow red pennants to Tavi.<br>Then ask Tavi about Wings in the grass.',
        'Tavi is by the red pennants.<br>' + to_sen,
        'Give Sen one tuft at the green cottage north of the market. Speak to Sen again about Market day.',
        'Walk south to Pella’s indigo stall.<br>Walk east past the tower to Orin’s anvil.<br>Ask at the forge about A good fit.',
        'Hand in to Orin. Press I. Right-click each new piece.<br>Go north between the cottage and the flag.<br>Ask Nara about Shell lesson.',
        'Go west across the loop to Nara’s blue awning.<br>Speak to Nara again and choose Orchard patrol.',
        'Go north past the east road, then west to Nara.<br>Ask Nara about Two by two. You can continue alone.',
        'Hand in to Nara alone or with friends.<br>Ask Nara about The broken ring.<br>Each traveller needs a bell pin on that hunt.',
        'Take the bell pin to Nara at the northeast awning. Speak to Nara again and choose First light.',
        'Bring the clapper back to Lio at the bell tower in Bellrest. Hand in to hear the dawn bell and finish the Vale story.',
    ]
    def lesson(title,giver,npc,offer,task,done,xp,*,kills=None,needs=None,journal=None):
        q = len(quests)+1
        def string(k,s):
            return text(f'q{q}.{k}',s)
        # A journal line break can separate two legs of a route. The
        # strip wraps the same words within its own narrower column.
        summary = task.replace('<br>', ' ')
        row = dict(id=q,notice=True,title=string('title',title),summary=string('summary',summary),
                   description=string('description',journal or offer),heading=1,giver=[dict(template=giver)],
                   location=giver,level_min=1,repeat='once')
        if q>1:
            row['requires'] = [q-1]
        quests.append(row)
        # The viewer’s Location button points to the hand-in, which may
        # differ from the speaker offering the task.
        step = dict(quest=q,step=1,variant=0,npc=npc,location=npc,portrait=npc,
                    text_offer=string('offer',offer),
                    text_active=string('active',task),text_ready=string('ready',handoffs[q-1]),
                    text_done=string('done',done),
                    rewards=[dict(kind='experience',count=xp,pick=0),dict(kind='money',count=q+6,pick=0)])
        if kills:
            tid,count = kills
            assert tid in targets
            step['kills'] = [dict(templates=[tid],count=count,label=tid,item=4000+tid)]
        if needs:
            step['needs'] = needs
        steps.append(step)

    to_tavi = ('Turn the view by moving the mouse to the left edge. '
               'Follow red pennants northeast to Tavi.')
    lesson('First steps',205,202,
           to_tavi + ' Someone cut the rope at dawn and stole the clapper.',
           to_tavi,
           'A torn wing caught in the rope. Speak to me again about Wings in the grass.',36,
           journal='The tower’s bell clapper was stolen at dawn.')
    lesson('Wings in the grass',202,202,
           'Follow the red pennants back to the tower. Take the blue pennants west. Turn right at the last one, defeat two waxwing moths and return to me.',
           'Red to the tower, blue pennants west.<br>Two waxwing moths north of the last flag. Z targets. R attacks. Return to Tavi.',
           to_sen.replace('<br>', ' '),45,
           journal='Details · moths north of the last flag. Location · Tavi.',kills=(302,2))
    lesson('Reed silk',207,207,
           'Go south to Pella, west to the lantern with a gold star on blue. Turn south. Kill two reed skippers. Right-click a ground bundle. Choose Take all for one tuft.',
           'South to Pella, west to the gold star. Turn south.<br>Kill two reed skippers. Right-click the bundle. Take all. 1 tuft for Sen.',
           'I can splice the rope with one tuft. Talk to me again about Market day before you head to Pella.',36,
           # The journal puts both live counts below the description.
           # Leave room for them above the fold at the small window size.
           journal='Sen needs one tuft at the green cottage.',
           kills=(301,2),needs=[dict(kind='item',item=410,count=1,consume=True,source=301)])
    lesson('Market day',207,201,
           'Walk south to Pella’s indigo stall. If you have spare silk, choose Other business, then Buy or sell.',
           'Walk south from Sen to Pella’s indigo stall. Selling spare silk is optional.',
           'Go east past the tower. Look for the anvil on your right. Ask Orin about A good fit.',55,
           journal='Selling spare silk is optional.')
    lesson('A good fit',203,203,
           'Two brass buckles and a stitch of reed silk. Leave two spaces in your pack and try this suit on.',
           'Speak to Orin at the east forge to collect your fitted clothes.',
           'Press I to open your pack. Right-click each new piece. Head north between the cottage and the flag. Ask Nara about Shell lesson.',84,
           journal='Leave two pack slots free at the east forge.')
    base = steps.pop()
    for job in range(4):
        for side in range(2):
            variant = 2*job+side
            upper = 1316+2*variant
            parts = [dict(kind='item',item=i,count=1,pick=0) for i in (upper,upper+1)]
            steps.append(dict(base,variant=variant,classes=[job+1],nations=[side+1],
                              rewards=base['rewards']+parts))
    lesson('Shell lesson',217,217,
           'Go east from my awning across the inner loop by the gold shell. Bellcaps are north of the east road. Press K. Drag a bright skill to a numbered slot. Tap its number.',
           'Go east. Cross the inner loop by the gold shell.<br>Defeat three bellcap crawlers. Go west to Nara’s blue awning.',
           'There are hoofprints across those shell chips. Speak to me again about Orchard patrol.',62,
           journal='Press K. Drag a bright skill to a numbered slot.',kills=(305,3))
    lesson('Orchard patrol',217,217,
           'Three boars broke into our orchard. Go east. Turn south at the inner loop by the white blossom sign. Cross the east road. Look for white pear blossoms.',
           'Go east. Turn south at the inner loop by the blossom.<br>Cross the east road. Kill three reedbank boars. Return to Nara.',
           'Bronze scraps in the mud! Hushback came through with the clapper. Ask me about Two by two.',150,
           journal='White pear blossoms mark the orchard.',kills=(304,3))
    lesson('Two by two',217,217,
           'Press P for the Party board. Invite a friend and agree who takes the drops, or go solo. Talk to me again either way.',
           'Press P for the Party board, or go solo. Speak to Nara and choose Two by two.',
           'Each traveller needs a bell pin. Ask me about The broken ring before you set out.',180,
           journal='Press P for the Party board or go solo.')
    lesson('The broken ring',217,217,
           'A ram snagged the ring. West to the lamp. North road, west at the outer loop. Follow the horns uphill at the fork. Right-click the bundle. Choose Take all.',
           'West to the lamp. North road, west at the outer loop. Follow the horns uphill at the fork. Loot a ram’s bell pin for Nara.',
           'The pin fits! Ask me about First light. Hushback guards the road between the two spires at Split Crown.',257,
           journal='Take the pin to Nara at the northeast awning.',
           kills=(306,1),needs=[dict(kind='item',item=415,count=1,consume=True,source=306)])
    lesson('First light',217,205,
           'West to the lamp. North road past both loops to Split Crown’s twin peaks. Right-click Hushback’s bundle. Choose Take all. Ves sells dressings past the well.',
           'West to the lamp. North road past both loops to Split Crown. Defeat Hushback. Loot the dawn clapper for Lio.',
           'One pull for the lake towns. One for the highlands. Listen to them answer each other across the Vale!',100,
           journal='Give Lio the clapper at the bell tower.',
           kills=(307,1),needs=[dict(kind='item',item=416,count=1,consume=True,source=307)])
    # Keep the next destination in local chat after the reward panel
    # replaces the hand-in. Only the traveller gets the reminder.
    directions = {
        203:'East past the bell to {name}’s forge',
        207:'West to Pella, north to {name}',
        217:'North past the flag to {name}',
    }
    recipients = {step['quest']:step['npc'] for step in steps}
    events = ['format = 1']
    scripts = []
    def completion(quest, event, action):
        scripts.append(dict(quest=quest,complete_event=event))
        events.append(f'[[event]]\nid = {event}\nwhen = []\ndo = [{{ {action} }}]')
    for previous,following in enumerate(quests[1:],1):
        title = strings[following['title']]
        giver, = following['giver']
        actor = giver['template']
        name = RESIDENTS[actor][0]
        if recipients[previous] == actor:
            hint = f'Speak to {name} again'
        else:
            hint = directions[actor].format(name=name)
        line = text(f'q{previous}.next',f'Next · {title} · {hint}')
        completion(previous,2110+previous,
                   f'op = "notice", kind = "next_contract", text = "{line}", to = "self"')
    completion(10,2104,'op = "story_scene", scene = 21, to = "self"')
    write('events/dawn.csevt','\n\n'.join(events))
    table('quest_scripts',scripts)
    sounds = []
    for sound in rows('sound'):
        if sound['kind']=='music' and sound['id']!=5:
            continue
        path = sound['asset']
        if path.startswith('sound/ambience/') and not path.startswith((
                'sound/ambience/reach/', 'sound/ambience/weather/')):
            continue
        sounds.append(sound)
    sounds.append(dict(id=2420,asset='music/twinlight/two-pulls.opus',kind='music',max_instances=0))
    sounds.append(dict(id=2421,asset='sound/twinlight/level.opus',kind='positional',max_instances=3))
    table('sound',sounds)
    first = text('lake','The first note drifts over Glasswater.')
    second = text('ridge','The second comes back from Split Crown. Bellrest wakes.')
    table('story_scenes',[dict(id=21,music=2420,music_volume=.72,music_fade=1.6,
          captions=[dict(text=first,start=.8,end=4.3),dict(text=second,start=4.8,end=11.2)],
          top_visible=12,close_after=2.5)])
    table('quests',quests)
    table('quest_steps',steps)
    write('strings/en/vale.toml','\n'.join(json.dumps(k)+' = '+json.dumps(v,ensure_ascii=False) for k,v in sorted(strings.items())))
