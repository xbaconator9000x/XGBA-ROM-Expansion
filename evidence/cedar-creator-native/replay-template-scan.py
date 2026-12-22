"""Native linked-template replay from blank Flash with a read-only grid witness."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from assert_replays import flash_data, gift

WITNESS=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("bundle","emulator","capture"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    root=a.capture.resolve()
    root.mkdir(parents=True,exist_ok=False)
    blank=root/"blank.sav"
    blank.write_bytes(b"\xff"*0x20000)
    def replay(phase,keys,save,data=None):
        cmd=[sys.executable,WITNESS/"replay.py","--bundle",a.bundle.resolve(),
             "--emulator",a.emulator.resolve(),"--keys",WITNESS/keys,"--save",save,
             "--capture",root/phase,"--no-frames","--scan-grid"]
        if data is not None: cmd.extend(["--data-file",data])
        subprocess.run(cmd,check=True)
        out=(root/phase/"run.txt").read_text()
        m=re.search(r"^CEDAR_SCAN matches=(\d+) bytes=338 reads=(\d+) fails=(\d+)$",out,re.M)
        if not m:raise ValueError("missing native grid witness "+phase)
        print(phase, m.group(0),flush=True)
        return tuple(map(int,m.groups()))
    positive=replay("guide-save","new-game.keys",blank)
    after=root/"guide-save/replay.sav"
    assert positive[0]==1 and positive[1]>0
    assert gift(flash_data(after))==(1,1,True),"native Flash gift/flag did not persist"
    manifest=json.loads((a.bundle/"creator-grid.json").read_text())
    cedar,=(x for x in manifest["resources"] if x["map_id"]=="MAP_XGBA_CEDAR_ROOM" and x["id"].startswith("rhh.m."))
    data=bytearray((a.bundle/manifest["data_file"]).read_bytes())
    data[cedar["offset"]+23]^=1
    corrupt=root/"corrupt-grid.bin"
    corrupt.write_bytes(data)
    for phase,override in (("cold-valid",None),("cold-missing",root/"missing-grid.bin"),("cold-corrupt",corrupt)):
        matches,reads,fails=replay(phase,"continue.keys",after,override)
        assert (matches==1 and reads>0) if override is None else (matches==0 and fails>0),phase
        assert flash_data(root/phase/"replay.sav")==flash_data(after),phase
        print("PASS native Flash unchanged",phase,flush=True)
    print("PASS blank Flash New Game, exact Cedar grid, gift and cold Continue; missing/corrupt recovery retained Flash",flush=True)
if __name__=="__main__":main()
