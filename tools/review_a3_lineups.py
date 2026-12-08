"""Compare Bellwater's residents and wildlife in front and profile using the reviewed camera pairs."""
from pathlib import Path
from PIL import Image,ImageDraw
from review_a1 import font
from review_a3_sets import DEST,inventory

def lineup(group,keys,columns):
    rows=(len(keys)+columns-1)//columns
    canvas=Image.new("RGB",(columns*400,58+rows*254),"#18232a")
    pen=ImageDraw.Draw(canvas)
    pen.text((13,10),"Bellwater residents" if group=="npc" else "Bellwater wildlife",font=font(26),fill="#eeddbc")
    for i,key in enumerate(keys):
        path=DEST/(group+"-"+key)/"turnaround.png"
        with Image.open(path) as shot:
            for j,idx in enumerate((0,2)):
                x=12+idx*332
                crop=shot.crop((x,54,x+320,419));crop.thumbnail((190,211),Image.Resampling.LANCZOS)
                canvas.paste(crop,(i%columns*400+9+j*188,58+i//columns*254))
        desc="resident" if group=="npc" else "creature"
        tris,_=inventory(f"npc/{key}/{desc}.cschr")
        pen.text((i%columns*400+14,272+i//columns*254),f"{key.replace('-',' ').title()}   ·   {tris.split(' / ')[0]} tris",font=font(16),fill="#e3d9bf")
    canvas.save(DEST/(group+"-lineup.png"))
if __name__=="__main__":
    lineup("npc",("merchant","guard","smith","healer","quest-giver","banker"),3)
    lineup("monster",("reed-skipper","waxwing-moth","bramble-vixen","slateback-boar","bellcap-crawler","scree-ram","hollow-warden","pool-drake"),4)
