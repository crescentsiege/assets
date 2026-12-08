"""Measure the upper Weir in the stock viewer with the same settings at each population."""
from pathlib import Path
import subprocess
import sys
from review_front import DEST,KITS,ROOT

def run(channel, dest=None):
    folder=(Path(dest) if dest else DEST)/'bench';folder.mkdir(parents=True,exist_ok=True)
    with (folder/'settings.txt').open('w') as stream:
        subprocess.run(['cs-viewer','config','dump'],stdout=stream,stderr=subprocess.STDOUT,check=True)
    for count in (0,32,64,128):
        args=['cs-viewer',str(ROOT/'out'),'--unsigned','--channel',channel,'--bench','3','--resolution','1920x1080']
        if count:args.extend(['--characters',str(count),'--character',KITS[0],'--crowd','representative'])
        with (folder/f'{count}.txt').open('w') as log:
            subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,check=True)

if __name__=='__main__':run(*sys.argv[1:])
