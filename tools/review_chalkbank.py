"""Render the surveyed Chalkbank routes from the stock viewer at game height."""
from pathlib import Path
import csv, json, math, shutil, subprocess, sys, time, tomllib, wave
from datetime import datetime, timezone
import numpy as np
import review_a1 as viewer
from PIL import Image,ImageDraw
ROOT=viewer.ROOT
sys.path.insert(0,str(ROOT/'src/chalkbank'))
from basin import WHARF,FORK,ROUTES,BENCH,ground
DEST=Path('/tmp/cs-review/a5-chalkbank')
WORK=ROOT/'out/chalkbank/views'
def render_scene(name,eye,focus,over=False,actors=True,*,zone='chalkbank',row=5,height=ground,work=WORK,dest=DEST,hour=52200):
    high=lambda p: [p[0],round(float(height(*p[:2]))+p[2],4),p[1]]
    objs=''
    if actors and not over:
        read=lambda p:tomllib.loads((ROOT/p).read_text())
        looks={r['id']:r['character'] for r in read('package/tables/looks.toml')['row'] if 'character' in r}
        mobs={r['id']:r['look'] for r in read('src/tables/npc_templates.toml')['row']}
        for s in read(f'src/zones/{zone}.cszsrv').get('spawn',[]):
            x,y,z=s['position']
            if math.hypot(x-eye[0],z-eye[1])<45:
                objs+=f'[[scene.objects]]\nasset="{looks[mobs[s["template"]]]}"\nposition={[x,y,z]}\nheading={s.get("heading",0)}\nclip="idle"\nframe=4\n'
    src=work/(name+'.toml')
    src.write_text(f'zone="zones/{zone}.cszone"\nzone_row={row}\ntime_of_day={hour}\nweather={{preset=1,percent=0}}\n[viewport]\nwidth=900\n'+('height=900' if over else 'height=520')+'\n[camera]\nposition='+str(high(eye))+'\nlook_at='+str(high(focus))+'\nup='+str([0,0,1] if over else [0,1,0])+f'\nvertical_fov_deg={51 if over else 61}\nnear=0.05\nfar=620\n'+objs)
    out=dest/(name+'.png');viewer.command('cs-viewer',viewer.STORE,'--unsigned','--channel',viewer.CHANNEL,'--capture',src,'--out',out)
    return out
def route(actors):
    for d in (WORK,DEST):d.mkdir(parents=True,exist_ok=True)
    render_scene('overhead',(128,128,292),(128,128,0),True)
    shots=[('wharf',(42,48,1.65),(131,123,9)),('survey-steps',(87,101,1.65),(129,121,3)),
           ('kiln-road',(161,121,1.65),(165,109,2.8)),('bench-exposed',(170,181,1.65),(128,133,1)),
           ('bench-sheltered',(173,181,1.65),(187,154,1.8)),
           ('burrow-approach',(109,129,1.65),(114,134,.38)),('hart-ledge',(154,160,1.65),(156,170,1.45))]
    pics=[(name,render_scene(name,eye,focus,actors=actors)) for name,eye,focus in shots]
    viewer.sheet(DEST/'ground-views.png','Chalkbank Reach',pics,2,(505,292))

def survey():
    source=Image.open(DEST/'overhead.png').convert('RGB')
    pen=ImageDraw.Draw(source)
    altitude=ground(128,128)+292
    def pixel(point):
        x,z=point
        scale=450/math.tan(math.radians(51)/2)/(altitude-ground(x,z))
        return round(450-(x-128)*scale),round(450-(z-128)*scale)
    for path,tint in zip(ROUTES,('#f7d68b','#8fe1da','#e8b4a3')):
        vertices=[pixel(p) for p in path]
        pen.line(vertices,fill='#303632',width=6);pen.line(vertices,fill=tint,width=2)
    for pt,label,offset in [(WHARF,'Chalk Wharf',6),((84,103),'Old datum',6),((165,109),'Kiln ledger',-76),
                            (BENCH,'High bench · lamp tender',12),((204,212),'Upper survey spur',6)]:
        x,y=pixel(pt);pen.ellipse((x-4,y-4,x+4,y+4),fill='#ffedc1',outline='#463c32')
        pen.text((x+offset,y+4),label,font=viewer.font(14),fill='white',stroke_fill='#34352f',stroke_width=2)
    source.save(DEST/'quest-route.png')
    shutil.copyfile(ROOT/'package/ui/chalkbank/survey.png',DEST/'survey.png')

def models():
    from works import SIZES
    variants=[('chalk-burrower','creature',.29,2.85),('ledge-hart','creature',1.16,6.5),
              ('cut-reader','resident',.97,4.9),('kiln-hand','resident',.97,4.9)]
    zone_models('chalkbank',SIZES,variants,WORK,DEST,'Wharf, kiln and high bench',
                'Quarry residents and wildlife','Forefoot shovel and rack sweep')

def zone_models(zone,sizes,variants,work,dest,prop_title,cast_title,special_title):
    jobs=[];panels=[]
    for name,(w,h,d) in sizes.items():
        folder=work/'works'
        jobs.append((name,folder,f'obj/blocking/{zone}/{name}.glb',None,0,32,[0,h*.44,0],max(h,w,d)*2.8,12,(360,350)))
        panels.append((name.replace('-',' ').title(),folder/(name+'.png')))
    viewer.capture_groups(jobs);viewer.sheet(dest/'works.png',prop_title,panels,4,(266,249),True)
    package=ROOT/'package'
    study=work/'inspection';study.mkdir(exist_ok=True,parents=True)
    (study/'package.toml').write_text((package/'package.toml').read_text().replace('crescent.base',f'crescent.{zone}-lod',1).replace('[textures]', 'depends = { "crescent.base" = "=0.1.0" }\n[textures]'))
    jobs=[];turns=[];lods=[];films=[]
    for key,kind,centre,dist in variants:
        title=key.replace('-',' ').title();asset=f'npc/{key}/{kind}.cschr'
        desc=(package/asset).read_text();model=tomllib.loads(desc)['parts']['upper'];folder=work/key
        for level in range(4):
            descriptor=asset
            if level:
                alias=f'inspection/{key}/lod{level}.part.glb';descriptor=f'inspection/{key}/lod{level}.cschr'
                viewer.use_lod(package/model,study/alias,level)
                (study/descriptor).write_text(desc.replace(model,alias))
            name=f'lod{level}';jobs.append((name,folder,descriptor,'idle',4,32,[0,centre,0],dist,6,(320,340)))
            lods.append((title+f' · {level}',folder/(name+'.png')))
        for name,az in [('Front',0),('Quarter',35),('Side',90),('Back',178)]:
            jobs.append((name,folder,asset,'idle',4,az,[0,centre,0],dist,5,(320,340)))
            turns.append((title+' · '+name,folder/(name+'.png')))
        if kind=='creature':
            clip=tomllib.loads((package/f'npc/{key}/base.csclips').read_text())['clip'][-1]
            for i,frame in enumerate(np.linspace(clip['start'],clip['end'],8).round().astype(int)):
                name=f'special-{i}'
                jobs.append((name,folder,asset,clip['name'],int(frame),28,[0,centre,0],dist,9,(320,310)))
                films.append((clip['name'].replace('_',' ')+f' · {frame}',folder/(name+'.png')))
    viewer.command('cs-pack','build',study,'--profile',package,'--out',viewer.STORE)
    now=datetime.now(timezone.utc);channel=viewer.CHANNEL
    viewer.CHANNEL=zone+'-lod-study'
    try:
        viewer.command('cs-pack','release','--out',viewer.STORE,'--realm','crescent-dev','--channel',viewer.CHANNEL,
                       '--number',str(int(now.timestamp())),'--created',now.strftime('%Y-%m-%dT%H:%M:%SZ'),
                       '--package','crescent.base@0.1.0','--package',f'crescent.{zone}-lod@0.1.0')
        viewer.capture_groups(jobs)
    finally:viewer.CHANNEL=channel
    viewer.sheet(dest/'turnarounds.png',cast_title,turns,4,(250,252))
    viewer.sheet(dest/'lods.png',cast_title+' · authored LODs 0–3',lods,4,(250,252))
    viewer.sheet(dest/'specials.png',special_title+' · eight frames each',films,8,(174,162))

def records():
    from check_chalkbank import patrol_route
    from works import SIZES
    zone_records('chalkbank',SIZES,('chalk-burrower','ledge-hart','cut-reader','kiln-hand'),
                 'river-patrol',1300,patrol_route,DEST)

def zone_records(zone,sizes,cast,tier,first,rehearse,dest):
    from check_budgets import glb,triangle_count,sampler_loop
    from check_lower_banks import gear_counts,rows
    package=ROOT/'package'
    fits={r[0]:r[2:] for r in gear_counts(first+16)}
    paths=list(fits)+[str(p.relative_to(package)) for p in package.glob(f'item/*/{tier}/*.glb')]
    paths += [f'npc/{key}/body.part.glb' for key in cast]
    paths += [f'obj/blocking/{zone}/{key}.glb' for key in sizes]
    with (dest/'meshes.csv').open('w') as f:
        out=csv.writer(f);out.writerow(('asset','visual triangles per mesh (LOD order)','min dressed','max dressed','compatible partners'))
        for path in sorted(paths):
            doc=glb(path)
            collision={doc['nodes'][ext['collision']]['mesh'] for node in doc['nodes']
                       if (ext:=node.get('extensions',{}).get('CS_shape')) and 'collision' in ext}
            counts=[sum(triangle_count(doc,p) for p in m['primitives']) for i,m in enumerate(doc['meshes']) if i not in collision]
            out.writerow([path,' / '.join(map(str,counts)),*fits.get(path,('','',''))])
    with (dest/'rehearsal.csv').open('w') as f:
        out=csv.writer(f);out.writerow(('nation','class','arrival XP','exit XP','exit level','purchase level','spent','earned','remaining'))
        for n in (1,2):
            for c in range(1,5):out.writerow(rehearse(n,c))
    paths=[package/r['icon'].replace('.ktx2','.png') for r in rows('items').values() if first<=r['id']<first+32]
    paths+=sorted(p for p in (package/'ui'/zone).glob('*.png') if Image.open(p).size==(32,32))
    page=Image.new('RGB',(8*152,5*105),'#27363c');draw=ImageDraw.Draw(page)
    for i,path in enumerate(paths):
        icon=Image.open(path).convert('RGBA');x=i%8*152;y=i//8*105
        assert icon.size==(32,32)
        page.paste(icon,(x+4,y+28),icon);big=icon.resize((64,64),Image.Resampling.NEAREST);page.paste(big,(x+50,y+4),big)
        draw.text((x+4,y+73),path.stem,font=viewer.font(13),fill='white')
    page.save(dest/'icons.png')
    idx=json.loads(subprocess.check_output(['cs-pack','inspect',viewer.STORE,'--package','crescent.base@0.1.0','--json']))
    blobs={r['id']:r['hash'] for r in idx}
    listen=dest/'listen';listen.mkdir(exist_ok=True)
    with (dest/'audio.csv').open('w') as f:
        out=csv.writer(f);out.writerow(('asset','channels','seconds','loop start','exclusive end','L wrap delta /32768','R wrap delta /32768'))
        for wav in sorted(p for group in ('music','sound','sound/ambience') for p in (package/group/zone).glob('*.wav')):
            asset=wav.relative_to(package).with_suffix('.opus');digest=blobs[asset.as_posix()]
            blob=subprocess.check_output(['zstd','-dq','-c',viewer.STORE/'blobs'/digest[:2]/digest])
            opus=listen/asset.name;opus.write_bytes(blob[blob.index(b'OggS'):])
            with wave.open(str(wav)) as original:
                n=original.getnchannels();length=original.getnframes()
            samples=np.frombuffer(subprocess.check_output(['ffmpeg','-loglevel','error','-i',opus,'-f','s16le','-']),'<i2').reshape(-1,n)
            assert len(samples)==length
            loop=sampler_loop(wav) if n==2 else None
            if loop:
                assert loop==(0,length)
                delta=samples[0].astype(int)-samples[-1].astype(int)
                assert max(abs(delta))<130,(wav,delta)
                with wave.open(str(listen/(wav.stem+'-two-cycles.wav')),'wb') as repeat:
                    repeat.setparams((2,2,48000,0,'NONE','not compressed'));repeat.writeframes(samples.tobytes()*2)
            out.writerow([asset,n,length/48000,*(loop or ('','')),*(delta if loop else ('',''))])

def gear():
    from patrol import DESIGNS,ARMS
    from review_lower_banks import arms_and_fits
    arms_and_fits(DESIGNS,ARMS,'river-patrol','River Patrol',DEST,WORK)

if __name__=='__main__':
    viewer.CHANNEL=sys.argv[1];viewer.STORE=Path(sys.argv[2]).resolve()
    groups=sys.argv[3:] or ['route','models','gear','records']
    for folder in (DEST,WORK):folder.mkdir(parents=True,exist_ok=True)
    for group in groups:
        if group in ('route','--bare'):route(group=='route');survey()
        else:{'models':models,'gear':gear,'records':records}[group]()
