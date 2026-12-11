#!/usr/bin/env python3
"""Extract Firebreather Sajadi's native Burned Tower encounter privately."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from xgba_tre_scene_preflight import (
    BinaryMapDiscovery, SOURCE_HASH, MAP_TABLE, DONOR_GFX_TABLE, GROUP, MAP,
    checked, smol_extent,
)
from xgba_hns_goldenrod_preflight import pointer, words

TRAINER = 751
ROSTER = ((126,72),(219,73),(110,73),(126,74))
PIC = 0x87ca44
PALETTE = PIC-32
PORTRAIT_SHA = "2216c50e8556bb8b114bf37258ec2e002d5f85098f764cf35904efbdeae68659"


def verified_roster(rom):
    if rom.digest != SOURCE_HASH:
        raise ValueError("Need the exact Team Rocket Edition donor")
    desc=0x50e9b8+48*TRAINER
    data=checked(rom,desc,48)
    if data[15:22]!=bytes.fromhex("cdbbc4bbbeff00") or data[28]!=4 or data[14]!=165:
        raise ValueError("Original Sajadi trainer record changed")
    roster=checked(rom,pointer(rom,desc,144),144)
    for i, (sp,lv) in enumerate(ROSTER):
        entry=roster[36*i:36*(i+1)]
        if struct.unpack_from("<H",entry,20)[0]!=sp or entry[26]!=lv or any(entry[12:20]+entry[22:26]):
            raise ValueError("Unsupported original move/item/species data")
    return roster


def pack(source, decoder):
    rom = BinaryMapDiscovery(source)
    if rom.digest != SOURCE_HASH:
        raise ValueError("Sajadi requires exact Team Rocket Edition English 3.06")
    rows = rom._candidate(MAP_TABLE,0,allow_null_slots=True)["maps"]
    m, = [m for m in rows if (m["group"],m["map"])==(GROUP,MAP)]
    obj=checked(rom,m["event_array_offsets"][0]+3*24,24)
    if (obj[0],struct.unpack_from("<H",obj,1)[0],struct.unpack_from("<hh",obj,4))!=(4,0x175,(1,10)):
        raise ValueError("Original trainer NPC identity changed")
    script=pointer(rom,m["event_array_offsets"][0]+3*24+16,13)
    header=checked(rom,script,13)
    if header[:5]!=bytes((0x5c,4,0,TRAINER&255,TRAINER>>8)):
        raise ValueError("Original trainer battle script changed")
    dialogue=[]
    for po in (5,9):
        t=pointer(rom,script+po,128)
        raw=checked(rom,t,128)
        e=raw.index(255)
        if e==0:raise ValueError("Missing original battle dialogue")
        dialogue.append(raw[:e+1].ljust(128,b"\xff"))
    verified_roster(rom)
    data_at=pointer(rom,DONOR_GFX_TABLE+4*0x175,36)
    _,tag,_,size,w,h=struct.unpack("<6H",checked(rom,data_at,12))
    if (tag,size,w,h)!=(0x1133,256,16,32):
        raise ValueError("Sajadi's field graphic definition changed")
    sprites=pointer(rom,data_at+28,72)
    if any(struct.unpack_from("<I",checked(rom,sprites+i*8,8),4)[0]!=size for i in range(9)):
        raise ValueError("Sajadi's field frame size changed")
    field=b"".join(checked(rom,pointer(rom,sprites+i*8,size),size) for i in range(9))
    pal_record=0x5c2bbc
    if checked(rom,pal_record+4,4)!=struct.pack("<I",tag):
        raise ValueError("Original trainer palette record changed")
    field+=checked(rom,pointer(rom,pal_record,32),32)
    span,size=smol_extent(*struct.unpack("<II",checked(rom,PIC,8)))
    if size!=2048:raise ValueError("Original battle art is not a 64x64 4bpp frame")
    with tempfile.TemporaryDirectory() as tmp:
        src,dst=Path(tmp)/"s.smol",Path(tmp)/"s.4bpp"
        src.write_bytes(checked(rom,PIC,span))
        subprocess.run([str(decoder),"-d",str(src),str(dst)],check=True,timeout=15,capture_output=True)
        pic=dst.read_bytes()
    if len(pic)!=size or hashlib.sha256(pic).hexdigest()!=PORTRAIT_SHA:
        raise ValueError("Source-derived art did not match exact original native mGBA OBJ")
    palette=checked(rom,PALETTE,32)
    if any(w&0x8000 for w in words(palette+field[-32:])):
        raise ValueError("Invalid RGB555 palette")
    return {"field":field,"text":b"".join(dialogue),"portrait":pic+palette}


def save(source, decoder, out):
    pages=pack(source,decoder)
    out.mkdir(parents=True,exist_ok=False)
    manifest=[]
    for key,data in pages.items():
        name=key+".bin"
        (out/name).write_bytes(data)
        manifest.append(dict(id=f"tre.burned.sajadi.{key}.00",file=name,length=len(data),
                             sha256=hashlib.sha256(data).hexdigest()))
    (out/"private-manifest.json").write_text(json.dumps(
        dict(source_hash=SOURCE_HASH,source_map=[8,2],trainer=TRAINER,roster=ROSTER,pages=manifest),
        indent=2)+"\n")
    print("Original Burned Tower trainer: Sajadi, 4 Pokémon, ROM portrait matches donor native OBJ")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("source","decoder","output"):p.add_argument(n,type=Path)
    a=p.parse_args()
    save(a.source.resolve(),a.decoder.resolve(),a.output.resolve())
