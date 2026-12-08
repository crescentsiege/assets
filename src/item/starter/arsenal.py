"""The class arsenals, plug sockets and worn review configurations."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Arm:
    name: str
    form: str
    stance: str
    side: str = "right"

SETS={
    "tideguard": ("lunar_human_m", [
        Arm("crescent-sabre","sabre","one_handed"),Arm("reed-shield","reed","shield","left"),
        Arm("ridge-greatsword","ridge","two_handed")]),
    "gatekeeper": ("solar_beast_f", [
        Arm("sun-cleaver","cleaver","one_handed"),Arm("disc-shield","disc","shield","left"),
        Arm("long-falchion","falchion","two_handed")]),
    "dapple": ("lunar_elf_f",[Arm("thorn-knife","thorn","dagger"),Arm("willow-bow","willow","bow","left")]),
    "ember-runner": ("solar_human_f",[Arm("bronze-hook","hook","dagger"),Arm("horn-bow","horn","bow","left")]),
    "stillwater": ("lunar_elf_m",[Arm("forked-reed-staff","reedstaff","staff")]),
    "ochre": ("solar_beast_m",[Arm("kiln-staff","kiln","staff")]),
    "votive": ("human_f/starter",[Arm("bell-mace","bell","mace"),Arm("votive-shield","votive","shield","left")]),
    "hearth": ("solar_human_m",[Arm("fluted-mace","flute","mace"),Arm("bronze-ward","ward","shield","left")]),
}
def folder(key,arm):
    kind={"bow":"bows","shield":"shields"}.get(arm.stance,"melee")
    return f"item/{kind}/{key}"
