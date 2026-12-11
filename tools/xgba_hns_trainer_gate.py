#!/usr/bin/env python3
"""Audit directly evidenced single-trainer roots near Goldenrod in H&S 2.0.6.

Does not use an H&S trainer ID as a foreign engine trainer ID. It describes
the next compatibility gate, not a battle implementation.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct

from xgba_hns_goldenrod_preflight import SOURCE, MAP_TABLE, BinaryMapDiscovery, checked

TRAINER_TABLE=0x4C9CA4
TRAINER_RECORD=52
MON_RECORD=36
BRYAN_ID=31


def single_trainer_head(raw, resolve, text_reader):
    if len(raw)!=13 or raw[:3]!=b"\x5c\x04\0":
        return None
    trainer, intro, defeat=struct.unpack_from("<HII",raw,3)
    if not trainer or not resolve(intro) or not resolve(defeat):
        raise ValueError("H&S trainer or dialogue pointer invalid")
    a,b=map(text_reader,(intro,defeat))
    if not a or not b or a[-1]!=255 or b[-1]!=255:
        raise ValueError("H&S trainer dialogue did not terminate in its allowed window")
    return trainer


def decode_bryan(rom, roots):
    hit, = [r for r in roots if r["map"]==[0,17] and r["source_object"]==2
            and tuple(r["xy"])==(18,41) and r["source_trainer_id"]==BRYAN_ID]
    record=checked(rom,TRAINER_TABLE+BRYAN_ID*TRAINER_RECORD,TRAINER_RECORD)
    count=record[19]
    if (count,record[7:13],record[6])!=(3,bytes.fromhex("bcccd3bbc8ff"),4):
        raise ValueError("Original Route35 trainer record identity changed")
    pointer=rom.pointer(struct.unpack_from("<I",record,36)[0],count*MON_RECORD)
    if pointer is None:
        raise ValueError("Original Route35 trainer party pointer invalid")
    original=checked(rom,pointer,count*MON_RECORD)
    party=[]
    for i in range(count):
        m=original[i*MON_RECORD:(i+1)*MON_RECORD]
        default_moves=not any(words for words in struct.unpack_from("<4H",m,12))
        party.append(dict(source_species=struct.unpack_from("<H",m,20)[0],
                          level=m[26],source_held_item=struct.unpack_from("<H",m,22)[0],
                          source_uses_default_moves=default_moves))
    if [(m["source_species"],m["level"]) for m in party]!=[(198,23),(16,16),(17,18)]:
        raise ValueError("Original Route35 trainer party is not the checked roster")
    return dict(source_root=hit,source_trainer_header_sha256=hashlib.sha256(record).hexdigest(),
                source_roster_sha256=hashlib.sha256(original).hexdigest(),party=party,
                source_battle_portrait_id=record[6],native_battle_verified=False)


def scan(path):
    rom=BinaryMapDiscovery(path)
    if rom.digest!=SOURCE.rom_sha256:
        raise ValueError("Need the exact original H&S v2.0.6 source")
    tables=rom._candidate(MAP_TABLE,0,allow_null_slots=True)
    m,=(x for x in tables["maps"] if (x["group"],x["map"])==(0,4))
    if m["connection_count"]!=2:
        raise ValueError("Unexpected Goldenrod connection graph")
    near=[]
    for i in range(m["connection_count"]):
        direction,off,g,number=struct.unpack("<B3xiBB2x",checked(rom,m["connection_array_offset"]+12*i,12))
        if direction not in (1,2):
            raise ValueError("Expected direct north/south connection")
        near.append((g,number))
    result=dict(scope="Original directly decoded nearby single-trainer roots",connections=near,candidates=[])
    def text(addr):
        start=rom.pointer(addr)
        if start is None:return b""
        end=rom.data.find(b"\xff",start,min(start+512,rom.size))
        return rom.data[start:end+1] if end>=start else b""
    for route in (r for r in tables["maps"] if (r["group"],r["map"]) in near):
        for j in range(route["object_count"]):
            record=checked(rom,route["event_array_offsets"][0]+24*j,24)
            root=rom.pointer(struct.unpack_from("<I",record,16)[0],13)
            if root is None:continue
            original_id=single_trainer_head(checked(rom,root,13),rom.pointer,text)
            if original_id:
                result["candidates"].append(dict(map=[route["group"],route["map"]],source_object=record[0],
                     xy=struct.unpack_from("<hh",record,4),source_trainer_id=original_id,script_offset=root))
    result["selected_battle"]=decode_bryan(rom,result["candidates"])
    result["not_yet_bound"]=["original trainer party and tactics", "original battle graphics",
        "native trainer defeat flag", "native two-way crossing with the attached route"]
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("report",type=Path)
    a=p.parse_args()
    out=scan(a.source);a.report.write_text(json.dumps(out,indent=2)+"\n")
    print(f'{len(out["candidates"])} direct single battles across {len(out["connections"])} original nearby routes')
