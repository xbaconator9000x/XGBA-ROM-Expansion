"""Replay the discovered linked spill on the patched mGBA executable built with the included witness patch."""
from pathlib import Path
import argparse
import json
import os
import re
import shutil
import subprocess

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ["bundle","save","emulator","capture","keys"]:
        parser.add_argument("--"+key,type=Path,required=True)
    witness=parser.add_mutually_exclusive_group(required=True)
    witness.add_argument("--linker-map",type=Path,help="matching private linker map")
    witness.add_argument("--scan-grid",action="store_true",help="read-only exact Cedar-layout scan without a linker map")
    parser.add_argument("--data-file",type=Path,help="override to test missing or corrupted sidecar")
    parser.add_argument("--no-frames",action="store_true")
    a=parser.parse_args()
    bundle=a.bundle.resolve()
    manifest=json.loads((bundle/"creator-grid.json").read_text())
    page,=[row for row in manifest["resources"] if
           row["map_id"] == "MAP_XGBA_CEDAR_ROOM" and row["id"].startswith("rhh.m.")]
    extra=[arg for row in manifest["resources"] if row["id"] != page["id"]
           for arg in ("--extra-resource",row["id"],str(row["offset"]),str(row["length"]),row["sha256"])]
    src=manifest["source_identity"]
    dest=a.capture.resolve()
    dest.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(a.save,dest/"replay.sav")
    symbols=a.linker_map.read_text() if a.linker_map else ""
    def symbol(name):
        candidates=re.findall(rf"^\s*(0x[0-9a-f]+)\s+{re.escape(name)}\s*$",symbols,re.M)
        if len(set(candidates))!=1:
            raise ValueError("missing or ambiguous replay symbol "+name)
        return candidates[0]
    env=dict(os.environ,
        XGBA_CREATOR_COMPACT_PACK="1",
        XGBA_CREATOR_SAVE=str(dest/"replay.sav"),
        XGBA_CREATOR_REPLAY=str(a.keys.resolve()))
    if a.scan_grid:
        env["XGBA_CREATOR_SCAN_GRID"]="1"
        probe="0"
    else:
        env["XGBA_CREATOR_GRID_SYMBOL"]=symbol("gBackupMapLayout")
        env["XGBA_CREATOR_SAVE2_SYMBOL"]=symbol("gSaveBlock2Ptr")
        probe=symbol("gSaveBlock1Ptr")
    if not a.no_frames:
        env["XGBA_CREATOR_CAPTURE"]=str(dest)
    with (dest/"run.txt").open("w") as log:
        subprocess.run([a.emulator.resolve(),bundle/"creator.gba",
            (a.data_file or bundle/manifest["data_file"]).resolve(),src["id"],src["sha256"],page["id"],
            str(page["offset"]),str(page["length"]),page["sha256"],"1",probe,
            "--screenshot",dest/"end.png",*extra],env=env,stdout=log,check=True)

if __name__=="__main__":
    main()
