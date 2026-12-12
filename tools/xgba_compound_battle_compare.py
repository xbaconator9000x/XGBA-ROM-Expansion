#!/usr/bin/env python3
"""Verify identical native compound battle frames after relocating one page."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from xgba_compound_battle import PREFIX, PAGE_DIGESTS

PAGE = PREFIX+"front.01"
FAR = 136*1024*1024+256
SEEK = re.compile(r"^PASS_XGBA_COMPOUND_FRONT_SEEK id=(\S+) offset=(\d+) size=(\d+) "
                  r"complete_guest_reads_since_preflight=(\d+) exact_oam=1$",re.M)
FRAME = re.compile(r"rocket-record-(\d{4})\.png\Z")


def session(directory):
    manifest=json.loads((directory/"runtime-sidecar.json").read_text())
    log=(directory/"run.log").read_text()
    matching=SEEK.findall(log)
    if len(matching)!=1 or matching[0][0]!=PAGE or "cold PASS_XGBA_TRE_COLD_CONTINUE" not in log:
        raise ValueError("Incomplete native front seek and cold save witness")
    offset,length,reads=map(int,matching[0][1:])
    page,=(r for r in manifest["resources"] if r["id"]==PAGE)
    if (offset,length,page["sha256"])!=(page["offset"],4128,PAGE_DIGESTS["front.01"]) or reads<2:
        raise ValueError("Live result disagrees with authenticated page placement")
    pack=directory/manifest["data_file"]
    with pack.open("rb") as f:
        f.seek(offset)
        if hashlib.sha256(f.read(length)).hexdigest()!=page["sha256"]:
            raise ValueError("Packed original front failed authentication")
    paths=sorted((int(m[1]),p) for p in directory.glob("rocket-record-*.png")
                 if (m:=FRAME.fullmatch(p.name)))
    clip=re.findall(r"^PASS_XGBA_COMPOUND_BATTLE .* clip=0:(\d+)$",log,re.M)
    # The native log's end tick is integer-divided by 5. An incomplete
    # final interval still has its initial physical LCD sample.
    if (len(clip)!=1 or len(paths) not in (int(clip[0]),int(clip[0])+1)
        or [i for i,_ in paths]!=list(range(len(paths)))):
        raise ValueError("Missing or extra physical LCD captures")
    return manifest,offset,length,reads,pack.stat().st_size,[p for _,p in paths]


def compare(near_dir, far_dir):
    from PIL import Image
    n,no,nl,nr,ns,nframes=session(near_dir)
    f,fo,fl,fr,fs,fframes=session(far_dir)
    if (n["source_identity"] != f["source_identity"] or not 0<ns<128*1024*1024
        or no>=128*1024*1024 or fo!=FAR or fo+fl!=fs or nl!=fl or nr!=fr):
        raise ValueError("Unexpected seek offset, source, pack size, or read count")
    # Storage offsets of unrelated entries can shift when the selected
    # front page is removed from its former position; payloads may not.
    semantic=lambda manifest: {r["id"]:(r["length"],r["sha256"]) for r in manifest["resources"]}
    if semantic(n)!=semantic(f) or len(nframes)!=len(fframes):
        raise ValueError("Near and far provider payloads or frame counts differ")
    digest=hashlib.sha256()
    changed=[]
    for i,(a,b) in enumerate(zip(nframes,fframes)):
        with Image.open(a) as x, Image.open(b) as y:
            if x.size!=(240,160) or y.size!=(240,160):
                raise ValueError("SDL output wasn't native-size LCD")
            av=x.convert("RGB").tobytes(); bv=y.convert("RGB").tobytes()
        digest.update(av)
        if av!=bv: changed.append(i)
    if changed:
        raise ValueError(f"{len(changed)} native LCD frames differ, first indices {changed[:10]}")
    return (f"PASS_XGBA_NATIVE_COMPOUND_FAR near_offset={no} far_offset={fo} "
            f"pack_bytes={ns},{fs} reads={nr},{fr} page_bytes={fl} "
            f"exact_lcd_frames={len(nframes)} lcd_sequence_sha256={digest.hexdigest()}")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("near",type=Path)
    ap.add_argument("far",type=Path)
    args=ap.parse_args()
    print(compare(args.near,args.far))
