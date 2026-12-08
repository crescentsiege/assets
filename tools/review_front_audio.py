"""Decode the release streams and audition the joins, signals and full battle mix."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import subprocess
import shutil
from tempfile import TemporaryDirectory

import numpy as np
from check_front_audio import ROOT, P, SCORE, MUSTER, CUT, SIGNALS, SECONDS, owner_drill
from check_budgets import sampler_loop
from check_charter import read
from review_a1 import sheet

DEST=Path('/tmp/cs-review/a6-acceptance')
LISTEN=DEST/'listen'
STORE=ROOT/'out'
RATE=48000


def load_asset(records,key):
    name=key+'.opus'
    rec=records[name]
    digest=rec['hash']
    packed=subprocess.check_output(['zstd','-dc',STORE/'blobs'/digest[:2]/digest])
    assert len(packed)==rec["size"]
    file=LISTEN/(Path(key).name+'.opus')
    file.write_bytes(packed)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',file]))
    info,=probe['streams']
    channels=info['channels']
    assert info['codec_name']=='opus' and int(info['sample_rate'])==RATE
    assert channels==(1 if key in SIGNALS else 2)
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',file,'-f','f32le','-'])
    samples=np.frombuffer(raw,'<f4').reshape(-1,channels)
    assert len(samples)==round(SECONDS[key]*RATE) and abs(samples).max()<1
    tags={k.upper():v for k,v in info.get('tags',{}).items()}
    loop=sampler_loop((P/key).with_suffix('.wav'))
    report={'frames':len(samples),'channels':channels,'seconds':len(samples)/RATE,'decoded_peak':float(abs(samples).max()),
            'manifest_hash':digest,'opus_sha256':hashlib.sha256(packed).hexdigest(),'loop':loop}
    if loop:
        start,end=loop
        encoded=[tags.get(k) for k in ('CS_LOOP_START','CS_LOOP_END')]
        assert encoded==[str(start),str(end)], (name,encoded,loop)
        report['loop_comments']='present'
        seam=abs(samples[start]-samples[end-1]).max()
        local=np.diff(np.concatenate((samples[end-480:end],samples[start:start+480])),axis=0)
        assert seam<=max(.002,1.8*np.percentile(abs(local),99.9))
        report['decoded_seam']=float(seam)
        flac(file.with_name(file.stem+'-twice.flac'),np.tile(samples[start:end],(2,1)))
    else:
        assert not {'CS_LOOP_START','CS_LOOP_END'}.intersection(tags)
    return samples,report


def flac(file,samples):
    pcm=np.rint(np.clip(samples,-1,1)*32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar','48000','-ac',str(samples.shape[1]),
                    '-i','pipe:0','-c:a','flac',file],input=pcm,check=True)


def listen(package):
    LISTEN.mkdir(parents=True,exist_ok=True)
    records={r['id']:r for r in json.loads(subprocess.check_output(['cs-pack','inspect',STORE,'--package',package,'--json']))}
    audio={}; report={}
    for key in SECONDS:audio[key],report[key]=load_asset(records,key)
    # Audition a loud middle passage using AUD-052 battle gain. Include the
    # retained underflow voice in the central court, and the south bed at Kiln.
    # The short excerpt begins on arrival, with no signal for the owner snapshot.
    base=audio[SCORE][40*RATE:58*RATE].copy()*.8
    base_package='crescent.base@0.1.0'
    base_records=records if package==base_package else {
        r['id']:r for r in json.loads(subprocess.check_output(['cs-pack','inspect',STORE,'--package',base_package,'--json']))}
    h=base_records['sound/ambience/weir/underflow.opus']['hash']
    underflow_bytes=subprocess.check_output(['zstd','-dc',STORE/'blobs'/h[:2]/h])
    underflow=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i','pipe:0','-f','f32le','-'],
                            input=underflow_bytes),'<f4').reshape(-1,2)
    base[:9*RATE]+=audio[MUSTER][4*RATE:13*RATE]+underflow[np.arange(9*RATE)%len(underflow)]
    base[9*RATE:]+=audio[CUT][7*RATE:16*RATE]
    mix=base.copy()
    timings=(2.5,6.25,12.5)
    for n,key in zip(timings,SIGNALS):
        start=round(n*RATE)
        signal=audio[key][:,0]
        mix[start:start+len(signal)]+=signal[:,None]
        # Compare equal-length windows, centred on the most audible 200 ms.
        size=RATE//5
        power=[np.mean(signal[j:j+size]**2) for j in range(0,len(signal)-size,RATE//50)]
        at=int(np.argmax(power))* (RATE//50)
        bed=base[start+at:start+at+size]
        margin=10*np.log10(max(power)/np.mean(bed**2))
        assert margin>=3,(key,margin)
        report[key]['cue_over_mix_db']=round(float(margin),2)
    assert np.abs(mix).max()<1
    # Switch beds midway as a listener crosses the sound-area boundary.
    flac(LISTEN/'crossings-mix.flac',mix)
    report['audition']={'cue_seconds':timings,'peak':round(float(np.abs(mix).max()),5)}
    (DEST/'audio-measurements.json').write_text(json.dumps(report,indent=2)+'\n')
    (DEST/'owner-drill.txt').write_text('\n'.join(owner_drill())+'\n')
    (DEST/'REVIEW.md').write_text(
        '# The Divided Measure · A6 acceptance\n\n'
        'Start with [the crossing mix](listen/crossings-mix.flac). It begins with the field already occupied. '
        'The Accord bells enter at 2.50 s, the Dominion bronze at 6.25 s and the clan seal at 12.50 s. '
        'The listener crosses from the gauge into the south cut at 9 s. The three files ending in '
        '`-twice.flac` each contain two complete cycles decoded from the package. '
        'The six Opus files are the actual packed streams. Peak levels, wrap measurements, loop endpoints '
        'and score-to-cue comparisons are in audio-measurements.json.\n\n'
        'routes.png covers the whole front. approaches.png shows the arrival pads and courts. '
        'convergence.png compares the crowd sizes, and crown-128.png is the native 1080p frame. '
        'standard-states.png shows the actual three owner textures bound to Crown. '
        'stillmere/ and embercut/ contain the overhead and street-height captures. '
        'bench/ and crowd-results.txt give the stock moving-camera timings. zone-*-voices.csv are stock '
        'viewer logs. owner-drill.txt records the separate ownership rehearsal. '
        'The maintainer approved the listening mix. Live M11/M12 packet, storage and tick checks await the realm.\n')
    return report


def verify_release(channel):
    # Sign only a scratch copy. The realm and key exist for this check alone.
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/'channels').mkdir()
        for folder in ('blobs','packages'):(root/folder).symlink_to(STORE/folder,target_is_directory=True)
        copy=root/'channels'/(channel+'.release')
        shutil.copyfile(STORE/'channels'/copy.name,copy)
        key=root/'review.key'
        entry=subprocess.check_output(['cs-pack','keygen','--out',key],text=True).splitlines()[1]
        realm=root/'local.csrealm'
        realm.write_text(f'id="crescent-dev"\nname="Weir acceptance"\nchannel="{channel}"\n'
                         f'content_keys=[{entry}]\nbuild_keys=[]\ncontent_url="https://localhost.invalid"\n'
                         'build_url="https://localhost.invalid"\n[login]\nhost="localhost"\nport=1234\n')
        subprocess.run(['cs-pack','sign',copy,'--key',key],check=True,capture_output=True)
        result=subprocess.run(['cs-pack','verify',root,'--realm-file',realm,'--channel',channel,
                               '--history-dir',root/'history'],check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        (DEST/'verified-release.txt').write_text(result.stdout)


def world_views(channel):
    import review_front as front
    import review_a1 as viewer
    viewer.CHANNEL=channel
    front.DEST=DEST
    front.overhead()
    front.crowd()
    panels=[]
    for title,position,focus in [('West muster',(64,256,1.65),(64,225,1.8)),
                                ('East muster',(448,256,1.65),(448,225,1.8)),
                                ('Reedcut',(228,133,1.65),(253,133,4.3)),
                                ('Crown',(256,242,1.65),(255,260,1.45)),
                                ('Kiln',(229,382,1.65),(253,382,4.3))]:
        panels.append((title,front.shot(title.lower().replace(' ','-'),position,focus)))
    sheet(DEST/'approaches.png','Across the Weir',panels,2,(480,278))
    from review_homelands import capture
    import review_homelands as homes
    homes.DEST=DEST
    for town in ('stillmere','embercut'):capture(town)
    wkc=read('src/profile/m12/wkc.toml')['wkc']
    binding=next(r for r in wkc['objective_flags'] if r['war']==1 and r['index']==0)
    panels=[(name,(P/row['texture']).with_suffix('.png')) for name,row in
            zip(('Vacant','Lunar Accord','Solar Dominion'),binding['textures'],strict=True)]
    sheet(DEST/'standard-states.png','Crown standard · three bound owner textures',panels,3,(256,256))


def sound_logs(channel):
    for zone,required in ((3,{1305,1306,1307,1308}),(9,{2}),(10,{1309})):
        path=DEST/f'zone-{zone}-voices.csv'
        subprocess.run(['cs-viewer',STORE,'--unsigned','--channel',channel,'--sound-log',str(zone),
                        '--frames','720','--out',path],check=True)
        with path.open() as f:voices=list(csv.DictReader(f))
        streams={int(v['sound_id']) for v in voices if v['voice_kind']=='stream'}
        assert required<=streams,(zone,streams)
        assert not any(int(v['sound_id']) in (1301,1302,1303) for v in voices)


def benchmark(channel):
    from bench_front import run
    run(channel,DEST)
    p95=[]
    for count in (0,32,64,128):
        text=(DEST/'bench'/f'{count}.txt').read_text()
        row=next(line for line in text.splitlines() if line.split()[:2]==['Total','Wall'])
        p95.append(float(row.split()[4]))
    (DEST/'crowd-results.txt').write_text('\n'.join(f'{n} characters: p95 {t:.3f} ms'
                                          for n,t in zip((0,32,64,128),p95))+'\n')
    print('Stock fly-through p95 (ms):',p95)
    assert max(p95)<=33


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--package',default='crescent.base@0.1.0')
    parser.add_argument('--channel')
    args=parser.parse_args()
    listen(args.package)
    if args.channel:
        verify_release(args.channel)
        world_views(args.channel)
        sound_logs(args.channel)
        benchmark(args.channel)
