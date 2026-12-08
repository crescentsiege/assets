"""Check the page gates, effects, status payloads and sound joins of the toll-yard skills."""
import tomllib


def check_toll(root, tables):
    from PIL import Image

    def need(condition, detail):
        if not condition:
            raise ValueError(f'Toll yard: {detail}')

    package=root/'package'
    strings={}
    for milestone in ('m9','a5'):
        for p in (root/f'src/profile/{milestone}/strings/en').glob('*.toml'):
            strings.update(tomllib.loads(p.read_text()))
    pages=tables['skill_pages']
    for page_id,page in pages.items():
        trees=[t for t in tables['skill_trees'].values() if t.get('page')==page_id]
        need(len(trees)==1 and trees[0]['classes']==page['classes'] and trees[0]['label'] in strings,page['key'])
        choices=sorted((s for s in tables['skills'].values() if s.get('page')==page_id),key=lambda s:s['order'])
        thresholds = [1,2,3,5,7] if page['max']==7 else [1,2]
        need([s['required'] for s in choices]==thresholds and page['max']==thresholds[-1],page['key'])
        need([s['order'] for s in choices]==list(range(len(thresholds))),page['key'])
        need(all(s['classes']==page['classes'] and s['tree']==trees[0]['id'] for s in choices),page['key'])
    special=tables['npc_combat'][308].get('special_skill')
    elective=[s for s in tables['skills'].values() if s.get('page') or s['id']==special]
    for s in elective:
        name=s['name']
        need(name in strings and s['description'] in strings,name)
        with Image.open((package/s['icon']).with_suffix('.png')) as image:
            need(image.size==(32,32),name)
        sequence=[e for (n,_),e in sorted(tables['skill_effects'].items()) if n==s['id']]
        need(sequence and [e['order'] for e in sequence]==list(range(len(sequence))),name)
        for e in sequence:
            if e['kind'] in ('status','over_time'):
                need(e['status'] in tables['statuses'] and e['duration']>0,name)
                status=tables['statuses'][e['status']]
                if 'effect' in status:
                    binding=tables['effects'][status['effect']]
                    aura=tomllib.loads((package/binding['effect']).with_suffix('.effect.toml').read_text())
                    need(e['beneficial'] and status['effect_joint']==-1 and 'sound' not in binding,name)
                    need(aura['life']==e['duration'] and any(p['life']==aura['life'] for p in aura['part']),name)
        voiced=0
        for stage in ('cast','release','projectile','target'):
            eid=s.get(stage+'_effect')
            if eid is None:continue
            fx=tables['effects'][eid]
            p=(package/fx['effect']).with_suffix('.effect.toml')
            bundle=tomllib.loads(p.read_text())
            need(0<bundle['life'] and 1<=len(bundle['part'])<=4,p)
            caps=sum(part.get('particle',{}).get('max_particles',0) for part in bundle['part'])
            need(20<=caps<=40,p)
            if 'sound' in fx:
                need(fx['sound'] in tables['sound'],name)
                voiced+=1
            if stage=='projectile':
                need(bundle['speed']==s['flight_speed']==s['projectile_speed']
                     and bundle['life']*bundle['speed']>=s['range'],name)
        need(voiced==1,name)
    if special:
        s=tables['skills'][special]
        need(s.get('tree') is None and 'hidden' in s['flags'] and s['required']>max(tables['levels'])
             and tables['npc_combat'][308]['special_chance']>0,'pool drake special')
    print(f'Toll yard: {len(pages)} elective pages, {len(elective)} skill-to-stage chains checked.')
