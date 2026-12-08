"""Capture the three Weir courts, opposing approaches and a ground-placed Crown assembly."""
from functools import cache
from pathlib import Path
import json
import math
import sys
import tomllib
import numpy as np
from PIL import Image, ImageDraw
import review_a1 as viewer
from check_budgets import glb, primitives, triangle_count
ROOT=viewer.ROOT
sys.path.insert(0,str(ROOT/'src/front'))
from front_basin import sample,PADS,COURTS,PATHS
from upper import GATES, FLAGS
DEST=Path('/tmp/cs-review/a6-front')
WORK=ROOT/'out/front-work/cameras'
KITS=['chr/lunar_human_m/hingeward/equipped/shield.cschr','chr/solar_human_m/dawn-scale/equipped/shield.cschr']
EYE=(256,238,5.8)
FOCUS=(256,261,1)
FOV=52

def position(v):
    x,z,h=v
    return [x,round(sample(x,z)+h,4),z]


def shot(name,eye,focus,size=(1000,580),fov=58,opened=False,over=False,actors=''):
    zone='front-open' if opened else 'weir'
    channel='front-study' if opened else viewer.CHANNEL
    data=f'zone="zones/{zone}.cszone"\nzone_row={503 if opened else 3}\ntime_of_day=49000\nweather={{preset=1,percent=0}}\n'
    data+=f'[viewport]\nwidth={size[0]}\nheight={size[1]}\n[camera]\nposition={position(eye)}\nlook_at={position(focus)}\n'
    data+=f'up={[0,0,-1] if over else [0,1,0]}\nvertical_fov_deg={fov}\nnear=0.08\nfar=1000\n[settle]\nframes=2\n'+actors
    spec=WORK/(name+'.toml');spec.write_text(data)
    path=DEST/(name+'.png')
    viewer.command('cs-viewer',viewer.STORE,'--unsigned','--channel',channel,'--capture',spec,'--out',path)
    return path


def overhead():
    # A high overview exceeds the game camera's fog distance. Assemble nine
    # downward stock captures on one flat map plane, with centres 170 m apart.
    canvas=Image.new('RGB',(1020,1020))
    for r,z in enumerate((86,256,426)):
        for c,x in enumerate((86,256,426)):
            # Camera looks straight down with world north (−Z) at the top.
            altitude=166
            cam=altitude-sample(x,z)
            path=shot(f'survey-{r}-{c}',(x,z,cam),(x,z,0),(460,460),67,over=True)
            im=Image.open(path)
            # 170 m at the mean 9 m sill level.
            span=round(460*170/(2*(altitude-9)*math.tan(math.radians(67/2))))
            a=(460-span)//2
            tile=im.crop((a,a,a+span,a+span)).resize((340,340),Image.Resampling.LANCZOS)
            canvas.paste(tile,(c*340,r*340))
    canvas.save(DEST/'overhead.png')
    # East and west follow the actual capture basis. Keep the coordinate transform
    # in one place so the road lines and town labels match the rendered ground.
    im=canvas.convert('RGBA');layer=Image.new('RGBA',im.size);d=ImageDraw.Draw(layer)
    def pt(x,z):return (round((x-1)*2),round((z-1)*2))
    for route in PATHS:d.line([pt(*p) for p in route],fill=(246,219,147,168),width=2)
    for name,(x,z) in [('Stillmere muster',PADS[1]),('Embercut muster',PADS[2]),*[(k.title(),v) for k,v in COURTS.items()]]:
        a,b=pt(x,z);d.ellipse((a-4,b-4,a+4,b+4),fill='#f1d99e');d.text((a,b-15),name,font=viewer.font(17),anchor='ms',fill='white',stroke_width=2,stroke_fill='#24322f')
    Image.alpha_composite(im,layer).convert('RGB').save(DEST/'routes.png')


def courts():
    panels=[]
    for name,(x,z) in COURTS.items():
        for bank,s in [('Accord',-1),('Dominion',1)]:
            a=(x+s*(65 if name=='crown' else 52),z+s,1.65)
            aim=(x,z+2,4.1)
            panels.append((name.title()+' · '+bank,shot(name+'-'+bank.lower(),a,aim)))
        eyes={'reedcut':(273,128),'crown':(254,252),'kiln':(245,369)}
        targets={'reedcut':(252,136,5),'crown':(245,237,7),'kiln':(254,386,5)}
        shot(name+'-yard',(*eyes[name],1.65),targets[name])
        shot(name+'-works',(x-49,z+45,24),(x,z,2))
    viewer.sheet(DEST/'works.png','Three fortified crossings',[(n.title(),DEST/(n+'-works.png')) for n in COURTS],3,(448,260))
    viewer.sheet(DEST/'approaches.png','The three crossings · opposing approaches',panels,2,(504,292))
    viewer.sheet(DEST/'courts.png','Inside the crossings',[(n.title(),DEST/(n+'-yard.png')) for n in COURTS],3,(448,260))
    views=[]
    for k,(x,z,yaw) in GATES.items():
        direction=1 if yaw==90 else -1
        for opened in (False,True):
            label={312:'Crown west',314:'Crown east',316:'Reedcut',318:'Kiln'}[k]
            state='open' if opened else 'closed'
            views.append((label+' · '+state,shot(f'gate-{k}-{state}',(x-15*direction,z-3*direction,2.35),
                         (x,z-5*direction,1.8),opened=opened)))
    viewer.sheet(DEST/'gates.png','Weir gates · closed and open stops',views,2,(456,264))
    standards()
    panels=[]
    for nation,(x,z) in PADS.items():
        for sign in (-1,1):
            label=('Stillmere' if nation==1 else 'Embercut')+' · '+('north' if sign<0 else 'south')
            panels.append((label,shot(f'muster-{nation}-{sign}',(x,z,1.65),(x,z+sign*35,2))))
    viewer.sheet(DEST/'musters.png','From the two arrival pads',panels,2,(460,266))


def standards():
    panels=[]
    for (slot,x,z,h,w,height,yaw),title in zip(FLAGS,('Crown · Accord','Reedcut · Dominion','Kiln · neutral')):
        angle=math.radians(yaw)
        cx=x+w/2*math.cos(angle)
        cz=z-w/2*math.sin(angle)
        panels.append((title,shot('flag-'+str(slot),(cx+math.sin(angle)*12,cz+math.cos(angle)*12,h+1.3),
                                   (cx,cz,h+height/2),fov=36,opened=True)))
    viewer.sheet(DEST/'standards.png','Standards above the crossings',panels,3,(394,229))


def embercut():
    from review_homelands import SHOTS, terrain_sampler
    from review_chalkbank import render_scene
    _,eye,focus=SHOTS['embercut'][2]
    road=render_scene('market-road',(*eye,1.65),focus,zone='embercut',row=10,work=WORK,dest=DEST,
                      height=terrain_sampler('embercut'),hour=49700)
    job=('vessa',WORK,'npc/tilewright/resident.cschr','idle',4,12,(0,1,0),4.7,3,(430,480))
    if viewer.capture(job):raise ValueError('Vessa outside the frame')
    viewer.sheet(DEST/'embercut.png','Embercut Court', [('Middle-terrace market road',road),('Vessa Tal',WORK/'vessa.png')],
                 2,(560,340))


@cache
def kit_data(asset):
    desc=tomllib.loads((ROOT/'package'/asset).read_text())
    skel=glb(desc['skeleton'])
    # Original Crescent rigs use translation-only bind transforms.
    nodes=skel['nodes'];points=[]
    def visit(i,origin):
        n=nodes[i];pos=origin+np.array(n.get('translation',[0,0,0]))
        assert 'matrix' not in n and n.get('scale',[1,1,1])==[1,1,1] and n.get('rotation',[0,0,0,1])==[0,0,0,1]
        points.append(pos)
        for c in n.get('children',[]):visit(c,pos)
    for r in skel['scenes'][0]['nodes']:visit(r,np.zeros(3))
    extent=np.ptp(points,axis=0)
    radius=np.linalg.norm(extent+.5*(extent<.5))/2
    counts=np.zeros((4,2),int)
    for part in desc['parts'].values():
        model=glb(part)
        for node in model['nodes']:
            if 'mesh' in node:
                lod=int(node['name'][-1]);parts=primitives(model,node['mesh'])
                counts[lod]+=[sum(triangle_count(model,p) for p in parts),len(parts)]
    for plug in desc.get('plugs',{}).values():
        desc_plug=tomllib.loads((ROOT/'package'/plug).read_text())
        model=glb(desc_plug['mesh'])
        from check_budgets import render_primitives
        parts=render_primitives(model);counts+=[sum(triangle_count(model,p) for p in parts),len(parts)]
    clips=tomllib.loads((ROOT/'package'/desc['clips']).read_text())['clip']
    return desc['lod']['thresholds'][0],radius,counts,{r['name']:r for r in clips}


def crowd():
    walk=np.asarray(Image.open(ROOT/'src/zones/weir-walk.png'))
    reports=[];panels=[]
    for side in (0,16,32,64):
        actors=[];lods=[0]*4;tris=draws=culled=0
        for team,asset in enumerate(KITS):
            limits,radius,budget,clips=kit_data(asset)
            for i in range(side):
                # Fill the entire assembly rectangle at each density.
                j=i*64//side
                x=256+(-1 if team==0 else 1)*(1.8+(j%8)*1.05)
                z=255+(j//8)*1.55+.18*(j%2)
                assert walk[int(z),int(x)],(x,z)
                xyz=position((x,z,0))
                clip=clips[('attack_shield','guard_shield','stance_idle','run_shield')[i%4]]
                frame=clip['start']+(3*i+team*4)%(clip['end']-clip['start'])
                actors.append(f'[[scene.objects]]\nasset="{asset}"\nposition={xyz}\nheading={1.45 if team==0 else -1.49}\nclip="{clip["name"]}"\nframe={frame}\n')
                val=math.radians(FOV)*math.dist(position(EYE),xyz)/radius
                lod=next((i for i,n in enumerate(limits) if val<n),None)
                if lod is None:culled+=1
                else:
                    lods[lod]+=1;t,d=budget[lod];tris+=int(t);draws+=int(d)
        reports.append(dict(per_nation=side,projected_lods=lods,out_of_range=culled,actor_triangles=tris,actor_primitives=draws))
        png=shot('crown-'+str(side*2),EYE,FOCUS,(1920,1080),FOV,actors=''.join(actors))
        panels.append((f'{side} per nation' if side else 'Empty court',png))
    viewer.sheet(DEST/'convergence.png','Crown Gauge · fixed-camera assembly',panels,2,(576,324))
    (DEST/'projections.json').write_text(json.dumps(reports,indent=2)+'\n')


if __name__=='__main__':
    viewer.STORE=ROOT/'out';viewer.CHANNEL=sys.argv[1]
    for folder in (WORK,DEST):folder.mkdir(parents=True,exist_ok=True)
    overhead();courts();crowd();embercut()
    (DEST/'REVIEW.md').write_text(
        "# Upper Weir and Embercut\n\n"
        "routes.png traces the two banks across the overhead survey. works.png and courts.png identify the three works. "
        "approaches.png shows each opposing road at 1.65 m, musters.png both exits from both pads. "
        "gates.png compares the four gate stops. standards.png shows three example owners. "
        "embercut.png shows the dressed market and Vessa Tal.\n\n"
        "convergence.png compares the four fixed Crown formations. crown-0/32/64/128.png are the 1080p originals. "
        "projections.json counts source geometry for the actors. The bench folder contains stock fly-through timings and "
        "viewer settings.\n"
    )
