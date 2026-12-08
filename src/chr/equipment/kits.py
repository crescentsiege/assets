"""Cuts, foundation colours and hardware finishes of the eight starter sets."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Kit:
    title: str
    role: str
    solar: bool
    cloth: tuple
    lining: tuple
    metal: tuple
    leather: tuple

KITS = {
    "tideguard": Kit("Tideguard coat","warrior",False,(49,64,100),(160,176,179),(147,167,178),(67,47,37)),
    "gatekeeper": Kit("Gatekeeper lamellae","warrior",True,(129,47,34),(201,144,65),(166,109,59),(74,46,35)),
    "dapple": Kit("Dapple jack","rogue",False,(49,78,72),(129,150,130),(120,148,143),(87,65,46)),
    "ember-runner": Kit("Ember runner wraps","rogue",True,(132,59,38),(215,154,79),(174,128,71),(76,46,39)),
    "stillwater": Kit("Stillwater robe","mage",False,(54,55,100),(140,169,179),(151,178,193),(69,54,60)),
    "ochre": Kit("Ochre mantle","mage",True,(168,102,48),(100,42,40),(193,142,61),(78,50,38)),
    "votive": Kit("Votive vest","priest",False,(159,174,170),(50,79,94),(164,185,178),(86,65,49)),
    "hearth": Kit("Hearth stole","priest",True,(170,144,101),(151,52,37),(190,139,69),(83,54,42)),
}
