"""Replay inspected ordinary native Oldale PC controls on in-memory test copies."""
from pathlib import Path
import argparse,subprocess

def controls(index):
    row,col=divmod(index,6)
    seq="""tap A 1
step - 120
tap A 3
step - 100
tap A 1
step - 120
tap A 1
step - 160
tap A 1
step - 150
tap Down 1
tap A 1
step - 150
tap A 1
step - 100
tap A 1
step - 150
tap A 1
step - 150
shot native-deposit.ppm
snap actual-deposit.bin
tap B 1
step - 150
tap Down 1
tap A 1
step - 150
shot returned-storage-menu.ppm
tap Down 1
tap A 1
step - 150
tap Start 1
step - 30
step Left 12
step - 65
tap Down 1
"""
    if col>2:seq+=f"tap Right {col-2}\n"
    if col<2:seq+=f"tap Left {2-col}\n"
    if row:seq+=f"tap Down {row}\n"
    seq+="""step - 100
shot selected-withdraw-tile.ppm
tap A 1
step - 100
shot selected-withdraw-menu.ppm
tap A 1
step - 200
snap actual-withdraw.bin
tap B 3
step - 160
tap B 3
step - 150
tap B 3
step - 95
tap Start 1
step - 100
shot save-open.ppm
tap Down 3
tap A 2
step - 300
tap A 15
step - 600
tap B 12
step - 150
shot swap-persisted.ppm
snap swap-ordinary-save.bin
quit
"""
    return seq

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("index",type=int)
    for k in ("host","rom","sav","folder"):p.add_argument(k,type=Path)
    a=p.parse_args()
    assert a.index in (0,9,18,27)
    a.folder.mkdir(mode=0o700)
    with (a.folder/"controller.log").open("xb") as f:
        subprocess.run([a.host,a.rom,a.sav,"first-cold.bin"],input=controls(a.index).encode(),
                       cwd=a.folder,stdout=f,stderr=subprocess.STDOUT,check=True)
