"""Synthesize original Bellwater foley, creature voices and interface cues at 48 kHz."""
import hashlib,sys,wave
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
RATE=48000
TAU=2*np.pi
PEOPLE=("merchant","guard","smith","healer","quest-giver","banker")
ANIMALS=("reed-skipper","waxwing-moth","bramble-vixen","slateback-boar","bellcap-crawler","scree-ram","hollow-warden","pool-drake")
SKILLS=("gate-step","rim-strike","slipthorn","reedshot","glasswake","cinder-ring","hearth-mend","quiet-ward")
def variants(names):return [n+"-"+v for n in names for v in ("a","b")]
GROUPS={"movement":variants(["grass-step","road-step","mud-step","stone-step","boot-contact","cloth","leather","mail"]),
        "combat":[*variants([a+"-"+b for a in ("sword","knife","mace") for b in ("swing","impact")]+["shield-block","arrow-impact","player-hit","player-death"]),
                  "bow-draw","bow-release","player-breath","blow"],
        "spells":[s+"-"+stage for s in SKILLS for stage in ("cast","resolve")],
        "wildlife":[s+"-"+stage for s in ANIMALS for stage in ("call","attack","hit","death","special")],
        "residents":[s+"-"+stage for s in PEOPLE for stage in ("greet","service")],
        "interface":["pickup","drop","equip","coin","quest-accepted","quest-completed","level-up","door","hover","click","error","inventory-drag","chat-notification","repair","logo","bird-call"]}
BASE_ID={"movement":301,"combat":341,"spells":401,"wildlife":451,"residents":521,"interface":551}
def noise(t,rng,low,high):
    # Band shape has smooth shoulders; no hard filter edges around a transient.
    f=np.fft.rfftfreq(len(t),1/RATE)
    mag=np.exp(-.5*(f/high)**4)*(1-np.exp(-.5*(f/max(1,low))**2))
    a=np.fft.irfft(np.fft.rfft(rng.normal(size=len(t)))*mag,n=len(t))
    return a/max(.0001,np.std(a))
def pulse(t,at,decay,rise=.005):
    local=np.maximum(0,t-at)
    return (1-np.exp(-local/rise))*np.exp(-local/decay)
def ring(t,at,hz,decay,ratios=(1,2.47,4.12)):
    q=np.maximum(0,t-at)
    return sum(np.sin(TAU*q*hz*r)*pulse(t,at,decay/(1+j*.28),.002)/(1+j*1.7) for j,r in enumerate(ratios))
def chirp(t,lo,hi,span):
    phase=TAU*np.cumsum(lo+(hi-lo)*np.minimum(t/span,1))/RATE
    return np.sin(phase)
def voice(t,hz,bends,formants):
    f=hz*np.interp(t/t[-1],np.linspace(0,1,len(bends)),bends)*(1+.018*np.sin(TAU*6*t))
    phase=TAU*np.cumsum(f)/RATE
    y=np.zeros_like(t)
    for j in range(1,min(65,int(9000/hz))+1):
        gain=.16/j+sum(np.exp(-.5*((j*f-band)/(band*.16+35))**2)*level for band,level in formants)/np.sqrt(j)
        y+=np.sin(phase*j)*gain
    return y
def movement(name,rng):
    k=name[:-2];metal=k=="mail";duration=.39 if metal else .33
    t=np.arange(round(duration*RATE))/RATE
    pitch=rng.uniform(.90,1.09)
    if k in ("cloth","leather","mail"):
        bodies={"cloth":(660,3900,.08),"leather":(260,2100,.074),"mail":(1400,5400,.026)}
        lo,hi,d=bodies[k];y=noise(t,rng,lo,hi)*(.33*pulse(t,.01,d)+.19*pulse(t,.082,d))
        if k=="leather":y+=.14*chirp(t,490,230,.16)*pulse(t,.041,.044)
        if metal:
            for j in range(6):y+=.22*ring(t,rng.uniform(.01,.14),rng.uniform(1050,2100),rng.uniform(.023,.061))
    else:
        params={"grass-step":(420,5400,.05,.054),"road-step":(230,3200,.036,.087),"stone-step":(750,4600,.018,.061),
                "mud-step":(110,1300,.094,.104),"boot-contact":(170,2650,.034,.072)}
        lo,hi,d,roll=params[k]
        y=.63*chirp(t,154*pitch,48*pitch,.089)*pulse(t,.004,.033)
        y+=noise(t,rng,lo,hi)*(.41*pulse(t,.008,d)+.24*pulse(t,roll,d*.72))
        if k=="mud-step":y+=.36*chirp(t,135,508,.22)*pulse(t,.121,.042)
        if k=="grass-step" or k=="road-step":
            for i in range(9):y+=.075*ring(t,rng.uniform(.012,.15),rng.uniform(960,3200),.004)
        if k=="stone-step":y+=.18*ring(t,.025,691*pitch,.054,(1,1.51,2.13))
    return y
def combat(name,rng):
    k=name.removesuffix("-a").removesuffix("-b")
    duration=1.25 if k in {"player-death","player-breath"} else .62 if k in {"mace-impact","shield-block","bow-draw"} else .39
    t=np.arange(round(RATE*duration))/RATE;shift=rng.uniform(.92,1.08)
    if k.endswith("swing") or k=="bow-draw":
        att={"knife-swing":.039,"sword-swing":.079,"mace-swing":.109,"bow-draw":.27}[k]
        y=.52*noise(t,rng,310,4700)*np.exp(-((t-att*1.6)/att)**2)
        y+=.44*noise(t,rng,110,1060)*np.exp(-((t-att*2)/att)**2)
        if k=="bow-draw":y+=.11*chirp(t,260,740,.49)*np.sin(19*t)**2*np.sin(np.pi*t/duration)**2
    elif k=="bow-release":
        y=.50*ring(t,.008,168*shift,.065,(1,2,3,4,7))+.36*noise(t,rng,720,6100)*pulse(t,.002,.016)
    elif k.startswith("player-"):
        dying=k=="player-death";breath=k=="player-breath"
        y=voice(t,(103 if dying else 136)*shift,[1.04,1.3,.89,.64],[(610,.8),(1290,.65),(2360,.24)])*pulse(t,.02,.22 if dying else .082)
        air=noise(t,rng,290,1850)*(.20*pulse(t,.09,.23)+.11*pulse(t,.51,.16))
        y=air if breath else y+air*.59
    else:
        hz,decay={"sword-impact":(660,.13),"knife-impact":(1090,.083),"mace-impact":(168,.17),"shield-block":(315,.19),"arrow-impact":(262,.073),"blow":(112,.055)}[k]
        y=.70*ring(t,.006,hz*shift,decay,(1,1.45,2.84,4.16))+.58*noise(t,rng,160,4300)*pulse(t,.003,.028)
        y+=.38*chirp(t,148,49,.11)*pulse(t,.008,.048)
    return y
def spells(name,rng):
    skill,stage=name.rsplit("-",1);idx=SKILLS.index(skill)
    dur=(.62,.81,.49,.66,1.08,.93,1.28,1.42)[idx]*(.72 if stage=="cast" else 1)
    t=np.arange(round(RATE*dur))/RATE;cast=stage=="cast";u=t/dur
    hz=(277,211,443,519,712,183,348,305)[idx]
    y=np.zeros_like(t)
    rationals=[(1,1.5,2.25),(1,1.42,2.82),(1,1.88,2.5),(1,1.5,2.83),(1,1.667,2.65,3.33),(1,1.2,1.88),(1,1.25,1.5,2),(1,1.5,1.875,2.25)][idx]
    for j,r in enumerate(rationals):
        at=.018+j*dur*(.13 if cast else .072)
        y+=ring(t,at,hz*r,dur*(.145 if cast else .24),(1,2.02,3.84))/(1+.22*j)
    air=noise(t,rng,450 if idx!=5 else 120,4900)
    if idx in (1,2,3,5):
        y+=air*(.59 if idx==5 else .33)*np.sin(np.pi*u)**2*(.7+.3*np.cos((17+idx*4)*u))
    if idx==5:
        for j in range(9):y+=noise(t,rng,1200,7000)*pulse(t,rng.uniform(.02,dur*.72),.008)*.26
    if cast:y+=.16*chirp(t,hz*.58,hz*1.73,dur)*np.sin(np.pi*u)**2
    return y
def animal(name,rng):
    species,act=name.rsplit("-",1);i=ANIMALS.index(species)
    duration={"call":.91,"attack":.51,"hit":.32,"death":1.37,"special":1.13}[act]*(.78+.055*i)
    t=np.arange(round(RATE*duration))/RATE;u=t/duration
    env=np.sin(np.pi*u)**(.74 if act=="death" else 1.5)
    hz=[112,198,296,78,189,121,53,74][i]*({"attack":1.16,"hit":1.39,"death":.77}.get(act,1))
    bends={"call":[.85,1.12,1.04,.91],"attack":[.65,1.56,1.07,.62],"hit":[1.41,1.32,.74,.85],"death":[1.12,.89,.65,.48],"special":[.69,1.47,.98,1.38,.75]}[act]
    if i==1:
        y=noise(t,rng,560,3400)*(.16+.65*(.5+.5*np.sin(TAU*(35+11*u)*t))**4)
        y+=.25*chirp(t,hz*1.45,hz*.93,duration)
    elif i==4:
        y=np.zeros_like(t)
        for j in range({"call":5,"attack":3,"hit":2,"death":8,"special":9}[act]):
            at=.015+j*duration/11.3
            y+=ring(t,at,1000*(1-.044*j),.026,(1,1.77,2.31))+.50*noise(t,rng,570,5400)*pulse(t,at,.014)
    elif i==6:
        y=.58*noise(t,rng,80,1100)*(.30+.7*np.sin(np.pi*u*2.6)**4)
        for j in range(5):y+=ring(t,duration*(.06+j*.12),hz*(1+.31*j),.17,(1,1.48,3.17))
    else:
        bands=[(490,1220),(500,1600),(980,2150),(326,950),(700,1330),(660,1310),(200,530),(355,801)][i]
        y=voice(t,hz,bends,[(bands[0],1),(bands[1],.62),(bands[1]*1.72,.23)])
        if i==0:y*=.24+.76*(.5+.5*np.sin(TAU*19*t))**2
        if i==3 or i==7:y*=.61+.39*np.sin(TAU*(24 if i==7 else 31)*t)
        y+=noise(t,rng,280,2200)*(.21 if i!=7 else .53)
    if act=="special":
        y+=.30*noise(t,rng,240,3600)*np.exp(-((u-.69)/.14)**2)
    return y*env
def resident(name,rng):
    role,action=name.rsplit("-",1);i=PEOPLE.index(role)
    duration=.98 if action=="greet" else .75
    t=np.arange(round(RATE*duration))/RATE
    if action=="greet":
        hz=[173,119,104,164,146,128][i]
        sig=voice(t,hz,[.96,1.18,1.07,.99,.83],[(540+i*21,.8),(1580-i*55,.65),(2430,.24)])
        phrase=.74*pulse(t,.045,.135,.032)+pulse(t,.22+.022*i,.18,.043)+.45*pulse(t,.53,.106,.029)
        return sig*phrase+.10*noise(t,rng,950,3100)*pulse(t,.006,.082)
    if role in {"merchant","healer","quest-giver"}:
        lo,hi=[(320,3100),(580,4300),(1100,5600)][("merchant","healer","quest-giver").index(role)]
        return noise(t,rng,lo,hi)*(.59*pulse(t,.027,.09,.025)+.46*pulse(t,.27,.105,.032))+.19*ring(t,.33,244,.035)
    hz=[375,430,688][("guard","smith","banker").index(role)]
    return ring(t,.015,hz,.12)+.65*ring(t,.24,hz*(1.52 if role=="banker" else .985),.16)+.27*noise(t,rng,710,5090)*pulse(t,.018,.035)
def interface(name,rng):
    motifs={"pickup":(527,784),"drop":(396,220),"equip":(331,496),"coin":(1321,1759),"quest-accepted":(370,494,587),"quest-completed":(392,494,659,783),"level-up":(294,371,442,590,741),"hover":(760,),"click":(410,),"error":(247,185),"inventory-drag":(415,),"chat-notification":(614,819),"repair":(401,797),"logo":(247,370,554,493)}
    if name=="bird-call":
        t=np.arange(round(.81*RATE))/RATE
        return chirp(t,1960,2670,.28)*np.sin(np.pi*t/.81)**2*(np.exp(-((t-.16)/.069)**2)+.78*np.exp(-((t-.46)/.095)**2))
    if name=="door":
        t=np.arange(RATE)/RATE
        return .26*voice(t,132,[.83,1.52,.78,.68],[(521,.61),(1090,.3)])*np.exp(-((t-.46)/.21)**2)+ring(t,.78,97,.056)+noise(t,rng,350,2200)*pulse(t,.772,.038)
    notes=motifs[name];gap=.105 if len(notes)>2 else .082
    dur={"hover":.088,"click":.126,"inventory-drag":.19,"logo":1.56,"level-up":1.19}.get(name,.29+gap*len(notes))
    t=np.arange(round(RATE*dur))/RATE
    y=sum(ring(t,.006+j*gap,hz,min(.23,dur*.25),(1,2,3.19)) for j,hz in enumerate(notes))
    if name in {"click","drag","equip","drop","repair","inventory-drag"}:y+=.45*noise(t,rng,470,3300)*pulse(t,.002,.023)
    return y
def routing(group,name):
    event=name.removesuffix("-a").removesuffix("-b")
    if group=="movement":return "move."+event
    if group=="combat":return "combat."+event
    if group=="spells":return "skill."+event
    if group=="wildlife":return "creature."+event
    if group=="residents":return "resident."+event
    return "world."+event if event in {"door","bird-call","repair"} else "ui."+event
def build(group):
    folder=ROOT/"package/sound/starter"/group;folder.mkdir(parents=True,exist_ok=True)
    bindings=ROOT/"src/sound/bindings";bindings.mkdir(exist_ok=True)
    rows=[]
    for i,name in enumerate(GROUPS[group]):
        rng=np.random.default_rng(int.from_bytes(hashlib.sha256(name.encode()).digest()[:8],"little"))
        fn={"movement":movement,"combat":combat,"spells":spells,"wildlife":animal,"residents":resident,"interface":interface}[group]
        signal=fn(name,rng)
        ramp=np.linspace(0,1,min(len(signal)//6,432))
        signal[:len(ramp)]*=ramp**2;signal[-len(ramp):]*=ramp[::-1]**2
        peak=.42 if name=="hover" else .54 if group=="interface" else .74
        pcm=np.rint(signal*(32767*peak/max(1e-8,np.max(np.abs(signal))))).astype("<i2")
        with wave.open(str(folder/(name+".wav")),"wb") as f:
            f.setparams((1,2,RATE,0,"NONE","not compressed"));f.writeframes(pcm.tobytes())
        event=routing(group,name)
        kind="ui" if event.startswith("ui.") else "positional"
        rows+=["[[cue]]",f'id = {BASE_ID[group]+i}',f'event = "{event}"',f'kind = "{kind}"',
               f'asset = "sound/starter/{group}/{name}.opus"','']
    (bindings/(group+".toml")).write_text('\n'.join(rows))
if __name__=="__main__":build(sys.argv[1])
