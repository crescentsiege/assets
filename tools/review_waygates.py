"""Photograph each live travel threshold from its approach using a signed release."""
import argparse
from math import sin, cos
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from review_a1 import sheet

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src/zones"))
from waygates import P, gates, ground, read, zone_rows


def capture(viewer, store, dest):
    dest.mkdir(exist_ok=True, parents=True)
    labels = read(P/"strings/en/zone.toml")
    with TemporaryDirectory(prefix="travel-arch-") as scratch:
        camera = Path(scratch)/"camera.toml"
        for zone_id,row in zone_rows().items():
            zone = Path(row["server"]).stem
            if not read(P/row["server"]).get("warp"):
                continue
            panels=[]
            for warp,x,z,angle in gates(zone):
                slug = f"{zone}-{warp['id']:02d}"
                frame = dest/(slug+".png")
                eye_x, eye_z = x+sin(angle)*6.3, z+cos(angle)*6.3
                height = ground(zone,x,z)
                eye = [round(eye_x,4),round(ground(zone,eye_x,eye_z)+1.65,4),round(eye_z,4)]
                camera.write_text(f'zone="{row["zone"]}"\nzone_row={zone_id}\ntime_of_day=48600\n'
                                  f'weather={{preset=1, percent=0}}\n[viewport]\nwidth=960\nheight=640\n'
                                  f'[camera]\nposition={eye}\nlook_at={[x,height+2.22,z]}\n'
                                  'up=[0,1,0]\nvertical_fov_deg=53\nnear=0.08\nfar=580\n'
                                  '[settle]\nframes=6\n')
                subprocess.run([viewer,str(store),"--realm-file",str(store/"realm.toml"),"--channel","live",
                                "--capture",str(camera),"--out",str(frame)], check=True)
                to=labels[zone_rows()[warp["to_zone"]]["name"]]
                restriction={(): "", (1,): " (Accord)", (2,): " (Dominion)"}[tuple(warp.get("nations",[]))]
                panels.append((f"{warp['id']}   {to}{restriction}",frame))
                print(slug,flush=True)
            sheet(dest/(zone+"-sheet.png"), labels[row["name"]], panels,min(2,len(panels)),(460,305))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store",type=Path)
    parser.add_argument("--viewer",default="cs-viewer")
    parser.add_argument("--out",type=Path,default=Path("/tmp/cs-review/waygates"))
    args=parser.parse_args()
    capture(args.viewer,args.store.resolve(),args.out)
