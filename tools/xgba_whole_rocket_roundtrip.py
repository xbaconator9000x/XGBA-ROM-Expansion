"""Private opt-in full TRE round trip at its genuine stock Saffron Fly checkpoint."""
from pathlib import Path
import argparse
import fcntl
import json
import subprocess
import sys
import os
from xgba_tre_return_patch import patch
from xgba_whole_rocket_transfer import (
    TRE_SHA, SAFFRON, digest, stage, edit, section, flash_bytes, durable_write,
    flush_directory, commit,
)

SOURCE_PASS = "PASS_XGBA_WHOLE_ROCKET_SOURCE"
RETURN_PASS = "PASS_XGBA_NATIVE_ROCKET_FLY mode=return request=1 flash_unchanged=1"


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","source-rom","source-save","rocket-rom","rocket-save","libretro","toolchain"):
        p.add_argument("--"+name, type=Path, required=True)
    p.add_argument("source_command", nargs=argparse.REMAINDER)
    a=p.parse_args()
    native=a.source_command[1:] if a.source_command[:1]==["--"] else a.source_command
    if not native: p.error("real native Emerald Fly runner required")
    hook=Path(__file__).with_name("xgba_whole_rocket_native_worker.py")
    def run(mode,rom,save,directory,identity=None):
        directory.mkdir(exist_ok=False)
        cmd=[sys.executable,str(hook),str(a.libretro),str(rom),str(save),str(directory),mode]
        if identity: cmd.append(identity)
        return subprocess.run(cmd,check=True,text=True,capture_output=True,timeout=180).stdout
    # Generate the hash-guarded companion before trusting any request.
    a.root.mkdir(parents=True,exist_ok=True)
    companion=a.root/"tre-companion.private.gba"
    companion_sha=patch(a.rocket_rom,companion,a.toolchain)
    src_sha=digest(a.source_rom.read_bytes())
    request=subprocess.run(native,check=True,text=True,capture_output=True,timeout=300).stdout
    if not any(row.startswith(SOURCE_PASS+" ") for row in request.splitlines()):
        raise ValueError("Missing native Emerald Fly proof")
    pending=stage(a.root,a.source_rom,src_sha,a.source_save,a.rocket_rom,a.rocket_save,request,SAFFRON)
    save_proof=pending/"original-save"
    print(run("save",a.rocket_rom,pending/"rocket.after.private.sav",save_proof).strip(),flush=True)
    resaved=save_proof/"uncommitted-native-save.private.sav"
    print(run("cold",a.rocket_rom,resaved,pending/"original-cold").strip(),flush=True)
    commit(pending,resaved)
    if run("refuse",companion,resaved,pending/"unmounted",companion_sha).strip() != (
            "PASS_XGBA_NATIVE_ROCKET_FLY mode=refuse request=0 flash_unchanged=1"):
        raise ValueError("Unavailable-target negative case did not pass")
    if run("return",companion,resaved,pending/"return-fly",companion_sha).strip()!=RETURN_PASS:
        raise ValueError("No physical native Rocket Fly return request")
    src=flash_bytes(pending/"source.after.private.sav")
    tre=flash_bytes(resaved)
    original=flash_bytes(pending/"source.before.private.sav")
    source_restored=edit(src,False,+1)
    rocket_debited=edit(tre,True,-1)
    assert source_restored==original
    assert section(source_restored,False)[3]==1 and section(rocket_debited,True)[3]==0
    token=digest(source_restored+rocket_debited+b"native-return-v1")[:32]
    back=a.root/token
    back.mkdir(exist_ok=False)
    se=back/"source.return.private.sav"
    rt=back/"rocket.return.private.sav"
    durable_write(se,source_restored)
    durable_write(rt,rocket_debited)
    print(run("emerald-cold",a.source_rom,se,back/"emerald-cold",src_sha).strip(),flush=True)
    print(run("cold",a.rocket_rom,rt,back/"rocket-cold").strip(),flush=True)
    accession={"source_after":digest(source_restored),"rocket_after":digest(rocket_debited),
               "from":pending.name,"global_quantity":1}
    durable_write(back/"accepted.json",json.dumps(accession,sort_keys=True).encode()+b"\n")
    flush_directory(back)
    with (a.root/"LOCK").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if (a.root/"CURRENT").read_text().strip()!=pending.name:
            raise ValueError("Generation or ownership changed before returning")
        if flash_bytes(se)!=source_restored or flash_bytes(rt)!=rocket_debited:
            raise ValueError("Private round-trip outputs changed before commit")
        pointer=a.root/".CURRENT-return"
        durable_write(pointer,(token+"\n").encode())
        os.replace(pointer,a.root/"CURRENT")
        flush_directory(a.root)
    print("PASS_XGBA_WHOLE_ROCKET_NATIVE_ROUNDTRIP source_restored_byte_exact=1 global_potion=1 "
          "source_potion=1 rocket_potion=0 separate_cold_continue=2",flush=True)


if __name__=="__main__": main()
