"""Measure every decoded release cue and assemble an indexed listening reel from the actual Opus streams."""
from pathlib import Path
import json,subprocess,wave,tomllib
import numpy as np
from PIL import Image,ImageDraw
import review_a1 as viewer
from review_a3_sets import DEST
from check_budgets import sampler_loop
def review(key,store):
    if key == "bindings":
        from review_sound_bindings import review as check_bindings
        return check_bindings(store)
    folder=DEST/("sound-"+key);folder.mkdir(parents=True,exist_ok=True)
    result=json.loads(subprocess.check_output(["cs-pack","inspect",str(store),"--package",
                                               "crescent.base@0.1.0","--json"]))
    manifest={entry["id"]:entry for entry in result}
    bindings=tomllib.loads((viewer.ROOT/"src/sound/bindings"/(key+".toml")).read_text())["cue"]
    reel=[];clock=0;rows=[];columns=2;cw,ch=365,96
    im=Image.new("RGB",(columns*cw,54+ch*((len(bindings)+1)//2)),"#19272f");pen=ImageDraw.Draw(im)
    pen.text((12,10),key.title()+" · Bellwater sound cues",font=viewer.font(23),fill="#efdab3")
    for i,row in enumerate(bindings):
        asset=row["asset"];entry=manifest[asset];name=Path(asset).stem
        assert entry["kind"]=="sound" or entry["kind"]=="audio",(asset,entry["kind"])
        digest=entry["hash"];blob=store/"blobs"/digest[:2]/digest
        raw=blob.read_bytes()
        if not raw.startswith(b"OggS"):raw=subprocess.check_output(["zstd","-dq","-c",blob])
        stream=folder/(name+".opus");stream.write_bytes(raw)
        source=viewer.PACKAGE/Path(asset).with_suffix(".wav")
        with wave.open(str(source)) as wav:
            samples=wav.getnframes();channels=wav.getnchannels()
            assert wav.getframerate()==48000 and channels==(2 if key=="weather" else 1)
        decoded=subprocess.check_output(["ffmpeg","-loglevel","error","-i",str(stream),"-f","s16le","-acodec","pcm_s16le","-"])
        pcm=np.frombuffer(decoded,"<i2").reshape(-1,channels)
        assert len(pcm)==samples and np.max(np.abs(pcm.astype(float)))<32767 and np.std(pcm)>100,asset
        loop=sampler_loop(source)
        if key=="weather":
            assert loop==(0,samples)
            if b"CS_LOOP_END" in raw:assert f"CS_LOOP_END={samples}".encode() in raw
        else:assert loop is None
        start=clock/48000;pause=np.zeros((10560,channels),dtype=np.int16)
        reel.extend((pcm,pause));clock+=len(pcm)+len(pause)
        duration=samples/48000
        rows.append(f"| [{name}]({name}.opus) | {row['id']} | {duration:.3f} | {start:.2f} | {str(loop) if loop else '—'} |")
        x=(i%columns)*cw+9;y=53+(i//columns)*ch
        pen.text((x,y),name.replace("-"," "),font=viewer.font(15),fill="#e4d1ac")
        for j,w in enumerate(np.array_split(pcm,cw-24)):
            hi,lo=w.max()/32768,w.min()/32768
            pen.line((x+j,y+53-hi*31,x+j,y+53-lo*31),fill="#88c8b8")
    im.save(folder/"waveforms.png")
    with wave.open(str(folder/"listen.wav"),"wb") as out:
        out.setparams((channels,2,48000,0,"NONE","not compressed"));out.writeframes(np.concatenate(reel).astype("<i2").tobytes())
    (folder/"REVIEW.md").write_text(f"# {key.title()} sound review\n\n[Listening reel](listen.wav) · [Waveforms](waveforms.png)\n\n{len(bindings)} original cues at 48 kHz, {channels} channel(s). The reel and measurements use samples decoded from the packaged Opus streams. Zero mesh triangles and zero textures. Loop positions are sample frames, with an exclusive end.\n\n| Cue | ID | Length (s) | Reel start (s) | Loop |\n|---|---:|---:|---:|---|\n"+"\n".join(rows)+"\n")
