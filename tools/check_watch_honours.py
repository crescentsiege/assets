"""Rehearse the staged WAR-062 grant and both national standings without an M12 realm."""
import sqlite3
import subprocess
import tempfile
from pathlib import Path

from check_charter import ROOT, read, rows

LUACALL = """
local r = dofile("src/profile/m12/rules/war_rewards.luau")
for n = 1, 2 do
    local g = r.war_reward({id=1}, {id=n, nation=n,online=false}, "won", "hold", {seconds=180})
    local i = g.items[1]
    assert(i.unless_held and i.count==1 and g.money==0)
    print(n, g.points, i.item)
end
"""


def grants():
    out=subprocess.check_output(['lua','-'],input=LUACALL,text=True,cwd=ROOT)
    return [tuple(map(int,line.split())) for line in out.splitlines()]


def settle(db,instance,space):
    # Model the spec transaction. The real rule output is snapshotted above.
    with db:
        points,item=db.execute('select points,item from decisions where instance=?',(instance,)).fetchone()
        if not db.execute('insert or ignore into settled values (?)',(instance,)).rowcount:return
        db.execute('update balance set current=current+?, monthly=monthly+?',(points,points))
        if not db.execute('select 1 from holdings where item=?',(item,)).fetchone():
            db.execute('insert into holdings values (?,?)',(item,'bag' if space else 'letter'))


def delivery():
    for nation,points,item in grants():
        assert points==12 and item==1800+nation
        for held in ('worn','bag','storage','letter','delivery',None):
            with tempfile.TemporaryDirectory() as td:
                file=Path(td)/'realm.db'
                db=sqlite3.connect(file)
                db.executescript('create table settled(instance primary key);create table balance(current, monthly);'
                                 'insert into balance values(20,5);create table holdings(item,place);'
                                 'create table decisions(instance primary key,points,item);')
                db.execute("insert into decisions values(101,?,?)",(points,item))
                if held:db.execute('insert into holdings values(?,?)',(item,held))
                db.commit()
                # Restart after taking the decision. Replay it again after commit.
                db.close()
                for _ in range(2):
                    db=sqlite3.connect(file)
                    settle(db,101,space=False)
                    db.close()
                db=sqlite3.connect(file)
                assert db.execute('select * from balance').fetchone()==(32,17)
                assert db.execute('select * from holdings').fetchall()==[(item,held or 'letter')]
                if not held:
                    db.execute("update holdings set place='bag'")
                    db.execute("insert into decisions values(102,?,?)",(points,item))
                    settle(db,102,space=True)
                    assert db.execute('select * from holdings').fetchall()==[(item,'bag')]
                    assert db.execute('select * from balance').fetchone()==(44,29)
                db.close()


def board():
    settings=read('src/profile/m11/social.toml')
    boards=read('src/profile/m12/war.toml')['board']['sections']
    assert [r['source'] for r in boards]==['ranking:1','ruler','ranking:2','ranking:3','war_heroes:1','war_kills:1']
    assert settings['clans']['points_counter']=='national_points'
    people=[(1,'Anet',32,17,False),(1,'Tern',29,14,False),(2,'Ruva',32,17,False),(2,'Sen',29,14,False),
            (1,'Observer',91,48,True),(2,'Recorder',91,48,True)]
    states={}
    for phase in ('settled','donation','rollover'):
        if phase=='donation':people=[(n,k,c-10 if k in ('Anet','Ruva') else c,m,gm) for n,k,c,m,gm in people]
        if phase=='rollover':people=[(n,k,c,0,gm) for n,k,c,m,gm in people]
        for nation in (1,2):
            for rank,field in ((2,2),(3,3)):
                rule=rows('rankings')[rank]
                assert rule['every']==900 and rule['size']==32 and rule['partition']=='nation' and rule['exclude_gm']
                assert rule['score']==('stat.national_points' if field==2 else 'stat.national_points_month')
                ordered=sorted([(r[1],r[field]) for r in people if r[0]==nation and not r[4] and r[field]>=rule['min_score']],
                               key=lambda line:-line[1])[:rule['size']]
                states[phase,nation,rank]=ordered
                mark,=(r for r in settings['rankings']['marks'] if r['nation']==nation and r['ranking']==rank)
                assert (mark['from'],mark['to'],mark['mark'])==(1,1,1+nation)
    for n in (1,2):
        assert [s for _,s in states['settled',n,2]]==[32,29]
        assert [s for _,s in states['donation',n,2]]==[29,22]
        assert states['donation',n,3]==states['settled',n,3]
        assert not states['rollover',n,3] and states['rollover',n,2]==states['donation',n,2]
    return states


def check():
    delivery()
    board()
    for n in (1,2):
        item=rows('items')[1800+n]
        assert item['slots']==[9] and rows('equipment_slots')[9]['role']=='back'
        assert item['classes']==list(range(1,9)) and item['flags']==['no_trade','no_sell']
        fits={r['body'] for r in rows('item_looks').values() if r['model']==item['model']}
        assert fits==set(item['races'])==set(range(4*n-3,4*n+1))
    print('Watch honours: both grants 20/5 → 32/17 once after offline replay; worn, bag, storage, letter and delivery suppress duplicates. A full bag queues one letter.')
    print('Two national boards at 900 s: donation changes current order (29,22), monthly stays (17,14); month reset clears only monthly.')

if __name__=='__main__':check()
