"""Rest landmarks for eight modular starter bodies, in metres."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Body:
    key: str
    title: str
    face: int
    cloth: int
    hair_colour: tuple
    hair_cut: str

    @property
    def male(self):
        return self.key.endswith("_m")

    @property
    def elf(self):
        return self.cloth == 1

    @property
    def beast(self):
        return self.cloth == 3

    @property
    def path(self):
        return "human_f/starter" if self.key=="human_f" else self.key

    @property
    def stride(self):
        return 1.21 if self.elf else 1.075 if self.beast else 1.

    def bind(self, points, arm=False):
        """Landmarks and vertices use the same change of limb length and reach."""
        p=np.array(points,dtype=float)
        x,y,z=np.moveaxis(p,-1,0).copy()
        if self.elf:
            p[...,0] *= .87
            p[...,1] += (self.stride-1)*np.minimum(y,.93)
            p[...,2] *= np.interp(y,[.91,1.04],[self.stride,.95])
        if self.beast:
            p *= (1.42,1.075,1.075)
            p[...,2] += .026*np.clip((y-1.13)/.39,0,1)
        if arm:
            p[...,0] += np.sign(x)*(.051 if self.male else 0)
            if self.elf or self.beast:
                p[...,1] += (.18 if self.elf else .11)*(y-1.38)
        return p


BODIES={b.key:b for b in (
    Body("human_f","Lunar Accord · human woman",-1,0,(67,38,27),"braid"),
    Body("lunar_human_m","Lunar Accord · human man",0,0,(64,42,33),"crop"),
    Body("lunar_elf_f","Lunar Accord · elf woman",1,1,(188,178,146),"cascade"),
    Body("lunar_elf_m","Lunar Accord · elf man",2,1,(113,60,38),"queue"),
    Body("solar_human_f","Solar Dominion · human woman",3,2,(48,33,30),"knot"),
    Body("solar_human_m","Solar Dominion · human man",4,2,(44,35,29),"brush"),
    Body("solar_beast_f","Solar Dominion · beastfolk woman",5,3,(116,66,35),"crest"),
    Body("solar_beast_m","Solar Dominion · beastfolk man",6,3,(57,43,31),"mane"),
)}
