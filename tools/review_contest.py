"""Capture Crown cover, both muster shoulders and the staged ownership rehearsal."""
import re
import sys
from pathlib import Path
from PIL import Image
import review_front as front
import review_a1 as viewer
from review_a3_ui import render
from check_charter import read
from check_contest import control

DEST=Path('/tmp/cs-review/a6-contest')
BEFORE=DEST/'before'
MAPS=read('src/profile/m12/wkc.toml')['wkc']['war_map']


def capture_before():
    # The approved checkpoint's release is content-addressed and stays available
    # beside the current one. Save its identical-camera counterparts separately.
    front.DEST=BEFORE
    viewer.CHANNEL='review-a6-front'
    front.overhead()
    front.shot('crown-works',(207,301,24),(256,256,2))
    front.shot('court-cover',(252,272,1.65),(265,251,1.55))


def field_views():
    front.overhead()
    front.shot('crown-works',(207,301,24),(256,256,2))
    front.shot('court-cover',(252,272,1.65),(265,251,1.55))
    front.shot('west-fields',(161,226,1.65),(139,249,1.5))
    front.shot('east-fields',(320,186,1.65),(338,204,1.4))
    front.shot('south-fields',(325,350,1.65),(350,354,1.25))
    viewer.sheet(DEST/'crown-cover.png','Crown Gauge · assembly court',
                 [(label,folder/(name+'.png')) for name in ('crown-works','court-cover')
                  for label,folder in [('Approved layout',BEFORE),('With cover',DEST)]],2,(510,296))
    viewer.sheet(DEST/'fields.png','Between the upper Weir roads',
                 [(title,DEST/(key+'-fields.png')) for title,key in [('West bank','west'),('East bank','east'),('Southern approach','south')]],3,(440,256))
    front.crowd()


def shoulders():
    panels=[]
    for bank,column in [('Stillmere',0),('Embercut',2)]:
        for hour,label in [(32000,'08:53'),(49000,'13:36')]:
            for channel,version in [('review-a6-front','Before'),(viewer.CHANNEL,'After')]:
                # Use the original overhead pose and change only the hour.
                base=(front.WORK/f'survey-1-{column}.toml').read_text()
                spec=front.WORK/'shoulder-light.toml'
                spec.write_text(re.sub(r'time_of_day=\d+',f'time_of_day={hour}',base))
                raw=DEST/f'{bank.lower()}-{version.lower()}-{hour}.png'
                viewer.command('cs-viewer',viewer.STORE,'--unsigned','--channel',channel,'--capture',spec,'--out',raw)
                crop=raw.with_name(raw.stem+'-crop.png')
                left=110 if column==0 else 172
                with Image.open(raw) as im:im.crop((left,46,left+175,414)).save(crop)
                panels.append((f'{bank} · {version} {label}',crop))
    viewer.sheet(DEST/'muster-light.png','Muster shoulders · fixed camera, two sun positions',panels,4,(205,349))


def map_picture(layer,owners,score,name):
    window=layer['window']
    root=read(f'package/ui/layouts/{window}.cslayout')['root']
    for path in layer['show']:control(root,path).pop('hidden',None)
    if window=='minimap':
        # WKC-021 replaces the normal zoomed view with the full-zone image.
        control(root,'Group_MiniMap/Img_MiniMap')['hidden']=True
        control(root,'Group_MiniMap/Img_MiniMapBackground')['hidden']=True
    marks=control(root,layer['group'])
    pictures={r['owner']:r for r in layer['pictures']}
    for index,owner in owners.items():
        a=control(marks,layer['area'].format(n=index))
        l,t,r,b=a['rect'];pic=pictures[owner]
        a['children']=[dict(id='',kind='image',rect=[0,0,r-l,b-t],texture=pic['texture'],uv=pic['uv'])]
    samples={'txt_page':'Upper Weir','str_zoneid':'Upper Weir','Text_Position':'256, 260',
             '@world':Image.open(DEST/'court-cover.png').convert('RGBA')}
    for nation in (1,2):
        for key in ('scores','totals'):
            samples[control(root,layer[key][str(nation)])['id']]=str(score[nation-1])
    path=DEST/(name+'.png')
    render(root,viewer.PACKAGE/'fonts',samples).save(path)
    return path


def map_studies():
    case=read('src/profile/m12/front-session.toml')['contest'][0]
    panels=[]
    owners={0:0,5:0,6:0}
    world,=[l for l in MAPS if l['window']=='world_map']
    mini,=[l for l in MAPS if l['window']=='minimap']
    panels.append(('Opening · neutral',map_picture(world,owners,[0,0],'map-start')))
    for i,((index,owner),score) in enumerate(zip(case['captures'],case['scores'],strict=True),1):
        owners[index]=owner
        if i==2:
            panels.append(('Arrival · split holdings',map_picture(world,owners,score,'map-arrival')))
            map_picture(mini,owners,score,'minimap-arrival')
        elif i>=3:
            title='Reedcut recaptured' if i==3 else 'Hold reached'
            panels.append((title,map_picture(world,owners,score,'map-change-'+str(i))))
    viewer.sheet(DEST/'war-maps.png','Gauge Watch · staged objective owners and totals',panels,2,(480,360))


def capture(channel):
    viewer.STORE=viewer.ROOT/'out'
    for p in (DEST,BEFORE,front.WORK):p.mkdir(parents=True,exist_ok=True)
    capture_before()
    front.DEST=DEST;viewer.CHANNEL=channel
    field_views();shoulders();map_studies()
    (DEST/'REVIEW.md').write_text(
        '# Upper Weir · contest and siege\n\n'
        'crown-cover.png and muster-light.png compare the approved and revised stock releases. '
        'fields.png and routes.png show the two banks. convergence.png and the four full-size Crown frames '
        'show the revised cover at 0, 32, 64 and 128 characters. bench/ holds independent moving-camera timings.\n\n'
        'war-maps.png follows the staged Gauge Watch drill. map-arrival.png and minimap-arrival.png are '
        'native-scale layout studies. The full-extent marks and scores use staged data. '
        'The content drill in tools/check_contest.py runs without a realm.\n')


if __name__=='__main__':capture(sys.argv[1])
