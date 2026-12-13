"""Check the authored audio bindings and rehearse the entry/change sequence in WKC-025."""
import wave
from check_charter import ROOT, read, rows
from check_budgets import sampler_loop

P = ROOT/'package'
SCORE = 'music/front/the-divided-measure'
MUSTER = 'sound/ambience/front/across-the-muster'
CUT = 'sound/ambience/front/chain-in-the-cut'
SIGNALS = ['sound/front/'+s for s in ('accord-bells','dominion-bronze','clan-seal')]
SECONDS = {SCORE:104, MUSTER:28, CUT:30, **dict(zip(SIGNALS,(1.58,1.73,1.17)))}


def field_audio():
    for name,seconds in SECONDS.items():
        p=P/(name+'.wav')
        with wave.open(str(p)) as wav:
            n=wav.getnframes()
            assert (wav.getframerate(),wav.getnchannels(),n)==(48000,1 if name in SIGNALS else 2,round(seconds*48000))
        assert sampler_loop(p)==(None if name in SIGNALS else (0,n))
    sounds={r['id']:r for r in read('package/tables/sound.toml')['row']}
    for i,name in enumerate(SIGNALS+[SCORE],1301):
        assert sounds[i]['asset']==name+'.opus' and sounds[i]['kind']==('music' if name==SCORE else 'ui')
    zone=next(z for z in read('package/tables/zones.toml')['row'] if z['id']==3)
    assert zone['music_battle']==rows('zones')[3]['music_battle']==[1304]
    for town in ('stillmere', 'embercut', 'weir'):
        terrain = read(f'package/terrain/{town}.terrain.toml')
        side = (terrain['samples_per_side'] - 1) * terrain['cell_size']
        data=read('package/zones/'+town+'.zone.toml')
        areas=data['sound_areas']
        for a in areas:
            assert all(0<=p<q<=side for p,q in zip(a['min'],a['max']))
        xs=sorted({0,side,*[a[k][0] for a in areas for k in ('min','max')]})
        zs=sorted({0,side,*[a[k][1] for a in areas for k in ('min','max')]})
        for x in xs[:-1]:
            for z in zs[:-1]:
                area,=(a for a in areas if a['min'][0]<=x<a['max'][0] and a['min'][1]<=z<a['max'][1])
                tracks=data['sound_sets'][area['set']]
                loops=[s['sound'] for s in tracks['loops'] if s.get('sound')]
                assert all((P/s).with_suffix('.wav').is_file() for s in loops)
                if town=='weir':
                    assert tracks['music']=='music/weir/weight-of-the-gates.opus'
                    assert loops[0]==(CUT if z>=318 else MUSTER)+'.opus'
                    assert ('sound/ambience/weir/underflow.opus' in loops)==(218<=z<318)
                else:
                    bx,bz=(114,109) if town=='stillmere' else (107,94)
                    assert loops[0]==('sound/ambience/reach/lake-margin.opus' if town=='stillmere' else 'sound/ambience/sedge/sedge-wind.opus')
                    assert ('sound/ambience/chalkbank/kiln-draught.opus' in loops)==(bx-9<=x<bx+9 and bz-8<=z<bz+8)


def owner_drill():
    wkc=read('src/profile/m12/wkc.toml')['wkc']
    reports=[]
    for war,arrival,changes,expected in [
        (1,{0:1,5:2,6:0},[(0,1),(6,1),(6,1),(5,1),(0,2),(0,2)],[1301,1301,1302]),
        (2,{0:2},[(0,2),(0,1),(0,1),(0,2)],[1303,1303])]:
        flags={r['index']:r for r in wkc['objective_flags'] if r['war']==war}
        def texture(index,owner):
            row=flags[index]
            return next((r['texture'] for r in row['textures'] if r['owner']==owner),None)
        owners=arrival.copy()
        slots={flags[i]['slot']:texture(i,n) for i,n in arrival.items()}
        assert all(slots[flags[i]['slot']]==f'environment/standards/{("neutral","accord","dominion")[n]}.ktx2' for i,n in arrival.items())
        assert wkc['siege']['flag_slot'] not in slots
        cues=[]
        reports.append(f'War {war} entry: {slots}, zero cues')
        for i,n in changes:
            if owners[i]==n:continue
            owners[i]=n
            slots[flags[i]['slot']]=texture(i,n)
            hit=next((r for r in wkc['objective_sound'] if r['war'] in (0,war) and r['owner']==n),None)
            if hit:cues.append(hit['sound'])
        assert cues==expected and wkc['siege']['flag_slot'] not in slots
        reports.append(f'War {war} changes: {cues}; repeat deltas silent.')
    return reports


def capacity_drill():
    for war in read('src/profile/m12/war.toml')['war'][:2]:
        assert war['cap']==64 and war['arrival_protect']==8
        # Each nation owns a separate pool. Player zero is dead but present.
        for nation in war['nations']:
            occupied={nation*1000+i for i in range(63)}
            inbound=set()
            def admit(player):
                if player in occupied or player in inbound:
                    return True
                if len(occupied | inbound)>=war['cap']:
                    return False
                inbound.add(player)
                return True
            first,second=nation*1000+63,nation*1000+64
            assert admit(first) and not admit(second)
            assert len(occupied)==63 and len(inbound)==1
            inbound.remove(first)
            assert admit(second)
            inbound.remove(second)
            occupied.add(second)
            assert not admit(first) and admit(nation*1000)
            assert len(occupied)==64 and not inbound



if __name__=='__main__':
    field_audio()
    capacity_drill()
    print('\n'.join(owner_drill()))
