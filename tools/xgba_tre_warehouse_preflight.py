#!/usr/bin/env python3
"""Private look at the first controllable TRE English 3.06 map.

Only stage static resources and bounded event data. Do not execute donor code,
reinterpret flags as Emerald's, or imply the secondary animation is ported.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import hashlib
import json
import struct
import tempfile

from xgba_tre_scene_preflight import (
    BinaryMapDiscovery, MAP_TABLE, SOURCE_HASH, checked, tileset,
)
from xgba_r37_script_graph import _one

GROUP, MAP, LAYOUT = 34, 58, 832
WIDTH, HEIGHT = 24, 21
SPAWN = (2, 6)
NORTH = (2, 5)
SECONDARY_ANIMATION = 0x081B5BB5
NPC_GFX = {0xFE, 0x1CF, 0x176, 0x17C, 0x1D0, 0x3B}


def digest(b):
    return hashlib.sha256(b).hexdigest()


def ptr(rom, address, size=1):
    value = rom.pointer(address, size)
    if value is None:
        raise ValueError("Pinned warehouse resource pointer is out of range")
    return value


def north_guard(rom, m):
    base = m["event_array_offsets"][2]
    rows = struct.iter_unpack("<hhB xHH xxI", checked(rom, base, 8 * 16))
    x, y, elevation, var, value, script = next(row for row in rows if row[:2] == NORTH)
    if (x, y, elevation, var, value) != (2, 5, 0, 0x40F7, 0):
        raise ValueError("Unexpected donor trigger condition")
    start = off = ptr(rom, script)
    args = []
    for expected in ("lock", "faceplayer", "compare_var_to_value", "goto_if",
                     "applymovement", "waitmovement", "loadword", "callstd", "release", "end"):
        cmd = _one(rom.data, off)
        if cmd is None or cmd.get("name") != expected:
            raise ValueError("Unexpected source event opcode")
        args.append(cmd["args"])
        off += cmd["size"]
    if args[2] != [var, value] or args[4][0] != 255 or args[6][0] != 0 or args[7] != [4]:
        raise ValueError("Warehouse script no longer matches its bounded role")
    move = ptr(rom, args[4][1])
    end = rom.data.find(bytes((0xFE,)), move, move + 24)
    txt = ptr(rom, args[6][1])
    stop = rom.data.find(bytes((0xFF,)), txt, txt + 96)
    if end <= move or stop <= txt:
        raise ValueError("Unterminated source field command")
    return {"north.text": checked(rom, txt, stop - txt + 1),
            "north.motion": checked(rom, move, end - move + 1),
            "north.script": checked(rom, start, off - start)}, {"offset": start, "source_var": var, "equals": value}


def export(rom_path, decoder, out):
    rom = BinaryMapDiscovery(rom_path)
    if rom.digest != SOURCE_HASH:
        raise ValueError("Expected pinned TRE English 3.06")
    d = rom._candidate(MAP_TABLE, 0, allow_null_slots=True)
    if not d or d["map_count"] != 1778:
        raise ValueError("Unexpected donor map table")
    m, = [q for q in d["maps"] if (q["group"], q["map"]) == (GROUP, MAP)]
    if (m["width"], m["height"], m["original_layout_id"], m["object_count"],
        m["coordinate_event_count"], m["connection_count"]) != (WIDTH, HEIGHT, LAYOUT, 24, 8, 0):
        raise ValueError("Warehouse layout or roster changed")
    objects = checked(rom, m["event_array_offsets"][0], 24 * 24)
    gfx = {struct.unpack_from("<H", objects, 24 * i + 1)[0] for i in range(24)}
    if gfx != NPC_GFX:
        raise ValueError("Unexpected source warehouse NPC graphics IDs")
    descriptors = {q[k] for q in d["maps"] for k in ("primary_tileset_offset", "secondary_tileset_offset")}
    boundaries = set(descriptors)
    for at in descriptors:
        for v in struct.unpack_from("<5I", checked(rom, at, 24), 4):
            off = rom.pointer(v)
            if off is not None:
                boundaries.add(off)
    with tempfile.TemporaryDirectory() as tmp:
        banks = {"primary": tileset(rom, m["primary_tileset_offset"], decoder, Path(tmp), boundaries),
                 "secondary": tileset(rom, m["secondary_tileset_offset"], decoder, Path(tmp), boundaries,
                                      expected_animation=SECONDARY_ANIMATION)}
    if tuple(len(banks[k]["tiles.4bpp"]) for k in ("primary", "secondary")) != (20480, 12288):
        raise ValueError("Warehouse tile-bank sizes changed")
    event, guard = north_guard(rom, m)
    payloads = {"object.records": objects, **event,
                "map.grid": checked(rom, m["map_grid_offset"], WIDTH * HEIGHT * 2),
                "map.border": checked(rom, m["border_offset"], 8)}
    for name, bank in banks.items():
        payloads.update({f"{name}.{key}": value for key, value in bank.items()})
    if out.exists() and any(out.iterdir()):
        raise ValueError("Use a fresh private output directory")
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    for name, data in sorted(payloads.items()):
        for number, pos in enumerate(range(0, len(data), 16384)):
            piece = data[pos:pos + 16384]
            filename = f"{name}.{number:02x}"
            (out / filename).write_bytes(piece)
            manifest.append({"file": filename, "length": len(piece), "sha256": digest(piece)})
    proof = {"source_sha256": rom.digest, "group": GROUP, "map": MAP, "layout": LAYOUT,
             "dimensions": [WIDTH, HEIGHT], "spawn": list(SPAWN), "npc_graphics_ids": sorted(gfx),
             "north_guard": guard, "secondary_animation": "not ported",
             "native_execution": "not tested by extractor", "private": True, "pages": manifest}
    (out / "private-warehouse-proof.json").write_text(json.dumps(proof, indent=2) + "\n")
    return proof


def pack_world(rom_path, decoder, private_root, sidecar, layout, resources):
    """Validate byte identities and repack static metatiles into the shared slot."""
    report = export(rom_path, decoder, private_root)
    data={}
    for row in report["pages"]:
        filename=row["file"]
        block=(private_root/filename).read_bytes()
        if len(block)!=row["length"] or digest(block)!=row["sha256"]:
            raise ValueError("Warehouse private page changed")
        name=filename.rsplit(".",1)[0]
        data[name]=data.get(name,b"")+block
    grid,border=data["map.grid"],data["map.border"]
    ids=sorted({x&1023 for x, in struct.iter_unpack("<H",grid+border)})
    if len(ids)!=91 or data["north.motion"]!=bytes((8,254)):
        raise ValueError("Warehouse metatile or movement ABI drift")
    lookup={v:i for i,v in enumerate(ids)}
    def packed(src):
        return b"".join(struct.pack("<H",(v&0xfc00)|lookup[v&1023])
                        for v, in struct.iter_unpack("<H",src))
    words=bytearray()
    for idx in ids:
        bank="primary" if idx<640 else "secondary"
        defs=data[f"{bank}.metatiles.bin"]
        offset=(idx if idx<640 else idx-640)*24
        part=defs[offset:offset+24]
        if len(part)!=24 or any(v>>12>=13 for v, in struct.iter_unpack("<H",part)):
            raise ValueError("Warehouse unsupported layer or palette reference")
        words.extend(part)
    tiles=data["primary.tiles.4bpp"]+data["secondary.tiles.4bpp"]
    pal=data["primary.palettes.gbapal"][:192]+data["secondary.palettes.gbapal"][192:]
    blobs={"grid":packed(grid),"border":packed(border),"layers":bytes(words).ljust(512*24,b"\0"),
           "primary":tiles[:16384],"secondary":tiles[16384:],"palette":pal,
           "north_text":data["north.text"].ljust(96,b"\xff")}
    with sidecar.open("ab") as stream:
        for key,block in blobs.items():
            offset=stream.tell()
            stream.write(block)
            row={"id":f"tre.warehouse.{key}.00","offset":offset,
                 "length":len(block),"sha256":digest(block)}
            resources.append(row)
            alias={"grid":"m","primary":"p","secondary":"s"}.get(key)
            if alias:
                resources.append(dict(row,id=f"rhh.{alias}.{layout:04x}.00"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--rom", type=Path, required=True)
    cli.add_argument("--decoder", type=Path, required=True)
    cli.add_argument("--private-out", type=Path, required=True)
    a = cli.parse_args()
    proof = export(a.rom.resolve(), a.decoder.resolve(), a.private_out.resolve())
    print(json.dumps({k: v for k, v in proof.items() if k != "pages"}, indent=2))


if __name__ == "__main__":
    main()
