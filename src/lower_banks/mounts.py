"""Dress one representative body per calling and nation with the actual shop plugs."""
from pathlib import Path
import sys,tomllib
from arms import ARMS,FAMILIES,PACKAGE
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/item/starter'))
from arsenal import SETS
from outfits import DESIGNS

def build(designs=DESIGNS, arms=ARMS, issue="towpath"):
    for key,(role,starter,_,_) in designs.items():
        body=SETS[starter][0];solar=int(body.startswith('solar'))
        home=PACKAGE/'chr'/body; dest=home/key/'equipped';dest.mkdir(exist_ok=True)
        gear=(home/key/'worn.cschr').read_text()
        names=dict(zip(FAMILIES,arms[solar]))
        def plug(kind,left=False):
            folder={'bow':'bows','shield':'shields'}.get(kind,'melee')
            return f'item/{folder}/{issue}/{names[kind]}'+('-left' if left else '')+'.csplug'
        states={'warrior':{'one_handed':('blade',None),'two_handed':('greatblade',None),'shield':('blade','shield')},
                'rogue':{'dagger':('dagger','dagger'),'bow':(None,'bow')},'mage':{'staff':('staff',None)},
                'priest':{'mace':('mace',None),'shield':('mace','shield')}}[role]
        for stance,(r,l) in states.items():
            desc=gear
            if stance in ('two_handed','bow','staff'):
                approved=tomllib.loads((home/starter/'equipped'/(stance+'.cschr')).read_text())
                desc=desc.replace(tomllib.loads(gear)['timeline'],approved['timeline'])
            desc+='\n[plugs]\n'
            if r:desc+=f'right = "{plug(r)}"\n'
            if l:desc+=f'left = "{plug(l,l=="dagger")}"\n'
            (dest/(stance+'.cschr')).write_text(desc)
if __name__=='__main__':build()
