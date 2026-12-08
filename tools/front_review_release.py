"""Build a review overlay with an open-gate copy of zone 3. The base zone starts closed."""
from pathlib import Path
from datetime import datetime, timezone
import math
import shutil
import subprocess
import sys
import tomllib
import re

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'package'
STORE=ROOT/'out'
SOURCE=STORE/'front-work/review-source'
sys.path.insert(0,str(ROOT/'src/front'))
from upper import GATES


def build():
    SOURCE.mkdir(parents=True,exist_ok=True)
    def copy(rel):
        dest=SOURCE/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(P/rel,dest)
    (SOURCE/'package.toml').write_text('name="crescent.front-study"\nversion="0.1.0"\ndepends={"crescent.base"="=0.1.0"}\n')
    for zone in ('weir','embercut'):
        recipe=f'terrain/{zone}.terrain.toml';copy(recipe)
        terrain=tomllib.loads((P/recipe).read_text())
        for path in [terrain['tile_image'],terrain['height']['image'],terrain['colour_map']['image'],
                     *[str(Path(t).with_suffix('.png')) for t in terrain['tile_textures']]]:copy(path)
        path=f'zones/{zone}.zone.toml';copy(path)
        for shape in {o['shape'] for o in tomllib.loads((P/path).read_text())['objects']}:copy(shape)
    for path in ['obj/blocking/front/works.png','npc/tilewright/livery.png',*['environment/standards/'+k+'.png' for k in ('neutral','accord','dominion')]]:copy(path)
    text=(P/'zones/weir.zone.toml').read_text()
    motions=tomllib.loads((ROOT/'src/tables/object_motions.toml').read_text())['row']
    opened={r['kind']:r['parts'][0] for r in motions if r['open']}
    def rotate(m):
        event=int(m.group(2));kind=61 if event in GATES else 62
        angle=opened[kind]['angle']/2
        a,b=map(float,re.search(r'rotation=\[0,([^,]+),0,([^\]]+)\]',m[0]).groups())
        c,s=math.cos(angle),math.sin(angle)
        quat=[0,a*c+b*s,0,b*c-a*s] if kind==61 else [b*s,a*c,-a*s,b*c]
        return re.sub(r'rotation=\[[^\]]+\]', 'rotation='+str(quat),m[0])
    text=re.sub(r'(rotation=\[[^\]]+\]\nscale=\[[^\]]+\]\nevent_id=)(31[1-8])\n',rotate,text)
    for slot,owner in [(41,'accord'),(42,'dominion')]:
        text=re.sub(r'(emblem_slot='+str(slot)+r'\n[^\[]*?)neutral.ktx2',r'\g<1>'+owner+'.ktx2',text)
    (SOURCE/'zones/front-open.zone.toml').write_text(text)
    copy('environment/weir.csenv')
    copy('ui/front/upper-weir.png')
    copy('tables/zones.toml')
    with (SOURCE/'tables/zones.toml').open('a') as out:
        out.write('\n[[row]]\nid=503\nname="zone.weir.name"\nlabel="zone.weir.label"\nzone="zones/front-open.cszone"\nenvironment="environment/weir.csenv"\n')
    subprocess.run(['cs-pack','build',SOURCE,'--profile',P,'--out',STORE],check=True)
    now=datetime.now(timezone.utc)
    subprocess.run(['cs-pack','release','--out',STORE,'--realm','crescent-dev','--channel','front-study',
        '--number',str(int(now.timestamp())),'--created',now.strftime('%Y-%m-%dT%H:%M:%SZ'),
        '--package','crescent.base@0.1.0','--package','crescent.front-study@0.1.0'],check=True)

if __name__=='__main__':build()
