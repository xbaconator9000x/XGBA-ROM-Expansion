#!/usr/bin/env python3
"""Exercise a real Unbound/Radical Red round trip through the general coordinator."""
import argparse
from pathlib import Path
import subprocess
import tempfile
from xgba_tardis_coordinator_replay import Driver, check, row, sha


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ("coordinator","ub_rom","ub_flash","rr_rom","rr_flash","output"):
        ap.add_argument(key,type=Path)
    a=ap.parse_args()
    a.output.mkdir()
    cfg=[("unbound",a.ub_rom,a.ub_flash),("radical-red",a.rr_rom,a.rr_flash)]
    images={p:sha(p) for _,rom,flash in cfg for p in (rom,flash)}
    with tempfile.TemporaryDirectory() as folder:
        manifest=Path(folder)/"worlds.tsv"
        manifest.write_text("".join(row(*x) for x in cfg))
        argv=[str(a.coordinator.resolve()),"--local-only",str(manifest),"unbound"]
        with subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
            try:
                d=Driver(p,a.output)
                active,gen,_,ready=d.cmd("# initial")
                check((active,gen)==("unbound",1) and "radical-red ready" in ready,"origin/ready")
                d.cold(unbound=True)
                d.shot("ub-native-shadow")
                d.choose(3,1,"ub-hoenn-unarmed","unbound",1,False)
                d.shot("ub-hoenn-refusal")
                for _ in range(2):d.hold("B",1,100)
                d.choose(3,4,"ub-rr-selected","radical-red",1,True)
                u0=d.digest("unbound")
                d.cold()
                d.shot("rr-native-pallet")
                d.choose(2,3,"rr-borrius-selected","unbound",2,True)
                check(d.digest("unbound")==u0,"resumed Unbound exact CPU/LCD/Flash")
                check(u0.endswith("flash="+images[a.ub_flash]),"Unbound Flash changed")
                check(d.digest("radical-red").endswith("flash="+images[a.rr_flash]),"RR Flash changed")
                d.shot("ub-resumed")
                d.hold("A",1,120)
                d.hold("Down",16,60)
                d.shot("ub-resumed-movement")
                check((a.output/"ub-resumed.ppm").read_bytes()!=(a.output/"ub-resumed-movement.ppm").read_bytes(),"resumed LCD unchanged after normal movement")
                p.stdin.write("quit\n")
                p.stdin.flush()
                check(p.wait(timeout=10)==0,"coordinator shutdown")
            except BaseException:
                p.kill()
                raise
    check(all(sha(p)==h for p,h in images.items()),"original files changed")
    print("PASS_NATIVE_COORDINATOR_UNBOUND_RADICAL outbound=6 return=4 no_johto=1 unarmed_refused=1 native_suspended_identical=1 both_flash_exact=1")


if __name__=="__main__":
    main()
