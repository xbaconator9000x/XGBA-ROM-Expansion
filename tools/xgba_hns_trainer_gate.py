#!/usr/bin/env python3
"""Audit directly evidenced single-trainer roots near Goldenrod in H&S 2.0.6.

Does not use an H&S trainer ID as a foreign engine trainer ID. It describes
the next compatibility gate, not a battle implementation.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import struct

from xgba_hns_goldenrod_preflight import SOURCE, MAP_TABLE, BinaryMapDiscovery, checked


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
