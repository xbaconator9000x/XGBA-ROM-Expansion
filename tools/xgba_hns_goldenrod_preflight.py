#!/usr/bin/env python3
"""Opt-in Goldenrod source intake for the native three-world route.

Only user-owned ROM data is accepted. Output pages and dialogue stay private.
This exporter does not run foreign ROM code, callbacks or guest scripts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from xgba_r34_binary_maps import BinaryMapDiscovery
from xgba_r48_original_npc_assets import WITNESSES, HEADER_SIZE, SCRIPT_BYTES, extract_npc_bytes
from xgba_tre_scene_preflight import checked, smol_extent

SOURCE = WITNESSES[2]
MAP_TABLE = 0x12DF5A4
GFX_TABLE = 0x50C6F4
OBJ_PALETTE = 0x503858
MAP_WIDTH, MAP_HEIGHT = 58, 46
TILE_BYTES, SOURCE_SPLIT = 32, 640
DEST_SPLIT, MAX_METATILES = 512, 512


def words(data):
    return tuple(value for value, in struct.iter_unpack("<H", data))


def pointer(rom, offset, size=0):
    dest = rom.pointer(struct.unpack("<I", checked(rom, offset, 4))[0], size or 1)
    if dest is None:
        raise ValueError("Pinned source pointer is out of range")
    return dest


def widen_layers(block, attr):
    """Normalize two stored layers to the exact native BG3/BG2/BG1 words."""
    if len(block) != 8 or any(w >> 12 >= 13 for w in block):
        raise ValueError("Unsupported Goldenrod BG palette or layer width")
    pad = (0, 0, 0, 0)
    mode = attr >> 12
    if mode == 0:
        return (0x3014,) * 4 + tuple(block)
    if mode == 1:
        return tuple(block) + pad
    if mode == 2:
        return tuple(block[:4]) + pad + tuple(block[4:])
    raise ValueError("Unsupported H&S source layer priority mode")


def remap_layers(grid, border, definition_tables, attributes, *,
                 width=MAP_WIDTH, height=MAP_HEIGHT, shared_ids=None):
    if (len(grid), len(border)) != (width * height * 2, 8):
        raise ValueError("Goldenrod dimensions changed")
    original = words(grid + border)
    used = {v & 1023 for v in original}
    keys = sorted(used if shared_ids is None else set(shared_ids))
    if not used.issubset(keys):
        raise ValueError("Shared metatile dictionary omits a referenced tile")
    if len(keys) > MAX_METATILES:
        raise ValueError("Goldenrod exceeds the common metatile window")
    indices = {key: i for i, key in enumerate(keys)}
    out = struct.pack(f"<{len(original)}H", *((v & 0xfc00) | indices[v & 1023] for v in original))
    normalized = []
    for original_id in keys:
        sub = int(original_id >= SOURCE_SPLIT)
        idx = original_id % SOURCE_SPLIT
        if idx >= len(attributes[sub]):
            raise ValueError("Unmapped source metatile")
        normalized.extend(widen_layers(definition_tables[sub][8*idx:8*idx+8], attributes[sub][idx]))
    blob = struct.pack(f"<{len(normalized)}H", *normalized)
    return out[:len(grid)], out[len(grid):], blob.ljust(MAX_METATILES * 24, b"\0"), keys


def source_tileset(rom, descriptor, decoder, scratch, expected_count, expected_callback, *,
                   definition_count=None, palette_bytes=512):
    header = checked(rom, descriptor, 24)
    if header[0] != 1 or header[1] != (expected_count != SOURCE_SPLIT):
        raise ValueError("Unexpected source tileset flags")
    if struct.unpack_from("<I", header, 20)[0] != expected_callback:
        raise ValueError("Goldenrod animation callback changed")
    g, p, d, a = (pointer(rom, descriptor + offset) for offset in (4,8,12,16))
    definition_count = expected_count if definition_count is None else definition_count
    if g-p != palette_bytes or d-a != definition_count*2:
        raise ValueError("Goldenrod tileset boundaries changed")
    span, size = smol_extent(*struct.unpack("<II", checked(rom, g, 8)))
    if size != expected_count*TILE_BYTES:
        raise ValueError("Source compressed tile size changed")
    smol, raw = scratch/'source.smol', scratch/'source.4bpp'
    smol.write_bytes(checked(rom, g, span))
    raw.unlink(missing_ok=True)
    subprocess.run([str(decoder), "-d", str(smol), str(raw)],
                   check=True, timeout=20, capture_output=True)
    gfx = raw.read_bytes()
    if len(gfx) != size:
        raise ValueError("Goldenrod decoder output length mismatch")
    return (gfx, checked(rom, p, palette_bytes),
            words(checked(rom, d, definition_count * 16)), words(checked(rom, a, definition_count * 2)))


def original_obj(rom):
    info = pointer(rom, GFX_TABLE + SOURCE.sprite * 4, 36)
    _, tag, _, size, w, h = struct.unpack("<6H", checked(rom, info, 12))
    if (tag, size, w, h) != (0x1173, 256, 16, 32):
        raise ValueError("Goldenrod object graphics descriptor changed")
    table = pointer(rom, info + 28, 72)
    frames = []
    for i in range(9):
        rec = table + i*8
        data = pointer(rom, rec, size)
        if struct.unpack("<I", checked(rom, rec + 4, 4))[0] != size:
            raise ValueError("Goldenrod object frame width changed")
        frames.append(checked(rom, data, size))
    p = pointer(rom, OBJ_PALETTE, 32)
    if struct.unpack("<I", checked(rom, OBJ_PALETTE+4, 4))[0] != tag:
        raise ValueError("Goldenrod object palette identity changed")
    colour = checked(rom, p, 32)
    if any(v & 0x8000 for v in words(colour)):
        raise ValueError("Invalid source BGR555 object palette")
    return b"".join(frames) + colour


def pack(rom_path, decoder):
    rom = BinaryMapDiscovery(rom_path)
    if rom.digest != SOURCE.rom_sha256:
        raise ValueError("Need the exact original H&S v2.0.6 ROM")
    tree = rom._candidate(MAP_TABLE, 0, allow_null_slots=True)
    if not tree or tree["map_count"] != 560:
        raise ValueError("Unsupported H&S map table")
    m, = (r for r in tree["maps"] if (r["group"], r["map"]) == (0, 4))
    if (m["width"], m["height"], m["original_layout_id"]) != (MAP_WIDTH, MAP_HEIGHT, 891):
        raise ValueError("Original Goldenrod map identity changed")
    npcp, nproof = extract_npc_bytes(SOURCE, rom.data)
    assert npcp[HEADER_SIZE:HEADER_SIZE+SCRIPT_BYTES][6:] == b"\x09\x02\x02"
    with tempfile.TemporaryDirectory() as tmp:
        p = source_tileset(rom, m["primary_tileset_offset"], decoder, Path(tmp), 640, 0x082239b5)
        q = source_tileset(rom, m["secondary_tileset_offset"], decoder, Path(tmp), 384, 0)
    grid, border, layers, keys = remap_layers(
        checked(rom,m["map_grid_offset"], m["map_grid_bytes"]),
        checked(rom,m["border_offset"],8), (p[2],q[2]), (p[3],q[3]))
    original_tiles = p[0] + q[0]
    cap = DEST_SPLIT * TILE_BYTES
    pages = dict(grid=grid, border=border, layers=layers,
                 primary=original_tiles[:cap], secondary=original_tiles[cap:],
                 palette=p[1][:7*32]+q[1][7*32:13*32],
                 npc=original_obj(rom), event=npcp)
    return pages, dict(source_sha256=rom.digest, map=[0,4], layout=891,
        dimensions=[MAP_WIDTH,MAP_HEIGHT], source_metatiles=len(keys),
        original_npc=nproof, original_population={x:m[x] for x in (
        "object_count","warp_count","coordinate_event_count","background_event_count")},
        not_executed=["primary tileset animation callback", "other NPCs and events", "native travel"])


def save(rom, decoder, root):
    pages, meta = pack(rom, decoder)
    root.mkdir(parents=True, exist_ok=False)
    records = []
    for k, b in pages.items():
        if not 0 < len(b) <= 16384:
            raise ValueError("Goldenrod provider page exceeded native lease")
        f=k+".bin"
        (root/f).write_bytes(b)
        records.append(dict(file=f, id="hns.goldenrod."+k+".00", length=len(b),
                            sha256=hashlib.sha256(b).hexdigest()))
    (root/"private-manifest.json").write_text(json.dumps(dict(meta,pages=records), indent=2)+"\n")
    print(f'Goldenrod: {meta["source_metatiles"]} original metatiles, {len(records)} private pages, exact NPC dialogue')


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("private_rom",type=Path)
    ap.add_argument("decoder",type=Path)
    ap.add_argument("private_output",type=Path)
    a=ap.parse_args()
    save(a.private_rom.resolve(),a.decoder.resolve(),a.private_output.resolve())
