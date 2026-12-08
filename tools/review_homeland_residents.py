"""Capture the fitted residents and their public counters using the stock viewer."""
import math
from pathlib import Path
import sys
import tomllib
import numpy as np
from PIL import Image
import review_a1 as viewer
from review_homelands import SHOTS, terrain_sampler
from review_chalkbank import render_scene
from check_homelands import accessible, resident_triangles
from review_a3_ui import render

ROOT=viewer.ROOT
DEST=Path('/tmp/cs-review/a6-residents')
WORK=ROOT/'out/a6-residents/cameras'


def approach(town,spawn):
    x,y,z=spawn['position']
    walk=np.asarray(Image.open(ROOT/f'src/zones/{town}-walk.png'))>0
    ground=terrain_sampler(town)
    for radius in (3.5,3.1,2.8,2.5):
        for offset in (12,-12,26,-26,48,-48,70,-70,90,-90):
            heading=spawn['heading']+math.radians(offset)
            cx,cz=x+radius*math.sin(heading),z+radius*math.cos(heading)
            line=[(x+(cx-x)*t,z+(cz-z)*t) for t in np.linspace(0,1,22)]
            if all(walk[int(b),int(a)] and abs(ground(a,b)-y)<.62 for a,b in line):
                return cx,cz
    raise ValueError(f"No public approach for {spawn['template']}")


def capture(town):
    dest=DEST/town
    dest.mkdir(parents=True,exist_ok=True)
    work=WORK/town
    work.mkdir(parents=True,exist_ok=True)
    read=lambda p:tomllib.loads((ROOT/p).read_text())
    people=[r for r in read('src/homelands/people.toml')['resident'] if r['zone']==town]
    spawns={r['template']:r for r in read(f'src/zones/{town}.cszsrv')['spawn']}
    def street(label,eye,focus,over=False):
        return render_scene(label,eye,focus,over,True,zone=town,row=9 if town=='stillmere' else 10,
                            work=work,dest=dest,height=terrain_sampler(town),hour=49700)
    street('overhead',(96,96,231),(96,96,0),True)
    street_views=[(label,street(f'road-{i}',(*eye,1.65),focus)) for i,(label,eye,focus) in enumerate(SHOTS[town],1)]
    if town=='embercut':
        for name,label,eye,focus in [('middle-wash','Middle terrace wash',(104,79),(111,80,.62)),
                                     ('floor-wash','Dry channel on the canyon floor',(66,41),(57,42,.68))]:
            accessible(town,[(41,52),eye])
            street_views.append((label,street(name,(*eye,1.65),focus)))
    viewer.sheet(dest/'eye-level.png',town.title()+' · occupied streets',street_views,2,(520,301))
    notes=["# "+town.title()+" service courts", "",
           "The stock viewer places each resident using the staged server position, heading and look.",
           "services.png shows the three public approaches at 1.65 m. residents.png shows the front, three-quarter and back.",
           "overhead.png and eye-level.png show the town. The Embercut street sheet also covers the floor and middle wash.",
           "", "| Resident | LOD0 | LOD1 | LOD2 | LOD3 | Diffuse |", "|---|---:|---:|---:|---:|---|"]
    services=[]
    turns=[]
    for row in people:
        character=read("package/npc/"+row["slug"]+"/resident.cschr")
        counts=resident_triangles(character)
        notes.append("| "+row["name"]+" | "+" | ".join(map(str,counts))+" | 512² |")
        spawn=spawns[row['id']]
        cx,cz=approach(town,spawn)
        x,_,z=spawn['position']
        accessible(town,[(x,z),(cx,cz)])
        services.append((row['name'],street(row['slug'],(cx,cz,1.65),(x,z,1.08))))
        for angle,label in ((0,'Front'),(42,'Three-quarter'),(173,'Back')):
            name=row['slug']+'-'+label.lower()
            job=(name,work,f'npc/{row["slug"]}/resident.cschr','idle',4,angle,(0,1.0,0),5.1,3,(340,400))
            if viewer.capture(job):raise ValueError(f'{name} outside frame')
            turns.append((row['name'].split(',')[0]+' · '+label,work/(name+'.png')))
    viewer.sheet(dest/'services.png',town.title()+' · at the counter',services,3,(418,265))
    viewer.sheet(dest/'residents.png',town.title()+' · national livery',turns,3,(242,325))
    (dest/"REVIEW.md").write_text("\n".join(notes)+"\n")


def service_windows():
    package=ROOT/'package'
    for name,nation in [('vote_board',1),('castle_guard',2),('confirm_box',2),('siege_applicants',2),('storage',1),('repair_tip',2)]:
        root=tomllib.loads((package/f'ui/layouts/{name}.cslayout').read_text())['root']
        backdrop='stillmere/moon-herald' if nation==1 else 'embercut/sun-herald'
        with Image.open(DEST/(backdrop+'.png')) as scene:
            samples={'@world':scene.convert("RGBA")}
        for child in root['children']:
            if child['id']==f'nation_image_{nation}':
                child['hidden']=False
            sample={'candidates':('','Packet Hands','165 points'),'rulers':('Irell Vey','',''),
                    'current':('Harl Tern','Packet Hands','72 points'),'monthly':('Sela Oren','','36 points')}
            if child['id'] in sample:
                name_value,clan,points=sample[child['id']]
                for field in child['children']:
                    values={'id_0':name_value,'clan_0':clan,'work_0':points}
                    if field['id'] in values:field['text']={'literal':values[field['id']]}
        if name in ('siege_applicants','confirm_box'):
            war=tomllib.loads((ROOT/'src/profile/m12/war.toml').read_text())
            castle=next(c for c in war['castle'] if c['id']==1)
            strings=tomllib.loads((ROOT/'src/profile/m12/strings/en/weir.toml').read_text())
            siege=tomllib.loads((ROOT/'src/profile/m12/wkc.toml').read_text())['wkc']['siege']
            samples['text_msg']=strings[siege['cancel_confirm']].format(fee=castle['fee'])
            schedule=tomllib.loads((ROOT/'src/server/war.example.toml').read_text())['war']['siege'][str(castle['id'])]
            dates={}
            for key in ('from','until'):
                when=schedule['register_'+key]
                dates[key+'_day']=strings[siege['day'][str(when['day']+1)]]
                dates[key+'_time']=when['time']
            samples.update(text_applicationcount='0',text_challengercount='0',text_money=str(castle['fee']),
                           text_date=strings[siege['dates']].format(**dates))
        if name=='repair_tip':
            root['rect']=[544,300,856,444]
            messages=tomllib.loads((ROOT/'src/profile/m8/strings/en/item.toml').read_text())
            for field,key in [('string_title','title'),('string_dur_max','max'),('string_dur_current','current'),
                              ('string_repairgold','price')]:
                samples[field]=messages['items.repair.'+key].format(durability_max=80,durability=64,repair_price=3)
        if name=='storage':
            samples.update(string_page='1 / 4',string_wareitem_name='Stored copper 240',string_item_name='Carried copper 80',
                           text_weight='Pack weight 12 / 60')
        render(root,package/'fonts',samples).save(DEST/(name+'.png'))
    (DEST/'REVIEW.md').write_text(
        "# National service courts\n\nEach town folder contains stock-viewer captures and measured resident budgets. "
        "The bank, smith quote, standings and siege register images are native-scale layout studies. Wallets and the quote use sample values. The standings "
        "use sample names and scores. The withdrawal line uses the staged castle fee. Live service transactions "
        "await the server milestones.\n")


if __name__=='__main__':
    viewer.CHANNEL=sys.argv[1]
    viewer.STORE=Path(sys.argv[2]).resolve()
    for town in SHOTS:capture(town)
    service_windows()
