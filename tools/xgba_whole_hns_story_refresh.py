"""Refresh only linked H&S after physical replay of its original Elm starter scene."""
from pathlib import Path
import argparse
import subprocess
import sys

from xgba_native_three_receipt import Ledger
from xgba_whole_rocket_transfer import flash_bytes, section
from xgba_whole_hns_profile import hns_slot, starter_witness


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("ledger","hns-rom","hns-native-save","libretro","proof"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    def hold(game,raw):
        return hns_slot(a.hns_rom,raw).potion_qty if game=="hns" else section(raw,game=="rocket")[3]
    l=Ledger(a.ledger,hold)
    prior,original,receipt=l.current()
    if receipt is None or receipt["stage"]!="onward" or receipt["owner"]!="hns":
        raise ValueError("An authoritative native H&S arrival is required")
    previous=starter_witness(a.hns_rom,original["hns"])
    refreshed=flash_bytes(a.hns_native_save)
    latest=starter_witness(a.hns_rom,refreshed)
    if previous[:2]!=(0,False) or latest[:2]!=(1,True):
        raise ValueError("Expected the original starter-story flag only after the native gift")
    was,got=previous[2],latest[2]
    if (was.group,was.map,got.group,got.map)!=(0,0,1,0) or got.generation!=was.generation+1:
        raise ValueError("Expected one native Save from Elm's Lab after New Bark landing")
    if (was.potion_qty,got.potion_qty)!=(1,1):
        raise ValueError("Transferred Potion was not retained")
    def proof(folder):
        a.proof.mkdir(exist_ok=False)
        worker=Path(__file__).with_name("xgba_whole_rocket_native_worker.py")
        run=subprocess.run([sys.executable,str(worker),str(a.libretro),str(a.hns_rom),
                            str(folder/"hns.private.sav"),str(a.proof),"hns-story-cold"],
                            check=True,text=True,capture_output=True,timeout=180)
        if "starter_flag=0x0890 potion=1 flash_unchanged=1" not in run.stdout:
            raise ValueError("No independent native story continuation proof")
    published=l.publish(prior,"hns-story","hns",dict(original,hns=refreshed),proof)
    tag,now,_=l.current()
    if tag!=published or any(now[key]!=original[key] for key in ("emerald","rocket")):
        raise ValueError("Updating H&S changed a different authoritative world")
    print(f"PASS_XGBA_HNS_STORY_REFRESH native_generation={got.generation} "
          "starter_flag=0x0890 party_count=1 potion=1 inactive_flash_unchanged=2")


if __name__=="__main__":main()
