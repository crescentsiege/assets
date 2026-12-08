"""Audit the five delivery packets against the launch package and capture all six routes."""
import csv
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image
import review_a1 as viewer
from check_budgets import sampler_loop
from check_launch import ROUTES, ORDERED, ROOT, data, main as rehearse

DEST=Path('/tmp/cs-review/a5-acceptance')
PACKETS=DEST.parent
WORK=ROOT/'out/launch'
UPPER={'chalkbank':'chalkbank','fen':'lantern-fen','copper':'copper','terrace':'terrace'}

def crew():
    jobs=[];panels=[]
    for key in ('cut-reader','wire-reader','kiln-hand','outlet-smith'):
        for title,angle in [('Front',0),('Quarter',35),('Side',90),('Back',178)]:
            folder=WORK/'poses'/key
            jobs.append((title,folder,f'npc/{key}/resident.cschr','idle',4,angle,[0,1.05,0],5.35,4,(380,475)))
            panels.append((key.replace('-',' ').title()+' · '+title,folder/(title+'.png')))
    viewer.capture_groups(jobs);viewer.sheet(DEST/'workers.png','Chalkbank and Siltglass · working clothes',panels,4,(262,302))

def pictures():
    lower=PACKETS/'a5-lower-banks';panels=[];icons=[];specimens=[];mounts=[]
    photos=[(lower/'reach-route.png',lower/'ground-views.png'),
            (lower/'sedge-route.png',PACKETS/'a5-warrior/wallow-approach.png')]
    photos.extend((PACKETS/f'a5-{name}/quest-route.png',PACKETS/f'a5-{name}'/(view+'.png'))
                  for name,view in zip(UPPER.values(),('survey-steps','lamp-house-close','pump-pan','old-outlet')))
    for (_,name,_),(over,eye) in zip(ROUTES,photos):
        panels.extend([(name.title()+' · route',over),(name.title()+' · ground',eye)])
    viewer.sheet(DEST/'six-bands.png','From Bellwater to the old outlet',panels,4,(310,235))
    for _,folder in [('lower','lower-banks'),*UPPER.items()]:
        packet=PACKETS/('a5-'+folder)
        for f in packet.glob('fits/*.png'):
            with Image.open(f) as im:im.verify()
        assert len(list((packet/'fits').glob('*.png')))==8
        for nation in ('lunar','solar'):
            for kind in ('arms','mounts'):
                with Image.open(packet/f'{nation}-{kind}.png') as im:im.verify()
            mounts.append((folder+' · '+nation,packet/f'{nation}-mounts.png'))
        ico=packet/('item-icons.png' if folder=='lower-banks' else 'icons.png')
        icons.append((folder,ico))
        if folder!='lower-banks':
            for title in ('turnarounds','lods','specials','works'):
                with Image.open(packet/(title+'.png')) as im:im.verify()
            specimens.append((folder+' · eight frames per animal',packet/'specials.png'))
    viewer.sheet(DEST/'specials.png','Eight creature specials',specimens,1,(850,249))
    viewer.sheet(DEST/'mounts.png','Five issues · both nations',mounts,2,(577,264))
    stages=[];expiry=0
    for role in ORDERED:
        packet=PACKETS/('a5-'+role.lower())
        with (packet/'frame-counts.csv').open() as f:
            for r in csv.DictReader(f):
                assert int(r['expired'])==0 and max(int(r['t'+str(t)]) for t in range(1,6))>0,r
                expiry+=1
        electives=[r for r in data('skills') if r['icon'].startswith(f'ui/icons/electives/{role.lower()}/')]
        for r in electives:
            name=Path(r['icon']).stem
            with Image.open(packet/f'{name}.png') as im:im.verify()
        icons.append((role+' elective icons',packet/'icons.png'))
        stages.append((role+' · party context',packet/'party.png'))
    viewer.sheet(DEST/'party-casts.png','Four classes at game scale',stages,2,(540,230))
    viewer.sheet(DEST/'icons.png','Equipment, quest stamps and elective pages',icons,3,(370,220))
    return expiry

def audio():
    assets=json.loads(viewer.command('cs-pack','inspect',viewer.STORE,'--package','crescent.base@0.1.0','--json'))
    by_id={r['id']:r['hash'] for r in assets}
    sources=[viewer.PACKAGE/'sound/ambience/lower-banks/south-bank-rushes.wav']
    for slug in UPPER:
        for dir in ('music','sound','sound/ambience'):sources.extend(sorted((viewer.PACKAGE/dir/slug).glob('*.wav')))
    sources.extend(sorted((viewer.PACKAGE/'sound/electives').rglob('*.wav')))
    assert len(sources)==85
    loops=worst=0
    with (DEST/'audio.csv').open('w',newline='') as f:
        out=csv.writer(f);out.writerow(('packed asset','channels','frames at 48 kHz','seconds','loop start','exclusive end','left seam','right seam'))
        for source in sources:
            asset=source.relative_to(viewer.PACKAGE).with_suffix('.opus').as_posix()
            h=by_id[asset];blob=subprocess.check_output(['zstd','-dqc',viewer.STORE/'blobs'/h[:2]/h])
            recording=blob[blob.index(b'OggS'):]
            with wave.open(str(source)) as wav:
                channels=wav.getnchannels();frames=wav.getnframes();assert wav.getframerate()==48000
            pcm=subprocess.check_output(['ffmpeg','-loglevel','error','-i','pipe:0','-f','s16le','-'],input=recording)
            aud=np.frombuffer(pcm,dtype='<i2').reshape(-1,channels)
            assert len(aud)==frames,(asset,len(aud),frames)
            bounds=sampler_loop(source);delta=[]
            if channels==2:
                assert bounds==(0,frames)
                delta=aud[0].astype(int)-aud[-1].astype(int)
                worst=max(worst,max(abs(delta)));loops+=1
            out.writerow([asset,channels,frames,frames/48000,*(bounds or ('','')),*delta])
    assert loops==13 and worst<130
    return loops,worst

def run(groups):
    DEST.mkdir(parents=True,exist_ok=True)
    if 'tables' in groups:rehearse(DEST)
    if 'crew' in groups:crew()
    if 'sheets' in groups:print(f'{pictures()} expiry comparisons verified')
    if 'audio' in groups:print('Decoded 85 recordings; stereo loops and peak seam delta:',*audio())
    if 'fly' in groups:
        results=[]
        for zone,slug,_ in ROUTES:
            log=viewer.command('cs-viewer',viewer.STORE,'--channel',viewer.CHANNEL,'--unsigned','--fly-through',str(zone),'--frames','120')
            results.extend(line for line in log.splitlines() if line.startswith(('ok zone','fly-through:')))
        (DEST/'viewer.txt').write_text('\n'.join(results)+'\n')
        assert len(results)==12
if __name__=='__main__':
    viewer.CHANNEL=sys.argv[1];viewer.STORE=Path(sys.argv[2]).resolve()
    run(sys.argv[3:] or ['tables','crew','sheets','audio','fly'])
