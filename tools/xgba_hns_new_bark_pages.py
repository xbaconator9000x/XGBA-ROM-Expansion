"""Private, version-pinned New Bark Town and Elm assets for the campaign fixture."""
from __future__ import annotations

import hashlib
from pathlib import Path
import struct
import tempfile

from xgba_hns_goldenrod_preflight import (
    BinaryMapDiscovery, SOURCE, MAP_TABLE, GFX_TABLE, checked, pointer,
    remap_layers, source_tileset, words,
)

PREFIX = "hns.newbark"
DIMENSIONS = (30, 39)
SOURCE_LAYOUT = 965
ELM_PARTS = (1, 0, 2, 6, 3, 498)
ELM_PALETTE = 0x5037F0


def elm_resource(rom, tree):
    grp, room, local_id, x, y, gfx = ELM_PARTS
    lab, = (m for m in tree["maps"] if (m["group"],m["map"])==(grp,room))
    base = lab["event_array_offsets"][0]
    if base is None or lab["object_count"]!=7:
        raise ValueError("Pinned H&S laboratory object table drift")
    want = []
    for n in range(lab["object_count"]):
        record = checked(rom,base+n*24,24)
        if record[0] == local_id:
            want.append(record)
    if len(want) != 1 or struct.unpack_from("<H",want[0],1)[0]!=gfx or struct.unpack_from("<hh",want[0],4)!=(x,y):
        raise ValueError("Pinned lab Elm object identity drift")
    obj = pointer(rom,GFX_TABLE+gfx*4,36)
    _,tag,_,size,width,height = struct.unpack("<6H",checked(rom,obj,12))
    if (tag,size,width,height)!=(0x1178,256,16,32):
        raise ValueError("Pinned lab Elm sprite descriptor drift")
    table = pointer(rom,obj+28,72)
    frames = []
    for i in range(9):
        record = table+8*i
        if struct.unpack("<I",checked(rom,record+4,4))[0]!=size:
            raise ValueError("Pinned Elm frame size changed")
        frames.append(checked(rom,pointer(rom,record,size),size))
    if struct.unpack("<I",checked(rom,ELM_PALETTE+4,4))[0]!=tag:
        raise ValueError("Pinned Elm palette tag drift")
    palette = checked(rom,pointer(rom,ELM_PALETTE,32),32)
    if any(v&0x8000 for v in words(palette)):
        raise ValueError("Pinned Elm palette is not BGR555")
    return b"".join(frames)+palette


def build_pages(rom_path, decoder):
    rom = BinaryMapDiscovery(rom_path)
    if rom.digest != SOURCE.rom_sha256:
        raise ValueError("Need the exact original H&S v2.0.6 ROM")
    tree = rom._candidate(MAP_TABLE,0,allow_null_slots=True)
    if not tree or tree["map_count"]!=560:
        raise ValueError("Pinned H&S map table drift")
    m, = (r for r in tree["maps"] if (r["group"],r["map"])==(0,0))
    if (m["width"],m["height"],m["original_layout_id"])!=(*DIMENSIONS,SOURCE_LAYOUT):
        raise ValueError("Pinned original New Bark map identity changed")
    with tempfile.TemporaryDirectory() as tmp:
        p = source_tileset(rom,m["primary_tileset_offset"],decoder,Path(tmp),640,0x082239b5)
        q = source_tileset(rom,m["secondary_tileset_offset"],decoder,Path(tmp),384,0,
                           definition_count=144,palette_bytes=416)
    grid,border,layers,_ = remap_layers(
        checked(rom,m["map_grid_offset"],m["map_grid_bytes"]),checked(rom,m["border_offset"],8),
        (p[2],q[2]),(p[3],q[3]),width=DIMENSIONS[0],height=DIMENSIONS[1])
    tiles=p[0]+q[0]
    return dict(grid=grid,border=border,layers=layers,palette=p[1][:7*32]+q[1][7*32:13*32],
                primary=tiles[:16384],secondary=tiles[16384:],elm=elm_resource(rom,tree))


def append_pages(rom_path, decoder, sidecar, layout, resources):
    for role,data in build_pages(rom_path,decoder).items():
        if not 0<len(data)<=16384:
            raise ValueError("New Bark asset exceeds a native provider page")
        with sidecar.open("ab") as stream:
            offset=stream.tell()
            stream.write(data)
        entry=dict(id=f"{PREFIX}.{role}.00",offset=offset,length=len(data),sha256=hashlib.sha256(data).hexdigest())
        resources.append(entry)
        if role in ("grid","primary","secondary"):
            suffix=dict(grid="m",primary="p",secondary="s")[role]
            resources.append(dict(entry,id=f"rhh.{suffix}.{layout:04x}.00"))
