#!/usr/bin/env python3
"""Prepare bounded Emerald runtime pages from a private TRE preflight folder."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct

from xgba_tre_scene_preflight import SOURCE_HASH

TILE_BYTES = 32
SOURCE_SPLIT = 640
DEST_SPLIT = 512
PALS = 13
DIMENSIONS = (18, 19)
SRC_PREFIX = "tre306.08.02."
DEST_PREFIX = "tre.burned."
KNOWN_ATTRS = {0, 0x0F, 0x1D, 0x63, 0x65}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_exact_pages(root: Path):
    proof = json.loads((root / "private-scene-proof.json").read_text())
    if (proof.get("source_sha256"), proof.get("map"), proof.get("dimensions"),
        proof.get("metatile_bytes"), proof.get("npc_graphics")) != (
            SOURCE_HASH, [8, 2], list(DIMENSIONS), 24, 280):
        raise ValueError("Wrong pinned donor room proof")
    seen, resources = set(), {}
    for row in proof["pages"]:
        fn = row["file"]
        resource, part = fn.rsplit(".", 1)
        pages = resources.setdefault(resource, [])
        if (Path(fn).name != fn or fn in seen or row["id"] != SRC_PREFIX + fn
                or part != f"{len(pages):02x}" or not 1 <= row["size"] <= 16384):
            raise ValueError("Malformed, duplicate or reordered donor page")
        content = (root / fn).read_bytes()
        if (len(content), digest(content)) != (row["size"], row["sha256"]):
            raise ValueError(f"Donor page integrity failed: {fn}")
        pages.append(content)
        seen.add(fn)
    return {name: b"".join(parts) for name, parts in resources.items()}


def repack_map(grid: bytes, border: bytes, defs: tuple, attrs: tuple):
    """Keep collision/elevation and all 12 native BG words; compact ID only."""
    if (len(grid), len(border)) != (18 * 19 * 2, 8):
        raise ValueError("Unexpected donor map dimensions")
    entries = tuple(u for u, in struct.iter_unpack("<H", grid + border))
    unique = sorted({a & 1023 for a in entries})
    if len(unique) > 64:
        raise ValueError("Too many metatiles for the bounded guest room")
    lut = {original: i for i, original in enumerate(unique)}
    packed_grid = struct.pack(f"<{len(entries)}H", *(
        ((a & 0xfc00) | lut[a & 1023]) for a in entries))
    packed_defs = bytearray()
    for old in unique:
        bank = int(old >= SOURCE_SPLIT)
        i = old % SOURCE_SPLIT
        block = defs[bank][i * 24:(i + 1) * 24]
        if len(block) != 24 or any(w >> 12 >= PALS for w, in struct.iter_unpack("<H", block)):
            raise ValueError("Donor tile references unsupported palette or metatile")
        src_attr = attrs[bank][i * 2:(i + 1) * 2]
        if len(src_attr) != 2 or int.from_bytes(src_attr, "little") not in KNOWN_ATTRS:
            raise ValueError("Unmapped donor room behaviour")
        packed_defs.extend(block)
    return packed_grid[:len(grid)], packed_grid[len(grid):], bytes(packed_defs), unique


def port(s):
    room, border, definitions, ids = repack_map(s["map.bin"], s["border.bin"],
        (s["primary-metatiles.bin"], s["secondary-metatiles.bin"]),
        (s["primary-attributes.bin"], s["secondary-attributes.bin"]))
    primary, secondary = (s[n + "-tiles.4bpp"] for n in ("primary", "secondary"))
    if (len(primary), len(secondary)) != (SOURCE_SPLIT * TILE_BYTES, (1024 - SOURCE_SPLIT) * TILE_BYTES):
        raise ValueError("Wrong donor tile bank sizes")
    all_tiles = primary + secondary
    p, q = (s[n + "-palettes.gbapal"] for n in ("primary", "secondary"))
    if len(p) != PALS * 32 or len(q) != PALS * 32:
        raise ValueError("Wrong donor palette bank sizes")
    palette = p[:6 * 32] + q[6 * 32:]
    frames, obj_palette = s["npc.frames.4bpp"], s["npc.palette.gbapal"]
    if (len(frames), len(obj_palette)) != (9 * 256, 32):
        raise ValueError("Wrong donor exorcist payload")
    return {
        "map.00": room,
        "border.00": border,
        "layers.00": definitions.ljust(64 * 24, b"\0"),
        "primary.00": all_tiles[:DEST_SPLIT * TILE_BYTES],
        "secondary.00": all_tiles[DEST_SPLIT * TILE_BYTES:],
        "palette.00": palette,
        "npc.00": frames + obj_palette,
    }, ids


def patched_field_camera(original):
    """Use donor-equivalent BG3/BG2/BG1 ordering only for a staged room."""
    anchor = "    DrawMetatile(MapGridGetMetatileLayerTypeAt(x, y), metatiles + metatileId * NUM_TILES_PER_METATILE, offset);"
    point = "    if (metatileId > NUM_METATILES_TOTAL)"
    if original.count(anchor) != 1 or original.count(point) != 1:
        raise ValueError("Pinned native field camera changed")
    insert = """    const u16 *tre = XgbaTreRoomBgWords(gSaveBlock1Ptr->location.mapGroup,
                                       gSaveBlock1Ptr->location.mapNum, metatileId);
    if (tre != NULL)
    {
        u32 i;
        for (i = 0; i < 4u; i++)
        {
            u16 dest = offset + (i & 1u) + ((i >> 1) * 0x20u);
            gOverworldTilemapBuffer_Bg3[dest] = tre[i];
            gOverworldTilemapBuffer_Bg2[dest] = tre[4u + i];
            gOverworldTilemapBuffer_Bg1[dest] = tre[8u + i];
        }
        ScheduleBgCopyTilemapToVram(1);
        ScheduleBgCopyTilemapToVram(2);
        ScheduleBgCopyTilemapToVram(3);
        return;
    }
"""
    declaration = (
        "\nextern const u16 *XgbaTreRoomBgWords(u8 group, u8 number, u16 metatile);\n"
    )
    header_end = original.find("\n", original.rfind("#include", 0, original.index(point)))
    if header_end < 0:
        raise ValueError("Could not find field camera includes")
    return (original[:header_end+1] + declaration
            + original[header_end+1:].replace(point, insert + point))



def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("private_preflight", type=Path)
    ap.add_argument("private_output", type=Path)
    args = ap.parse_args()
    pages, ids = port(read_exact_pages(args.private_preflight))
    args.private_output.mkdir(parents=True, exist_ok=False)
    sidecar = bytearray()
    layout = []
    for name, content in pages.items():
        if not 0 < len(content) <= 16384:
            raise AssertionError("Host page exceeds the native lease")
        layout.append(dict(id=DEST_PREFIX + name, offset=len(sidecar), length=len(content), sha256=digest(content)))
        sidecar.extend(content)
    (args.private_output / "port-private.bin").write_bytes(sidecar)
    (args.private_output / "port-pages.json").write_text(json.dumps({
        "pages": layout, "source_metatile_ids": ids,
        "retained": ["collision", "elevation", "three BG layers", "original NPC art and palette"],
        "not_ported": ["other NPCs", "donor warps", "original metatile actions", "foreign instruction pointers"],
    }, indent=2) + "\n")
    print(f"Prepared {len(layout)} private pages, {len(ids)} exact layered metatiles")


if __name__ == "__main__":
    main()
