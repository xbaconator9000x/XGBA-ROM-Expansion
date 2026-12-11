#!/usr/bin/env python3
"""Extract the original Route 35 Kim encounter from the supported private source."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from xgba_hns_bryan_preflight import PORTRAIT_TABLE_ENTRY
from xgba_hns_goldenrod_preflight import BinaryMapDiscovery, SOURCE, MAP_TABLE, GFX_TABLE, OBJ_PALETTE, checked, pointer, words
from xgba_hns_route35_preflight import ROUTE
from xgba_hns_trainer_gate import TRAINER_TABLE, TRAINER_RECORD, MON_RECORD, scan
from xgba_tre_scene_preflight import smol_extent
from xgba_tre_sajadi_preflight import SOURCE_HASH as ROCKET_HASH, verified_roster

PREFIX = "hns.route35.kim"
TRAINER = 321
PORTRAIT = 30

def extract(source, decoder):
    root, = (t for t in scan(source)["candidates"] if t["map"] == list(ROUTE)
             and t["source_object"] == 1 and tuple(t["xy"]) == (10, 38)
             and t["source_trainer_id"] == TRAINER)
    rom = BinaryMapDiscovery(source)
    m, = (t for t in rom._candidate(MAP_TABLE, 0, allow_null_slots=True)["maps"]
          if (t["group"], t["map"]) == ROUTE)
    header = checked(rom, TRAINER_TABLE + TRAINER_RECORD * TRAINER, TRAINER_RECORD)
    if (header[6], header[7:11], header[19]) != (PORTRAIT, bytes.fromhex("c5c3c7ff"), 1):
        raise ValueError("Unexpected Kim trainer record")
    mon = checked(rom, rom.pointer(struct.unpack_from("<I", header, 36)[0], MON_RECORD), MON_RECORD)
    if (struct.unpack_from("<HH", mon, 20), mon[26], mon[12:20]) != ((73, 0), 57, bytes(8)):
        raise ValueError("Unexpected Kim trainer party")
    obj = checked(rom, m["event_array_offsets"][0], 24)
    if struct.unpack_from("<H", obj, 1)[0] != 438:
        raise ValueError("Unexpected Kim field graphics ID")
    info = pointer(rom, GFX_TABLE + 438 * 4, 36)
    if struct.unpack("<6H", checked(rom, info, 12))[1:] != (0x1173, 0x11ff, 256, 16, 32):
        raise ValueError("Unexpected Kim field graphics descriptor")
    frames = pointer(rom, info + 28, 72)
    graphics = bytearray()
    for offset in range(frames, frames + 72, 8):
        if struct.unpack("<I", checked(rom, offset + 4, 4))[0] != 256:
            raise ValueError("Unexpected Kim field frame size")
        graphics.extend(checked(rom, pointer(rom, offset, 256), 256))
    if struct.unpack("<I", checked(rom, OBJ_PALETTE + 4, 4))[0] != 0x1173:
        raise ValueError("Unexpected Kim overworld palette tag")
    graphics.extend(checked(rom, pointer(rom, OBJ_PALETTE, 32), 32))
    record = PORTRAIT_TABLE_ENTRY + (PORTRAIT - 4) * 32
    _, length, tile_tag, _, palette_tag = struct.unpack("<IHHII", checked(rom, record, 16))
    if (length, tile_tag, palette_tag) != (2048, PORTRAIT, PORTRAIT):
        raise ValueError("Unexpected Kim portrait descriptor")
    pic = pointer(rom, record, 8)
    size, count = smol_extent(*struct.unpack("<II", checked(rom, pic, 8)))
    if count != length:
        raise ValueError("Unexpected Kim compressed portrait size")
    with tempfile.TemporaryDirectory() as temp:
        infile, outfile = Path(temp)/"in.smol", Path(temp)/"out.4bpp"
        infile.write_bytes(checked(rom, pic, size))
        subprocess.run([str(decoder), "-d", str(infile), str(outfile)], timeout=15,
                       check=True, capture_output=True)
        portrait = outfile.read_bytes()
    palette = checked(rom, pointer(rom, record + 8, 32), 32)
    if len(portrait) != length or any(x & 0x8000 for x in words(palette + graphics[-32:])):
        raise ValueError("Invalid Kim portrait or field palette")
    dialogue = bytearray()
    for offset in (5, 9):
        text = checked(rom, pointer(rom, root["script_offset"] + offset, 128), 128)
        end = text.index(255)
        if not end:
            raise ValueError("Empty Kim dialogue")
        dialogue.extend(text[:end + 1].ljust(128, b"\xff"))
    return dict(field=bytes(graphics), text=bytes(dialogue), portrait=portrait + palette), root

def save(source, decoder, out, rocket=None):
    pages, root = extract(source, decoder)
    if rocket is not None:
        del pages["field"] # Stock Emerald Picnicker; no external field page.
        pages["party"] = verified_roster(BinaryMapDiscovery(rocket))[36:72]
    out.mkdir(parents=True, exist_ok=False)
    manifest = []
    for kind, data in pages.items():
        fname = kind + ".bin"
        (out/fname).write_bytes(data)
        manifest.append(dict(id=f"{PREFIX}.{kind}.00", file=fname,
                             length=len(data), sha256=hashlib.sha256(data).hexdigest()))
    (out/"private-manifest.json").write_text(json.dumps(dict(source_sha256=SOURCE.rom_sha256,
        source_map=ROUTE, trainer=TRAINER, audit=root, pages=manifest,
        rocket_source_sha256=ROCKET_HASH if rocket is not None else None), indent=2) + "\n")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "decoder", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--rocket",type=Path,help="Use Sajadi’s original Magcargo roster record, not H&S Kim’s party")
    args = p.parse_args()
    save(args.source, args.decoder.resolve(), args.out, args.rocket)
