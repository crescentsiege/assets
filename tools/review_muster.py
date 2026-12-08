"""Reproduce the two 13:36 views, with the baked-shadow multiplier forced to zero."""
from datetime import datetime, timezone
from pathlib import Path
import json
import struct
import shutil
import tomllib
import re
import subprocess

import numpy as np
from PIL import Image
import review_front as front
import review_a1 as viewer

DEST = Path('/tmp/cs-review/a6-rewards')
WORK = front.ROOT/'out/rewards/muster'
P = viewer.PACKAGE


def controls():
    source = WORK/'source'
    for d in ('environment','zones','terrain','tables'):
        (source/d).mkdir(parents=True, exist_ok=True)
    (source/'package.toml').write_text('name="crescent.muster-study"\nversion="0.1.0"\ndepends={"crescent.base"="=0.1.0"}\n')
    recipe = (P/'terrain/weir.terrain.toml').read_text()
    data = tomllib.loads(recipe)
    (source/"terrain/weir.terrain.toml").write_text(recipe)
    for key in (data['height']['image'], data['tile_image'], data['colour_map']['image']):
        (source/key).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(P/key,source/key)
    # Use an opaque test texture so the zero darkness setting explicitly disables its effect.
    Image.new('RGBA',(512,512),(0,0,0,255)).save(source/'terrain/test-shadow.png')
    (source/'terrain/shadows-off.terrain.toml').write_text(recipe +
        '\n[light_map]\nimage="terrain/test-shadow.png"\ntexels_per_cell=2\nused_texels=1\ndarkness=0\n')
    zone = (P/'zones/weir.zone.toml').read_text()
    (source/'zones/shadow-test.zone.toml').write_text(zone.replace('terrain/weir.csterrain','terrain/shadows-off.csterrain'))
    (source/'zones/weir.zone.toml').write_text(zone)
    env = (P/'environment/reach.csenv').read_text()
    env = re.sub(r'(light_\w+ = \{ diffuse = )"[^"]+"(, ambient = )"[^"]+"',r'\1"#000000FF"\2"#000000FF"',env)
    env = re.sub(r'(kind = "light_\w+"\nduration = \d+\ncolour = )"[^"]+"(\nambient = )"[^"]+"',r'\1"#000000FF"\2"#000000FF"',env)
    (source/'environment/ambient-study.csenv').write_text(env+'\n[lights]\nambient="#FFFFFFFF"\n')
    shutil.copyfile(P/'environment/weir.csenv',source/'environment/weir.csenv')
    table = (P/'tables/zones.toml').read_text()
    for row,env in [(501,'reach'),(502,'ambient-study')]:
        table += f'\n[[row]]\nid={row}\nname="zone.weir.name"\nlabel="zone.weir.label"\nzone="zones/shadow-test.cszone"\nenvironment="environment/{env}.csenv"\n'
    (source/'tables/zones.toml').write_text(table)
    # The packer validates source geometry for static collision against the zone.
    for obj in {o['shape'] for o in tomllib.loads(zone)['objects']}:
        (source/obj).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(P/obj,source/obj)
    subprocess.run(['cs-pack','build',source,'--profile',P,'--out',viewer.STORE],check=True)
    now=datetime.now(timezone.utc)
    subprocess.run(['cs-pack','release','--out',viewer.STORE,'--realm','crescent-dev','--channel','muster-study',
        '--number',str(int(now.timestamp())),'--created',now.strftime('%Y-%m-%dT%H:%M:%SZ'),
        '--package','crescent.base@0.1.0','--package','crescent.muster-study@0.1.0'],check=True)


def frames():
    front.DEST=DEST
    viewer.CHANNEL='muster-study'
    DEST.mkdir(parents=True,exist_ok=True)
    panels=[]
    for town,column,x in [('Stillmere',0,86),('Embercut',2,426)]:
        new=front.shot(town+'-corrected',(x,256,166-front.sample(x,256)),(x,256,0),(460,460),67,over=True)
        camera=(front.WORK/(town+'-corrected.toml')).read_text()
        for label,row,channel in [('Released',3,'review-a6-contest'),('Shadows off',501,'muster-study'),
                                  ('Ambient only',502,'muster-study'),('Corrected',3,'muster-study')]:
            spec=WORK/'camera.toml'
            if row!=3:
                spec.write_text(camera.replace('zones/weir.cszone','zones/shadow-test.cszone').replace('zone_row=3',f'zone_row={row}'))
            else:spec.write_text(camera)
            dest=DEST/(town+'-'+label.lower().replace(' ','-')+'.png')
            if dest!=new:viewer.command('cs-viewer',viewer.STORE,'--channel',channel,'--unsigned','--capture',spec,'--out',dest)
            panels.append((town+' · '+label,dest))
    viewer.sheet(DEST/'muster-1336.png','Weir arrival banks · 13:36:40',panels,4,(345,345))


def terrain_audit():
    """Decode the release height section and rebuild TER-030 on its checkerboard."""
    def blob(digest):
        return subprocess.check_output(['zstd','-dc',viewer.STORE/'blobs'/digest[:2]/digest])
    manifest=(viewer.STORE/'packages/crescent.base/0.1.0.manifest').read_text().strip()
    asset=next(r for r in json.loads(blob(manifest))['assets'] if r['id']=='terrain/weir.csterrain')
    data=blob(asset['hash'])
    count,=struct.unpack_from('<I',data,8)
    sections={}
    for index in range(count):
        tag,offset,size=struct.unpack_from('<4sII',data,12+12*index)
        sections[tag.decode()]=data[offset:offset+size]
    assert 'NRML' not in sections and 'LMAP' not in sections
    h=np.frombuffer(sections['HGHT'],'<f4').reshape(257,257)
    z,x=np.indices(h.shape)
    points=np.stack((2*x,h,2*z),axis=-1)
    normal=np.zeros_like(points)
    corners=[(0,0),(0,1),(1,0),(1,1)]
    for parity,triangles in [(0,[(0,2,3),(0,3,1)]),(1,[(0,2,1),(3,1,2)])]:
        cells=(x[:-1,:-1]+z[:-1,:-1])%2==parity
        for tri in triangles:
            slices=[np.s_[j:j+256,i:i+256] for j,i in (corners[t] for t in tri)]
            a,b,c=(points[s] for s in slices)
            unit=np.cross(b-a,c-a)
            unit/=np.linalg.norm(unit,axis=-1)[...,None]
            for s in slices:normal[s]+=unit*cells[...,None]
    normal/=np.linalg.norm(normal,axis=-1)[...,None]
    report=[f"terrain {asset['hash']}",'Sections '+', '.join(sections)]
    for town,(left,right),roi in [('Stillmere',(66,128),(282,144,300,166)),
                                  ('Embercut',(384,446),(249,155,265,322))]:
        normals=normal[98:159,left//2:right//2+1]
        assert normals[...,1].min()>0 and np.allclose(np.linalg.norm(normals,axis=-1),1)
        rgb=[np.asarray(Image.open(DEST/(town+'-'+state+'.png')).convert('RGB'))
             for state in ('released','shadows-off','corrected')]
        # Other approved geometry may change outside the bank on later releases.
        l,t,r,b=roi
        assert np.array_equal(rgb[0][t:b,l:r],rgb[1][t:b,l:r])
        median=[float(np.median(Image.fromarray(im).convert('L').crop(roi))) for im in rgb]
        assert median[2]>median[0]+40
        report.append(f'{town}: minimum normal Y {normals[...,1].min():.4f}, ROI {roi}, '
                      f'median luminance released / shadows off / corrected {median}.')
    far=np.array(Image.open(P/'terrain/data/weir/far.png'))
    report.append(f'Far colour RGB minima {far.min(axis=(0,1)).tolist()}')
    (DEST/'terrain-audit.txt').write_text('\n'.join(report)+'\n')


if __name__=='__main__':
    controls()
    frames()
    terrain_audit()
