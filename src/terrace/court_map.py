"""Draw the playable shelf shared by the Measured Ground and Sounding Court."""
from pathlib import Path
import sys
import tomllib

from PIL import ImageDraw, ImageEnhance

from relief import underlay

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "package"
sys.path.insert(0, str(ROOT / "src/sedge"))
from lettering import ink


def read(path):
    return tomllib.loads(path.read_text())


def build():
    terrain = read(PACKAGE / "terrain/terrace.terrain.toml")
    walk = read(ROOT / "src/zones/match-court.walk.toml")
    server = read(ROOT / "src/zones/court.cszsrv")
    width = (terrain["samples_per_side"] - 1) * terrain["cell_size"]
    scale = 512 / width
    x0, z0, x1, z1 = [v*walk["cell"] for v in walk["bounds"]]
    bounds = tuple(round(v*scale) for v in (x0,z0,x1,z1))
    land = underlay()
    image = ImageEnhance.Brightness(ImageEnhance.Color(land).enhance(.55)).enhance(.62)
    image.paste(land.crop(bounds), bounds[:2])
    pen = ImageDraw.Draw(image)
    paper, line, gold = '#e9d9aa', '#373733', '#e7be6d'
    colours = {1: '#4e507c', 2: '#ab4832'}

    # The live overlay spans the full 1,152 m terrain. Keep its two bind
    # points at world scale. Put a larger static plan in the unused margin.
    left, top, right, bottom = bounds
    pen.rectangle(bounds, outline=line, width=2)
    pen.rectangle((left+1,top+1,right-1,bottom-1), outline=paper)
    for bind in server["bind"]:
        x, _, z = bind["position"]
        cx, cy = round(x*scale), round(z*scale)
        pen.ellipse((cx-3,cy-3,cx+3,cy+3),fill=colours[bind["nation"]],outline=paper)
    for start, end in ((left,13),(right,185)):
        pen.line((start,bottom+1,end,46),fill=gold)
    pen.rounded_rectangle((8,45,191,189),radius=6,fill='#25383b',outline=gold,width=2)
    ink(pen,(54,52),'COURT DETAIL',10,paper)
    zoom = 3.5
    def point(x,z):
        return round(15+(x-x0)*zoom), round(67+(z-z0)*zoom)
    a,b = point(x0,z0)
    c,d = point(x1,z1)
    pen.rectangle((a,b,c,d),fill='#b8a679',outline=paper,width=2)
    for x in range(4,round(x1-x0),4):
        pen.line((point(x0+x,z0+1),point(x0+x,z1-1)),fill='#ad986d')
    for z in range(4,round(z1-z0),4):
        pen.line((point(x0+1,z0+z),point(x1-1,z0+z)),fill='#ad986d')
    pen.rectangle((a+4,b+4,c-4,d-4),outline='#796246')
    mx = (a+c)//2
    pen.line((mx,b+5,mx,d-5),fill='#88704c',width=2)
    for bind in server["bind"]:
        x, _, z = bind["position"]
        cx, cy = point(x,z)
        colour = colours[bind["nation"]]
        step = 1 if cx < mx else -1
        pen.ellipse((cx-13,cy-13,cx+13,cy+13),fill=colour,outline=paper,width=2)
        pen.polygon([(cx+step*7,cy),(cx-step*4,cy-5),(cx-step*4,cy+5)],fill=paper)
    x, _, z = server['start']['position']
    cx,cy = point(x,z)
    pen.polygon([(cx-5,cy),(cx,cy-6),(cx+5,cy),(cx,cy+6)],fill=paper,outline=line)
    pen.line((cx, cy+6, cx, cy+16), fill=line)
    ink(pen,(cx-15,cy+17),'START',8,line,paper)
    # The plan has a separate scale from the live terrain behind it.
    origin, level = a+10, d-14
    length = round(20*zoom)
    pen.line((origin,level,origin+length,level), fill=line, width=2)
    for tick in range(5):
        x = origin+round(tick*5*zoom)
        pen.line((x,level-3,x,level+2), fill=line)
    ink(pen,(origin+length+7,level-4),'20 M',8,line,paper)
    image.save(PACKAGE / "ui/terrace/match-court.png")


if __name__ == "__main__":
    build()
