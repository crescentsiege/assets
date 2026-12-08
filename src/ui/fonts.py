"""Prepare byte-for-byte upstream font faces with their family notices and profile role template."""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import sys
from urllib.parse import quote
from urllib.request import urlopen

GOOGLE_PIN="3be84ecb1cb6f259e6766badc72d86fcb28f5232"
HAN_PIN="a4f7cf94edfb9d7ffbdfc4841de276358bd7e0f2"
@dataclass(frozen=True)
class Family:
    owner:str
    repository:str
    pin:str
    font:str
    digest:str
    notice:str
    notice_digest:str

    def url(self,path):
        return f"https://raw.githubusercontent.com/{self.repository}/{self.pin}/"+quote(path)

    @property
    def filename(self):
        return "regular"+Path(self.font).suffix

FAMILIES={
    "notosans":Family("Noto Project","google/fonts",GOOGLE_PIN,"ofl/notosans/NotoSans[wdth,wght].ttf",
        "bfb7bb691513f12e734dc346c03a03f784912432d7e3fa8e56efcf906fe86b3d","ofl/notosans/OFL.txt","cee9892f9f0cc8fe882c9e9537ee6a89621d86ee7ceaf70b02e2b2b1c25c061a"),
    "notoserif":Family("Noto Project","google/fonts",GOOGLE_PIN,"ofl/notoserif/NotoSerif[wdth,wght].ttf",
        "4d8e6761424656867019081a1a01336f3cb086982682698714054fc33f782713","ofl/notoserif/OFL.txt","cee9892f9f0cc8fe882c9e9537ee6a89621d86ee7ceaf70b02e2b2b1c25c061a"),
    "sourcehansanskr":Family("Adobe","adobe-fonts/source-han-sans",HAN_PIN,"OTF/Korean/SourceHanSansK-Regular.otf",
        "14f0ac1c902bdb973136a80c7f45bfcbe0cea9306bee323886dd94d98061941b","LICENSE.txt","fcac737e761ec63dbfbdce11030a1780161920d80315edba9c8beff1c2bac5a2"),
}
def build(root):
    dest=Path(root)
    for key,family in FAMILIES.items():
        folder=dest/"fonts"/key
        folder.mkdir(parents=True,exist_ok=True)
        files=[(family.filename,family.font,family.digest),("ofl.txt",family.notice,family.notice_digest)]
        for name,upstream,sha in files:
            path=folder/name
            if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==sha:continue
            with urlopen(family.url(upstream),timeout=90) as response:data=response.read()
            if hashlib.sha256(data).hexdigest()!=sha:raise ValueError(f"Upstream digest differs for {key}/{name}")
            path.write_bytes(data)
        notice=(folder/"ofl.txt").read_text()
        copyright_line=notice.splitlines()[0]
        entries=[]
        for name,upstream,sha in files:
            url=family.url(upstream)
            entries.append(f'[[file]]\npath = "{name}"\nmade_by = "third-party"\nsha256 = "{sha}"\ntools = []\nseed = 0\nprompt = ""\nauthor = "{family.owner}"\nlicence = "OFL-1.1"\nsources = [{{ url = "{url}", version = "{family.pin}", copyright = {json.dumps(copyright_line)}, attribution = "{family.owner}", licence = "OFL-1.1" }}]\n')
        (folder/"provenance.toml").write_text("\n".join(entries))
    roles = dest / "profile/ui"
    roles.mkdir(parents=True, exist_ok=True)
    (roles / "fonts.toml").write_bytes(Path(__file__).with_name("font-roles.toml").read_bytes())
if __name__=="__main__":build(sys.argv[1])
