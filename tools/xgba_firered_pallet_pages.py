"""Pack the pinned FireRed Pallet Town outdoor layout for the private campaign fixture."""
from __future__ import annotations

import hashlib
import struct
from pathlib import Path

from xgba_expansion_map_pages import indexed_gba_tiles, safe_source_path, source_layout

PREFIX = "fr.pallet"
BANKS = ("data/tilesets/primary/general_frlg", "data/tilesets/secondary/pallet_town_frlg")


def _read_palette(path):
    rows = path.read_text().splitlines()
    if rows[:3] != ["JASC-PAL", "0100", "16"] or len(rows) != 19:
        raise ValueError("Unexpected Pallet palette")
    rgb = [tuple(map(int, s.split())) for s in rows[3:]]
    if any(len(c) != 3 or any(not 0 <= n <= 255 for n in c) for c in rgb):
        raise ValueError("Invalid Pallet RGB555 conversion input")
    return struct.pack("<16H", *(r//8 | (g//8)<<5 | (b//8)<<10 for r,g,b in rgb))


def _palette(source, bank, index):
    return _read_palette(safe_source_path(source, f"{bank}/palettes/{index:02}.pal"))


def oak_resource(source):
    from PIL import Image
    image_path = safe_source_path(source,"graphics/object_events/pics/people/prof_oak.png")
    palette = _read_palette(safe_source_path(source,"graphics/object_events/palettes/npc_white.pal"))
    tiles = bytearray()
    with Image.open(image_path) as image:
        if image.mode!="P" or image.size!=(144,32):
            raise ValueError("Pinned Oak sprite sheet format drift")
        pixels=image.load()
        for frame in range(9):
            for ty in range(0,32,8):
                for tx in range(frame*16,frame*16+16,8):
                    for y in range(8):
                        for x in range(0,8,2):
                            lo,hi=pixels[tx+x,ty+y],pixels[tx+x+1,ty+y]
                            if lo>15 or hi>15:
                                raise ValueError("Oak palette index exceeds 4bpp")
                            tiles.append(lo | (hi<<4))
    return bytes(tiles)+palette


def build_pages(source: Path):
    n, row, grid = source_layout(source, "firered", "LAYOUT_PALLET_TOWN")
    if (n, row["width"], row["height"], row["border_width"], row["border_height"]) != (481,24,20,2,2):
        raise ValueError("Pinned Pallet size drift")
    border = safe_source_path(source, row["border_filepath"]).read_bytes()
    if len(border) != 8:
        raise ValueError("Pinned Pallet border size drift")
    raw = [v for v, in struct.iter_unpack("<H", grid+border)]
    ids = sorted({v & 0x3ff for v in raw})
    if len(ids) > 512:
        raise ValueError("Pallet metatile definitions exceed the reused guest buffer")
    remap = {v: i for i,v in enumerate(ids)}
    grid_out = struct.pack(f"<{len(raw)}H", *((v & 0xfc00) | remap[v & 0x3ff] for v in raw))
    primitive = [safe_source_path(source, f"{bank}/metatiles.bin").read_bytes() for bank in BANKS]
    attrs = [safe_source_path(source, f"{bank}/metatile_attributes.bin").read_bytes() for bank in BANKS]
    layers = []
    for i in ids:
        bank = int(i>=640)
        j = i-(640 if bank else 0)
        tile, attr = primitive[bank][j*16:j*16+16], attrs[bank][j*4:j*4+4]
        if len(tile)!=16 or len(attr)!=4:
            raise ValueError("Pallet references a missing source metatile")
        attr = struct.unpack("<I",attr)[0]
        layer = (attr >> 29) & 3
        a,b = tile[:8], tile[8:]
        blank = bytes(8)
        # Equivalent native BG3, BG2, BG1 placement.
        if layer == 0:
            layers.append(blank+a+b)
        elif layer == 1:
            layers.append(a+b+blank)
        elif layer == 2:
            layers.append(a+blank+b)
        else:
            raise ValueError("Unexpected Pallet layer type")
        if any(v>>12>=13 for v, in struct.iter_unpack("<H",tile)):
            raise ValueError("Pallet uses palette outside the native outdoor bank")
    tile_pages = []
    for bank,count in zip(BANKS,(640,384)):
        packed = indexed_gba_tiles(source,f"{bank}/tiles.png",count,allow_partial=True)
        tile_pages.append(packed.ljust(count*32,b"\0"))
    tiles = b"".join(tile_pages)
    return {
        "grid":grid_out[:-8],"border":grid_out[-8:],"layers":b"".join(layers).ljust(512*24,b"\0"),
        "palette":b"".join(_palette(source,BANKS[i>=7],i) for i in range(13)),
        "primary":tiles[:16384],"secondary":tiles[16384:],
    }


def append_pages(source, sidecar, layout, resources, *, oak=False):
    pages = build_pages(source)
    if oak:
        pages["oak"] = oak_resource(source)
    for role, data in pages.items():
        with sidecar.open("ab") as stream:
            offset = stream.tell()
            stream.write(data)
        entry = dict(id=f"{PREFIX}.{role}.00",offset=offset,length=len(data),sha256=hashlib.sha256(data).hexdigest())
        resources.append(entry)
        if role in ("grid", "primary", "secondary"):
            suffix = dict(grid="m",primary="p",secondary="s")[role]
            resources.append(dict(entry,id=f"rhh.{suffix}.{layout:04x}.00"))
