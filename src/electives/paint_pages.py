"""Bake one class's ink signs, socket-space motion, and pitched release cues."""
import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/toll'))
from paint import icon, insignia
from build import sound
sys.path.insert(0, str(ROOT/'src/fx'))
from road_style import finish
from paint_fx import effect_sheet, bundle


def build(role):
    art=importlib.import_module('design_'+role)
    package=ROOT/'package'
    prefix='fx/electives/'+role
    fx,icons,cues=package/prefix,package/'ui/icons/electives'/role,package/'sound/electives'/role
    for folder in (fx,icons,cues):
        folder.mkdir(parents=True,exist_ok=True)
    for name in art.SHEETS:
        effect_sheet(role,art,name).save(fx/(name+'.png'))
    for name,(mark,notes,stages) in art.SIGNS.items():
        palette=art.SHEETS[art.MOVES[stages[-1][1]][0]][1:]
        icon(insignia(mark,*palette),palette[0]).save(icons/(name+'.png'))
        sound(cues/(name+'.wav'),art.VOICE,notes)
        for stage,mode,life in stages:
            move=art.MOVES[mode]
            text=bundle(prefix,move,stage,life,art.SPEED.get(name,0),art.FX_INKS[move[0]])
            (fx/f'{name}-{stage}.effect.toml').write_text(finish(role, name, stage, text))


if __name__=='__main__':
    build(sys.argv[1])
