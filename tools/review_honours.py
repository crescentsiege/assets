"""Review the national pennons in the back slot and the Crown charter fittings."""
from datetime import datetime, timezone
import sys
import shutil
import subprocess
from pathlib import Path
from check_watch_honours import board
from review_a3_ui import render
import review_a1 as viewer
import review_front as front
from check_charter import read,rows
from review_muster import DEST

WORK=viewer.ROOT/'out/rewards/fits'
SOURCE=WORK/'source'
P=viewer.PACKAGE


def fits():
    looks=rows('item_looks').values()
    replacements=read('src/profile/m11/social.toml')['clans']['cloak_replaces']
    for body in range(1,9):
        item=1801 if body<=4 else 1802
        personal,=(r['plug'] for r in looks if r['model']==item and r['body']==body)
        slug=Path(personal).stem
        root=P/'chr'/slug
        if body==1:root=root/'starter'
        uniform='hingeward' if body<=4 else 'dawn-scale'
        descriptor=(root/uniform/'worn.cschr').read_text()
        clan=rows('clan_cloaks')[1 if body<=4 else 2]['plug_model']
        overlay,=(r['plug'] for r in looks if r['model']==clan and r['body']==body)
        for suffix,plug in [('pennon',personal),('clan',overlay if replacements else personal)]:
            yield slug,suffix,descriptor+f'\n[plugs]\nback = "{plug}"\n'


def prepare():
    (SOURCE/'inspection').mkdir(parents=True,exist_ok=True)
    (SOURCE/'package.toml').write_text('name="crescent.honour-study"\nversion="0.1.0"\ndepends={"crescent.base"="=0.1.0"}\n')
    for body,mode,desc in fits():
        (SOURCE/'inspection'/f'{body}-{mode}.cschr').write_text(desc)
    for directory,pattern in [('item/pennons','*'),('obj/blocking/front','*')]:
        (SOURCE/directory).mkdir(parents=True,exist_ok=True)
        for path in (P/directory).glob(pattern):
            if path.name!='provenance.toml':shutil.copyfile(path,SOURCE/directory/path.name)
    subprocess.run(['cs-pack','build',SOURCE,'--profile',P,'--out',viewer.STORE],check=True)
    now=datetime.now(timezone.utc)
    subprocess.run(['cs-pack','release','--out',viewer.STORE,'--realm','crescent-dev','--channel','honour-study',
        '--number',str(int(now.timestamp())),'--created',now.strftime('%Y-%m-%dT%H:%M:%SZ'),
        '--package','crescent.base@0.1.0','--package','crescent.honour-study@0.1.0'],check=True)


def capture():
    viewer.CHANNEL='honour-study'
    files=DEST/'fits';files.mkdir(parents=True,exist_ok=True)
    panels=[];priority=[]
    for body,mode,_ in fits():
        if mode=='clan' and body not in ('human_f','solar_beast_m'):continue
        for label,angle in [('Back',180),('Quarter',126)]:
            stem=f'{body}-{mode}-{angle}'
            clipped=viewer.capture((stem,files,'inspection/'+body+'-'+mode+'.cschr','idle',5,angle,
                                    (0,1.01,0),4.9,3,(350,510)))
            if clipped:raise ValueError(stem)
            pair=(body.replace('_',' ')+' · '+label,files/(stem+'.png'))
            if mode=='pennon':panels.append(pair)
            if body in ('human_f','solar_beast_m') and angle==180:priority.append((body+' · '+mode,pair[1]))
    viewer.sheet(DEST/'pennon-fits.png','The Watch pennons · eight back-slot fits',panels,4,(240,335))
    viewer.sheet(DEST/'clan-priority.png','Back slot · preference applied to a clan member',priority,4,(265,350))
    parts=[]
    for name,height,distance in [('seal-socket',.55,3.6),('charter-seat',.85,6.9),('siege-stone',.7,4.8)]:
        viewer.capture((name,files,'obj/blocking/front/'+name+'.glb',None,0,32,(0,height,0),distance,12,(440,380)))
        parts.append((name,files/(name+'.png')))
    viewer.sheet(DEST/'clan-fittings.png','Crown Gauge · charter fittings',parts,3,(365,298))


def board_frames():
    states=board()
    panels=[]
    board_sections=read('src/tables/board_sections.toml')['row']
    for nation in (1,2):
        name=('Accord','Dominion')[nation-1]
        for stage in ('settled','donation','rollover'):
            root=read('package/ui/layouts/vote_board.cslayout')['root']
            for section in board_sections:
                group=next(c for c in root['children'] if c['id']==section['group'])
                records = states.get((stage,nation,section['section']),[]) if section['section'] in (2,3) else []
                for child in group['children']:
                    if not child['id'] or '_' not in child['id']:continue
                    field,index=child['id'].rsplit('_',1)
                    i=int(index)
                    if i>=len(records) or field not in ('id','work'):
                        child['hidden']=True
                    else:
                        who,value=records[i]
                        child['hidden']=False
                        child['text']={'literal':who if field=='id' else f'{value} points'}
            path=DEST/(name.lower()+'-'+stage+'.png')
            render(root,P/'fonts').save(path)
            panels.append((name+' · '+stage,path))
    viewer.sheet(DEST/'standings.png','Herald boards · staged national standings',panels,3,(470,352))


def court_frames(channel):
    front.DEST=DEST
    viewer.CHANNEL=channel
    front.overhead()
    front.crowd()
    before=DEST.parent/'a6-contest'
    viewer.sheet(DEST/'breastworks.png','Crown Gauge · 64 per nation',
                 [('Earlier court',before/'crown-128.png'),('Two breastworks',DEST/'crown-128.png')],1,(1056,594))
    panels=[]
    for name,eye,aim in [('Court aisle',(255,242,1.65),(251,252,1.45)),
                         ('Charter seat',(241,245,1.65),(239,240,1.12)),
                         ('Siege mark',(257,261,1.65),(256,257.75,1.12)),
                         ('Seal socket',(242,228,13.9),(245,237,14.85))]:
        panels.append((name,front.shot(name.lower().replace(' ','-'),eye,aim,(800,480),48)))
    viewer.sheet(DEST/'gauge.png','Inside the Crown court',panels,2,(430,258))


if __name__=='__main__':
    prepare()
    capture()
    board_frames()
    if len(sys.argv)>1:court_frames(sys.argv[1])
