"""Rehearse the upper Weir's staged content contracts without a live realm."""
from PIL import Image
from check_charter import ROOT,read,rows

M12='src/profile/m12/'


def control(root,path):
    for name in path.split('/'):
        root,=[c for c in root['children'] if c['id']==name]
    return root


def maps(monuments,wkc):
    pages=rows('world_map_pages')
    assert sum(p['kind']=='world' for p in pages.values())==1
    registry=read('src/ui/windows.toml')
    for layer in wkc['war_map']:
        root=read('package/'+registry[layer['window']]['layout'])['root']
        assert layer['zones']==[3] and control(root,layer['toggle'])['kind']=='button'
        if 'page' in layer:
            page=pages[layer['page']]
            assert page['zones']==[3] and page['world']==[0,0,512,512]
            assert control(root,page['area'])['kind']=='area'
        group=control(root,layer['group'])
        if layer['window']=='minimap':
            full=control(root,layer['full_view'])
            assert full['kind']=='image' and full['rect']==group['rect']
            assert full['hidden'] and layer['full_view'] in layer['show']
            assert full['texture']==rows('zones')[3]['minimap'] and full['uv']==[0,0,1024,1024]
        for row in monuments:
            mark=control(group,layer['area'].format(n=row['index']))
            width=group['rect'][2]-group['rect'][0]
            assert all(abs(a-b*width/512)<=1 for a,b in zip(mark['rect'],row['area']))
        for path in layer['show']:control(root,path)
        for key in ['totals','scores']:
            assert set(layer[key])=={'1','2'}
            for path in layer[key].values():assert control(root,path)['kind']=='text'
        assert {p['owner'] for p in layer['pictures']}=={0,1,2}
        for pic in layer['pictures']:
            with Image.open((ROOT/'package'/pic['texture']).with_suffix('.png')) as im:
                l,t,r,b=pic['uv']
                assert 0<=l<r<=im.width and 0<=t<b<=im.height and im.crop((l,t,r,b)).getbbox()
    flags={(r['war'],r['index']):r['slot'] for r in wkc['objective_flags']}
    assert flags=={(1,0):41,(1,5):42,(1,6):43,(2,0):41} and wkc['siege']['flag_slot']==44
    strings=read('package/strings/en/weir.toml')
    assert '{objective}' in strings[wkc['objective_own']] and '{objective}' in strings[wkc['objective_other']]


def contest(nation,monuments,cases):
    assert nation['victory']==['hold','score'] and nation['hold_points']==18 and nation['max_minutes']==25
    hostility=rows('hostility')[nation['hostility']]
    assert hostility['players']==hostility['npcs']=='other_nation'
    values={m['index']:m['points'] for m in monuments}
    assert values=={0:6,5:6,6:6}
    for case in cases:
        owners={m['index']:m.get('nation',0) for m in monuments}
        assert not any(owners.values())
        winner=0
        for i,((index,owner),expected) in enumerate(zip(case['captures'],case['scores'],strict=True),1):
            assert not winner
            assert owners[index]!=owner and owner in nation['nations']
            owners[index]=owner
            score=[sum(values[k] for k in owners if owners[k]==team) for team in nation['nations']]
            assert score==expected
            if score[owner-1]>=nation['hold_points']:winner=owner
            if i==case.get('late_entry_after'):
                assert [owners[k] for k in (0,5,6)]==case['late_entry_owners']
        if winner:reason='hold'
        elif score[0]!=score[1]:
            winner=nation['nations'][score.index(max(score))]
            reason='score'
        else:reason='draw'
        assert (winner,reason)==(case['winner'],case['decided_by'])
        print(f"{case['name']}: {score[0]} / {score[1]}, {reason}, winner {winner}.")


def siege(war,castle,objective,case):
    assert war['id']==castle['war']==objective['war']
    assert (war['max_minutes'],objective['index'],objective['points'])==(35,castle['objective'],0)
    hostility=rows('hostility')[war['hostility']]
    assert (hostility['players'],hostility['npcs'])==('not_alliance','all')
    assert castle['fee']==80 and castle['challengers']==4
    applicants=list(zip(case['applicants'],case['ranks'],strict=True))
    ranked=sorted(applicants,key=lambda p:p[1] or float('inf'))
    chosen=[clan for clan,_ in ranked[:castle['challengers']]]
    refunded=[clan for clan,_ in ranked[castle['challengers']:]]
    assert chosen==case['selected'] and refunded==case['refunded']
    allowed=set(chosen+case['defending_alliance'])
    assert case['previous_owner'] in allowed and allowed.isdisjoint(refunded+[999])
    # A missing holder leaves the stored owner in place. Reconnect snapshots
    # include each current clan holder and the independent national standard.
    holder=0
    assert (holder or case['previous_owner'])==case['previous_owner']
    for clan,expected in zip(case['capture_clans'],case['holders'],strict=True):
        if clan:
            assert clan in allowed
            holder=clan
        assert holder==expected
    assert holder==case['winner']
    print(f"Double Sill: admitted {chosen} and defenders; refunded {refunded}; next owner {holder}; empty siege retains owner.")


def check():
    wars=read(M12+'war.toml');war={w['id']:w for w in wars['war']}
    calendar=read('src/server/war.example.toml')['war']
    schedule,=[r for r in calendar['schedule'] if r['war']==1]
    assert (schedule['weekdays'],schedule['start'],schedule['end'])==([2,4],'19:00','19:30')
    times=calendar['siege']['1']
    assert [(times[k]['day'],times[k]['time']) for k in ('register_from','register_until','start')]==[(3,'08:00'),(5,'18:00'),(6,'19:00')]
    assert 4 not in war[1]['zones']+war[2]['zones'] and 8 not in war[1]['zones']+war[2]['zones']
    objectives=rows('war_objectives').values()
    zone=read('src/zones/weir.cszsrv')
    placed={o['event_id']:o for o in read('package/zones/weir.zone.toml')['objects'] if 'event_id' in o}
    templates=rows('npc_templates'); combat=rows('npc_combat')
    for wid in (1,2):
        active=[s for s in zone['spawn'] if s.get('war')==wid]
        links=[s.get('zone_object',templates[s['template']].get('zone_object')) for s in active]
        assert len(links)==len(set(links))
        for o in (o for o in objectives if o['war']==wid):
            if o['kind']=='monument':
                spawn,=[s for s in active if s.get('objective')==o['link']]
                t=templates[spawn['template']]
                x,_,z=spawn['position'];a,b,c,d=o['area']
                assert a<x<c and b<z<d and t['zone_object'] in placed
                assert o['on_destroy']=='capture' and spawn['respawn']==30 and combat[t['id']]['hp_max']==340
            else:
                assert o['link'] in links and placed[o['link']]['flags']['movable'] and o['points']==0
        assert {s['object'] for s in zone['switch']}=={o['link'] for o in objectives if o['war']==wid and o['kind']=='lever'}
        assert {s['gate'] for s in zone['switch']}=={o['link'] for o in objectives if o['war']==wid and o['kind']=='gate'}
    monuments=[o for o in objectives if o['kind']=='monument' and o['war']==1]
    maps(monuments,read('package/profile/wkc.toml')['wkc'])
    case=read(M12+'front-session.toml')
    contest(war[1],monuments,case['contest'])
    crown,=[o for o in objectives if o['kind']=='monument' and o['war']==2]
    siege(war[2],wars['castle'][0],crown,case['siege'])

if __name__=='__main__':check()
