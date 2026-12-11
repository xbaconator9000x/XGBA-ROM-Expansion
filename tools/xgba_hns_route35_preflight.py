#!/usr/bin/env python3
"""Read the real Goldenrod -> gatehouse -> Route 35 path from a private donor.

Exports bounded map pages only; no donor scripts are executed or embedded.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import tempfile

from xgba_hns_goldenrod_preflight import (
    BinaryMapDiscovery, SOURCE, MAP_TABLE, GFX_TABLE, OBJ_PALETTE, TILE_BYTES,
    checked, pointer, remap_layers, source_tileset, words,
)

GOLDENROD, GATE, ROUTE = (0, 4), (22, 6), (0, 17)
MAPS = {GOLDENROD: (58, 46, 891), GATE: (15, 12, 874), ROUTE: (40, 49, 1021)}
NAMES = dict(zip(MAPS, ("goldenrod", "route35gate", "route35")))


def read_warps(rom, m):
    addr = m["event_array_offsets"][1]
    return [struct.unpack("<hhBBBB", checked(rom, addr+8*i, 8))
            for i in range(m["warp_count"])]


def verify_path(warps, grids):
    gold, gate, route = (warps[m] for m in MAPS)
    # Source fields are x, y, elevation, destination warp/map/group.
    if gold[:2] != [(33, 7, 0, 0, 6, 22), (34, 7, 0, 0, 6, 22)] or \
       gate != [(7, 9, 0, 0, 4, 0), (7, 1, 0, 0, 17, 0)] or \
       route[:2] != [(13, 48, 0, 1, 6, 22), (14, 48, 0, 1, 6, 22)]:
        raise ValueError("Original gatehouse warp layout changed")
    south, north = map(words, (grids[GOLDENROD], grids[ROUTE]))
    if any(not ((south[x] | north[48*40+x-20]) & 0xc00) for x in range(20, 58)):
        raise ValueError("Unexpected open direct Goldenrod/Route 35 seam")


def bryan_object_art(rom, m):
    record = checked(rom, m["event_array_offsets"][0]+24, 24)
    object_id, gfx = record[0], struct.unpack_from("<H", record, 1)[0]
    if (object_id, gfx, struct.unpack_from("<hh", record, 4)) != (2, 440, (18, 41)):
        raise ValueError("Bryan's original object identity changed")
    info = pointer(rom, GFX_TABLE + gfx*4, 36)
    _, tag, _, size, w, h = struct.unpack("<6H", checked(rom, info, 12))
    if (tag,size,w,h) != (0x1172,256,16,32):
        raise ValueError("Bryan's object graphics descriptor changed")
    table = pointer(rom, info+28, 72)
    frames = []
    for i in range(9):
        rec = table+i*8
        if struct.unpack("<I", checked(rom, rec+4, 4))[0] != size:
            raise ValueError("Bryan's object frame width changed")
        frames.append(checked(rom,pointer(rom,rec,size),size))
    pal_record = OBJ_PALETTE-8
    if checked(rom, pal_record+4, 4) != struct.pack("<I", tag):
        raise ValueError("Bryan's object palette tag changed")
    colour = checked(rom,pointer(rom,pal_record,32),32)
    if any(v & 0x8000 for v in words(colour)):
        raise ValueError("Invalid source RGB555 object palette")
    return b"".join(frames)+colour


def pack(rom_path, decoder):
    rom=BinaryMapDiscovery(rom_path)
    if rom.digest != SOURCE.rom_sha256:
        raise ValueError("Need the exact original H&S v2.0.6 source")
    discovered=rom._candidate(MAP_TABLE,0,allow_null_slots=True)
    selected={(m["group"],m["map"]):m for m in discovered["maps"]
              if (m["group"],m["map"]) in MAPS}
    grids, borders, warps = {}, {}, {}
    for key, dims in MAPS.items():
        m=selected[key]
        if (m["width"],m["height"],m["original_layout_id"]) != dims:
            raise ValueError("Original gatehouse route dimensions or layout changed")
        grids[key]=checked(rom,m["map_grid_offset"],m["map_grid_bytes"])
        borders[key]=checked(rom,m["border_offset"],8)
        warps[key]=read_warps(rom,m)
    verify_path(warps,grids)
    for key, expected in ((GOLDENROD,(2,20,*ROUTE)), (ROUTE,(1,-20,*GOLDENROD))):
        m=selected[key]
        if expected not in [struct.unpack("<B3xiBB2x",checked(
            rom,m["connection_array_offset"]+i*12,12)) for i in range(m["connection_count"])]:
            raise ValueError("Original two-way map connection changed")
    shared=sorted({v & 1023 for k in (GOLDENROD, ROUTE) for v in words(grids[k]+borders[k])})
    pages={}
    hashes={}
    cap=512*TILE_BYTES
    decoded={}
    for key, dims in MAPS.items():
        m=selected[key]
        inside=key==GATE
        offsets=(m["primary_tileset_offset"],m["secondary_tileset_offset"])
        if not inside and key==ROUTE and offsets not in decoded:
            raise ValueError("Route 35 no longer shares Goldenrod's tilesets")
        if offsets not in decoded:
            with tempfile.TemporaryDirectory() as tmp:
                p=source_tileset(rom, offsets[0],decoder,Path(tmp),640,0 if inside else 0x082239b5)
                q=source_tileset(rom,offsets[1],decoder,Path(tmp),384,0,
                                 **(dict(definition_count=198,palette_bytes=416) if inside else {}))
            decoded[offsets]=(p,q)
        p,q=decoded[offsets]
        grid,border,layers,keys=remap_layers(grids[key],borders[key],(p[2],q[2]),(p[3],q[3]),
                                     width=dims[0],height=dims[1],shared_ids=None if inside else shared)
        area=NAMES[key]
        pages[area+".grid"]=grid
        pages[area+".border"]=border
        if key != ROUTE:
            # Either outdoor map can reference the same tile IDs and lease the same pages.
            bank=area if inside else "johto_outdoor"
            gfx=p[0]+q[0]
            pages.update({bank+".layers":layers,bank+".primary":gfx[:cap],bank+".secondary":gfx[cap:],
                          bank+".palette":p[1][:7*32]+q[1][7*32:13*32]})
        hashes[area]=dict(source_layout=dims[2],dimensions=list(dims[:2]),dictionary_entries=len(keys))
    pages["route35.npc"]=bryan_object_art(rom,selected[ROUTE])
    return pages, dict(source_sha256=rom.digest,areas=hashes,shared_outdoor_metatiles=len(shared),
      original_warps={NAMES[k]:warps[k][:2] for k in MAPS},direct_edge_walkable=False,
      original_outdoor_connections=[(2,20,*ROUTE),(1,-20,*GOLDENROD)],
      native_transition_verified=False,native_battle_verified=False)


def save(rom, decoder, output):
    pages, meta=pack(rom,decoder)
    if any(not 0 < len(data) <= 16384 for data in pages.values()):
        raise ValueError("Route 35 provider page exceeded lease")
    output.mkdir(parents=True,exist_ok=False)
    manifest=[]
    for name,data in pages.items():
        field=name+".bin"
        (output/field).write_bytes(data)
        manifest.append(dict(file=field,id="hns."+name+".00",length=len(data),
                             sha256=hashlib.sha256(data).hexdigest()))
    (output/"private-manifest.json").write_text(json.dumps(dict(meta,pages=manifest),indent=2)+"\n")
    return meta


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("private_rom",type=Path)
    p.add_argument("decoder",type=Path)
    p.add_argument("private_output",type=Path)
    a=p.parse_args()
    out=save(a.private_rom.resolve(),a.decoder.resolve(),a.private_output.resolve())
    print(f"Goldenrod -> gatehouse -> Route 35: {out['shared_outdoor_metatiles']} shared outdoor metatiles")
