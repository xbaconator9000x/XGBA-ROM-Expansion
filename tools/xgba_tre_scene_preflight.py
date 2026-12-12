#!/usr/bin/env python3
"""Extract one verified Team Rocket Edition scene privately. No guest execution.

Offsets are pinned to the user-supplied English 3.06 build. This exporter
keeps original tile IDs and event pointers for provenance; it does not treat
foreign game flags, item IDs, special calls or scripts as Emerald-compatible.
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
from xgba_r37_script_graph import _one, analyze_root

SOURCE_HASH = "5a02069e9e1166290eb84ea98835158c54a91987ff81d26c210832b238a077ca"
MAP_TABLE = 0x13F1A44
GROUP, MAP, NPC_ID = 8, 2, 6
PRIMARY_SPLIT = 640
METATILE_BYTES = 24  # Three 2x2 layers of u16 tile references.
ORIGINAL_ITEM, ORIGINAL_FLAG = 673, 3874
DONOR_GFX_TABLE = 0x5D0B18
DONOR_OBJ_PALETTE_RECORD = 0x5C2BD4
NPC_FRAME_BYTES, NPC_FRAME_COUNT = 256, 9


def smol_extent(h0: int, h1: int) -> tuple[int, int]:
    mode = h0 & 15
    if not 1 <= mode <= 6:
        raise ValueError("Unsupported original 4bpp compression")
    size, symbols = ((h0 >> 4) & 0x3fff) * 4, h0 >> 18
    bits, literals = (h1 >> 6) & 0x1fff, h1 >> 19
    lo = mode in (4, 5, 6)
    sym = mode in (2, 3, 5, 6)
    words = 2 + 3 * lo + 3 * sym + (bits if lo or sym else 0)
    raw_tail = (0 if sym else 2 * symbols) + (0 if lo else literals)
    span = 4 * (words + (raw_tail + 3) // 4)
    if not size or size > 640 * 32 or size % 32 or not 8 <= span <= 65536:
        raise ValueError("Compressed source tiles outside bounded 4bpp range")
    return span, size


def checked(rom, offset, length):
    if not rom.span(offset, length):
        raise ValueError("Source span exceeds pinned ROM")
    return rom.data[offset:offset + length]


def metatile_span(definitions, attributes, following):
    attribute_bytes = definitions - attributes
    if not 0 < attribute_bytes <= PRIMARY_SPLIT * 2 or attribute_bytes % 2:
        raise ValueError("Unexpected original metatile attribute span")
    count = attribute_bytes // 2
    if following - definitions != count * METATILE_BYTES:
        raise ValueError("Original triple-layer metatile span does not match its attributes")
    return count


def tileset(rom, descriptor, decoder, work, boundaries, *, expected_animation=0):
    desc = checked(rom, descriptor, 24)
    gfx, pal, defs, attrs, hook = struct.unpack_from("<5I", desc, 4)
    pointers = [rom.pointer(x) for x in (gfx, pal, defs, attrs)]
    if None in pointers or desc[0] != 1 or desc[1] not in (0, 1) or hook != expected_animation:
        raise ValueError("Unexpected TRE tileset format or animation callback")
    g, p, d, a = pointers
    if g - p != 13 * 32:
        raise ValueError("Unexpected palette/attribute table arrangement")
    count = metatile_span(d, a, min((x for x in boundaries if x > d), default=d))
    span, size = smol_extent(*struct.unpack("<II", checked(rom, g, 8)))
    input_path, output_path = work / "input.smol", work / "output.4bpp"
    input_path.write_bytes(checked(rom, g, span))
    output_path.unlink(missing_ok=True)
    subprocess.run([str(decoder), "-d", str(input_path), str(output_path)],
                   timeout=15, check=True, capture_output=True)
    decoded = output_path.read_bytes()
    if len(decoded) != size:
        raise ValueError("Stock decoder output differs from source size")
    return {"tiles.4bpp": decoded, "palettes.gbapal": checked(rom, p, 416),
            "metatiles.bin": checked(rom, d, count * METATILE_BYTES),
            "attributes.bin": checked(rom, a, count * 2)}


def original_npc_art(rom, gfx_id):
    """Resolve the source graphics descriptor and tagged RGB555 palette."""
    def ref(offset, size):
        target = rom.pointer(struct.unpack("<I", checked(rom, offset, 4))[0], size)
        if target is None:
            raise ValueError("NPC resource pointer outside pinned source")
        return target

    info = ref(DONOR_GFX_TABLE + gfx_id * 4, 36)
    _, tag, _, size, width, height = struct.unpack("<6H", checked(rom, info, 12))
    if (tag, size, width, height) != (0x1127, NPC_FRAME_BYTES, 16, 32):
        raise ValueError("Source NPC graphics metadata changed")
    images = ref(info + 28, NPC_FRAME_COUNT * 8)
    palette = ref(DONOR_OBJ_PALETTE_RECORD, 32)
    if struct.unpack("<H", checked(rom, DONOR_OBJ_PALETTE_RECORD + 4, 2))[0] != tag:
        raise ValueError("Source NPC palette tag changed")
    frames = []
    for i in range(NPC_FRAME_COUNT):
        struct_offset = images + 8 * i
        start = ref(struct_offset, size)
        if struct.unpack("<I", checked(rom, struct_offset + 4, 4))[0] != size:
            raise ValueError("Unexpected source NPC frame size or padding")
        frames.append(bytes(checked(rom, start, size)))
    if len(set(frames)) != NPC_FRAME_COUNT:
        raise ValueError("Expected distinct source NPC animation frames")
    colours = checked(rom, palette, 32)
    if any(t & 0x8000 for t, in struct.iter_unpack("<H", colours)):
        raise ValueError("Expected source NPC palette in RGB555")
    return {"npc.frames.4bpp": b"".join(frames), "npc.palette.gbapal": colours}


def original_event(rom, scene):
    source = scene["event_array_offsets"][0]
    records = [checked(rom, source + i * 24, 24) for i in range(scene["object_count"])]
    record, = [r for r in records if r[0] == NPC_ID]
    gfx, = struct.unpack_from("<H", record, 1)
    x, y = struct.unpack_from("<hh", record, 4)
    root = rom.pointer(struct.unpack_from("<I", record, 16)[0])
    if root is None or (gfx, x, y) != (0x118, 14, 3):
        raise ValueError("Original donor NPC selection changed")
    graph = analyze_root(rom.data, {"source_rom_offset": root, "group": GROUP, "map": MAP,
                                  "kind": "object"}, max_commands=32, max_branches=4)
    want = {"flags": [ORIGINAL_FLAG], "vars": [], "items": [ORIGINAL_ITEM],
            "trainers": [], "specials": []}
    if (graph["status"] != "syntactically_terminated" or graph["dependencies"] != want
        or graph["counts"].get("native_engine_callback_dependency")
        or graph["counts"].get("warp_references")):
        raise ValueError("Donor event is not the expected bounded one-item interaction")
    allowed = {"lock", "faceplayer", "checkflag", "goto_if", "loadword", "callstd",
               "playfanfare", "additem", "waitfanfare", "setflag", "release", "end"}
    raw = {"npc.object.bin": record}
    for idx, start in enumerate([root, *graph["branch_targets"]]):
        pc = start
        for _ in range(24):
            cmd = _one(rom.data, pc)
            if cmd is None or cmd.get("name") not in allowed:
                raise ValueError("Unexpected original donor command")
            op, args = cmd["name"], cmd["args"]
            if op == "callstd" and args[0] not in (2, 4):
                raise ValueError("Original standard script is outside the audited dialogue subset")
            if op == "loadword":
                addr = rom.pointer(args[1])
                if addr is None or args[0] != 0:
                    raise ValueError("Invalid donor dialogue pointer")
                end = rom.data.find(b"\xff", addr, min(addr + 512, rom.size))
                if end < 0:
                    raise ValueError("Unterminated donor dialogue")
                raw[f"text-{len(raw)}.bin"] = checked(rom, addr, end - addr + 1)
            pc += cmd["size"]
            if op == "end":
                raw[f"script-{idx}.bin"] = checked(rom, start, pc - start)
                break
        else:
            raise ValueError("Missing donor event terminator")
    return gfx, (x, y), graph, raw


def export(rom_path, decoder, out):
    rom = BinaryMapDiscovery(rom_path)
    if rom.digest != SOURCE_HASH:
        raise ValueError("Need the pinned original private TRE English 3.06 input")
    d = rom._candidate(MAP_TABLE, 0, allow_null_slots=True)
    if not d or d["map_count"] != 1778:
        raise ValueError("Original map group table identity changed")
    m, = [x for x in d["maps"] if (x["group"], x["map"]) == (GROUP, MAP)]
    if (m["width"], m["height"], m["original_layout_id"]) != (18, 19, 907):
        raise ValueError("Original real scene dimensions or layout ID changed")
    grid = checked(rom, m["map_grid_offset"], m["map_grid_bytes"])
    gfx, position, graph, event = original_event(rom, m)
    descriptors = {q[k] for q in d["maps"]
                   for k in ("primary_tileset_offset", "secondary_tileset_offset")}
    boundaries = descriptors.copy()
    for offset in descriptors:
        for addr in struct.unpack_from("<5I", checked(rom, offset, 24), 4):
            source_offset = rom.pointer(addr)
            if source_offset is not None:
                boundaries.add(source_offset)
    with tempfile.TemporaryDirectory() as w:
        primary = tileset(rom, m["primary_tileset_offset"], decoder, Path(w), boundaries)
        secondary = tileset(rom, m["secondary_tileset_offset"], decoder, Path(w), boundaries)
    if len(primary["metatiles.bin"]) != PRIMARY_SPLIT * METATILE_BYTES:
        raise ValueError("Expected original 640-entry primary metatile boundary")
    border = checked(rom, m["border_offset"], 8)
    for (entry,) in struct.iter_unpack("<H", grid + border):
        entry &= 1023
        if entry >= PRIMARY_SPLIT + len(secondary["metatiles.bin"]) // METATILE_BYTES:
            raise ValueError("Source map references out-of-range custom metatile")
    payloads = {"map.bin": grid, "border.bin": border, **event, **original_npc_art(rom, gfx),
                **{f"primary-{k}": v for k, v in primary.items()},
                **{f"secondary-{k}": v for k, v in secondary.items()}}
    if out.exists() and any(out.iterdir()):
        raise ValueError("Keep private materialization in a fresh directory")
    out.mkdir(parents=True, exist_ok=True)
    pieces = []
    for name, data in sorted(payloads.items()):
        for page, i in enumerate(range(0, len(data), 16384)):
            chunk = data[i:i + 16384]
            file = f"{name}.{page:02x}"
            (out / file).write_bytes(chunk)
            pieces.append({"file": file, "id": f"tre306.08.02.{name}.{page:02x}",
                           "size": len(chunk), "sha256": hashlib.sha256(chunk).hexdigest()})
    proof = {"source": "tre306", "source_sha256": rom.digest, "map": [GROUP, MAP],
             "layout": 907, "dimensions": [18, 19], "npc": NPC_ID, "npc_graphics": gfx,
             "npc_xy": position, "item_source_id": ORIGINAL_ITEM, "flag_source_id": ORIGINAL_FLAG,
             "graph_command_count": graph["recognized_commands"], "pages": pieces,
             "metatile_bytes": METATILE_BYTES,
             "npc_art_extracted": True, "native_event_execution_verified": False,
             "private_do_not_publish": True}
    (out / "private-scene-proof.json").write_text(json.dumps(proof, indent=2) + "\n")
    return proof


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom", type=Path, required=True)
    p.add_argument("--decoder", type=Path, required=True)
    p.add_argument("--private-out", type=Path, required=True)
    a = p.parse_args()
    proof = export(a.rom.resolve(), a.decoder.resolve(), a.private_out)
    print(json.dumps({k: v for k, v in proof.items() if k != "pages"} |
                     {"verified_private_pages": len(proof["pages"])}, indent=2))


if __name__ == "__main__":
    main()
