"""Extract the source-verified native Route 35 trainer into private pages."""
from pathlib import Path
import argparse
import hashlib
import json
import struct
import tempfile
import subprocess

from xgba_hns_trainer_gate import BRYAN_ID, scan
from xgba_hns_route35_preflight import ROUTE, bryan_object_art
from xgba_hns_goldenrod_preflight import BinaryMapDiscovery, SOURCE, MAP_TABLE, checked, pointer, words
from xgba_tre_scene_preflight import smol_extent

PORTRAIT_TABLE_ENTRY=0x7125AC
PORTRAIT_OFFSET=0x753D84
PALETTE_OFFSET=0x753D64
PORTRAIT_SHA256="6ad935c9c6139b0de7dd6584b8ae788701948b55603333d1716570b4ded8215a"


def extract(source,decoder):
    audit=scan(source)["selected_battle"]
    root=audit["source_root"]["script_offset"]
    if audit["source_battle_portrait_id"]!=4 or any(
        not m["source_uses_default_moves"] or m["source_held_item"] for m in audit["party"]):
        raise ValueError("Route 35 source uses an unadapted trainer capability")
    rom=BinaryMapDiscovery(source)
    source_map,= (m for m in rom._candidate(MAP_TABLE,0,allow_null_slots=True)["maps"]
                 if (m["group"],m["map"])==ROUTE)
    t=checked(rom,PORTRAIT_TABLE_ENTRY,16)
    if struct.unpack("<IHHII",t)!=(0x08000000+PORTRAIT_OFFSET,2048,4,0x08000000+PALETTE_OFFSET,4):
        raise ValueError("Route 35 portrait table record drift")
    size,count=smol_extent(*struct.unpack("<II",checked(rom,PORTRAIT_OFFSET,8)))
    if count!=2048: raise ValueError("Unsupported Route 35 portrait size")
    with tempfile.TemporaryDirectory() as tmp:
        i,o=Path(tmp)/"portrait.smol",Path(tmp)/"portrait.4bpp"
        i.write_bytes(checked(rom,PORTRAIT_OFFSET,size))
        subprocess.run([str(decoder),"-d",str(i),str(o)],check=True,timeout=15,capture_output=True)
        pic=o.read_bytes()
    if hashlib.sha256(pic).hexdigest()!=PORTRAIT_SHA256:
        raise ValueError("Portrait bytes do not match original native LCD OBJ")
    pal=checked(rom,PALETTE_OFFSET,32)
    if any(v&0x8000 for v in words(pal)):raise ValueError("Illegal source palette")
    script=checked(rom,root,13)
    if script[:5]!=b"\x5c\x04\0"+struct.pack("<H",BRYAN_ID):
        raise ValueError("Unexpected native route script")
    remarks=[]
    for offset in (5,9):
        buf=checked(rom,pointer(rom,root+offset,128),128)
        e=buf.index(255)
        if not e:raise ValueError("Empty native trainer remark")
        remarks.append(buf[:e+1].ljust(128,b"\xff"))
    return dict(field=bryan_object_art(rom,source_map),text=b"".join(remarks),portrait=pic+pal), audit


def save(source,decoder,destination):
    pages,audit=extract(source,decoder)
    destination.mkdir(parents=True,exist_ok=False)
    rows=[]
    for k,b in pages.items():
        name=k+".bin"
        (destination/name).write_bytes(b)
        rows.append(dict(id=f"hns.route35.bryan.{k}.00",length=len(b),file=name,
                         sha256=hashlib.sha256(b).hexdigest()))
    (destination/"private-manifest.json").write_text(json.dumps(dict(
        source_sha256=SOURCE.rom_sha256, source_map=ROUTE, trainer=BRYAN_ID, audit=audit,pages=rows),indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("source","decoder","destination"):p.add_argument(arg,type=Path)
    a=p.parse_args()
    save(a.source.resolve(),a.decoder.resolve(),a.destination.resolve())
