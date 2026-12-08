"""Verify the six release streams and draw labelled stereo waveform previews."""
from pathlib import Path
import json
import subprocess
import wave

import numpy as np
from PIL import Image,ImageDraw
from review_a1 import font, sheet
from check_budgets import sampler_loop

def waveforms(work,package):
    gallery=Path("/tmp/cs-review/a2/audio")
    gallery.mkdir(exist_ok=True,parents=True)
    store=package.parent/"out"
    index=json.loads(subprocess.check_output(["cs-pack","inspect",store,"--package","crescent.base@0.1.0","--json"]))
    by_id={entry["id"]:entry for entry in index}
    result=[]
    for source in sorted([*(package/"music/reach").glob("*.wav"),*(package/"sound/ambience/reach").glob("*.wav")]):
        asset=source.relative_to(package).with_suffix(".opus").as_posix()
        digest=by_id[asset]["hash"]
        encoded=subprocess.check_output(["zstd","-dq","-c",store/"blobs"/digest[:2]/digest])
        start,end=sampler_loop(source)
        tags=[b"CS_LOOP_START=" in encoded,b"CS_LOOP_END=" in encoded]
        if any(tags):
            if not all(text.encode() in encoded for text in (f"CS_LOOP_START={start}",f"CS_LOOP_END={end}")):
                raise ValueError(f"{asset}: inconsistent encoded loop tags")
        elif start==0:
            print(f"{asset}: full-stream fallback for absent WAV loop tags (spec #44)")
        else:
            raise ValueError(f"{asset}: the packer dropped a partial loop")
        playable=gallery/(source.stem+".opus")
        playable.write_bytes(encoded)
        playable.chmod(0o644)
        decoded=subprocess.check_output(["ffmpeg","-loglevel","error","-i",playable,"-f","s16le","-acodec","pcm_s16le","-"])
        samples=np.frombuffer(decoded,"<i2").reshape(-1,2)
        with wave.open(str(source)) as wav:
            if len(samples)!=wav.getnframes() or wav.getframerate()!=48000 or end!=len(samples):
                raise ValueError(f"{source}: decoded stream differs in length")
        normalized=samples.astype(float)/32768
        edge=np.max(np.abs(normalized[0]-normalized[-1]))
        local=np.vstack((np.diff(normalized[-480:],axis=0),np.diff(normalized[:480],axis=0)))
        if edge>max(.002,np.percentile(np.abs(local),99.9)*1.8):
            raise ValueError(f"{asset}: decoded discontinuity at the wrap")
        if np.max(np.abs(samples.astype(float)))>32760 or np.array_equal(samples[:,0],samples[:,1]):
            raise ValueError(f"{source}: clipped or collapsed stereo")
        image=Image.new("RGB",(760,250),(28,38,46))
        pen=ImageDraw.Draw(image)
        for ch,colour in enumerate(("#A3CFCC","#D2AE80")):
            baseline=72+ch*83
            pen.line((0,baseline,760,baseline),fill="#53626A")
            for x,window in enumerate(np.array_split(samples[:,ch],760)):
                pen.line((x,baseline-45*float(window.max())/32768,x,baseline-45*float(window.min())/32768),fill=colour)
        pen.text((12,207),f"48 kHz stereo   /   {len(samples)/48000:g} s   /   forward loop",font=font(20),fill="#ECE3D2")
        path=work/(source.stem+".png")
        image.save(path)
        result.append((source.stem.replace("-"," ").title(),path))
    if len(result)!=6: raise ValueError("expected four ambience beds and two scores")
    for title,rows in (("Music",result[:2]),("Ambience",result[2:])):
        sheet(gallery/(title.lower()+".png"),"Bellwater Reach  /  "+title,rows,2,(440,160))
    return result
