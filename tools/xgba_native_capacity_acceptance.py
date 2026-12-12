"""Launch the real mGBA authored-route capacity sweep; no test-only memory writes."""
import argparse,json,os,re,subprocess
from pathlib import Path
from xgba_mgba_run import launch

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("private","emulator","out"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--count",type=int,required=True)
    p.add_argument("--laps",type=int,default=1)
    p.add_argument("--overflow",action="store_true")
    p.add_argument("--flash",type=Path)
    p.add_argument("--cold",action="store_true")
    a=p.parse_args()
    if a.flash:
        if not a.overflow or a.cold != a.flash.is_file():
            p.error("native Flash requires boundary control and a fresh file for save or existing file for cold")
        os.environ["XGBA_NATIVE_CAPACITY_FLASH"]=str(a.flash.resolve())
        if a.cold: os.environ["XGBA_NATIVE_CAPACITY_COLD"]="1"
    elif a.cold: p.error("cold requires --flash")
    d=a.private.resolve()
    meta=json.loads((d/"identity.json").read_text())
    if not 2<=a.count<=meta["count"] or (a.overflow and not meta["overflow"]):
        p.error("only native sorted layouts in this authored configuration")
    manifest=d/f"capacity-{a.count+int(a.overflow)}.private.json"
    entries=json.loads(manifest.read_text())["resources"]
    nm=subprocess.check_output(["arm-none-eabi-nm","-g",str(d/"capacity.private.elf")],text=True)
    def symbol(name):
        hits=re.findall(rf"^([0-9a-fA-F]+)\s+\S\s+{name}$",nm,re.M)
        if len(hits)!=1:raise ValueError(f"No private signal {name}")
        return int(hits[0],16)
    os.environ["XGBA_NATIVE_CAPACITY"]=f"{meta['first']}:{a.count}:{a.laps}:{symbol('gHeap'):x}:{int(a.overflow)}:{symbol('gXgbaCapacityMetrics'):x}"
    a.out.mkdir(parents=True,exist_ok=False)
    result=launch(d/"capacity.private.gba",manifest,"expansion.emerald.bridge",
                  emulator=a.emulator.resolve(),probe_address=symbol("gXgbaExpansionProof"),
                  frames=900,expansion_dir=a.out.resolve(),expansion_target="emerald",
                  extra_resource_ids=tuple(row["id"] for row in entries[1:]))
    print(result.stdout,end="")
    print(result.stderr,end="")
if __name__=="__main__":main()
