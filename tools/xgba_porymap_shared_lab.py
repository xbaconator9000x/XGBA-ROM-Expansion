"""Opt-in shared Lab tile page for the pinned Emerald creator template.

Keep the ordinary indexed PNG in the editor. Convert once; the temporary
build uses a valid, full-size blank compressed fallback, never a short
pointer/stub that the native decompressor could overrun.
"""
from contextlib import contextmanager
from dataclasses import dataclass
import json
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

from xgba_creator_bundle import LAB_MAP, LAB_SLOT, SECONDARY_BYTES
from xgba_expansion_map_pages import safe_source_path
from xgba_porymap_cedar_tiles import SHEET, stock_file
from xgba_porymap_creator import need, read, read_registry

LAB_LAYOUTS = (58, 121, 271, 272, 432)
LAYOUTS = "data/layouts/layouts.json"

@dataclass(frozen=True)
class SharedLab:
    payload: bytes
    links: tuple[str, ...]
    index: int = LAB_SLOT
    map_id: str = LAB_MAP


def blank_png(raw):
    """Generate a full-size palette-index-zero PNG, retaining its palette."""
    need(raw[:8] == b"\x89PNG\r\n\x1a\n", "invalid Lab PNG")
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind+data))
    at, parts, palette, end = 8, [], False, False
    while at < len(raw):
        need(at+12 <= len(raw), "truncated Lab PNG")
        size, = struct.unpack_from(">I", raw, at)
        kind, data = raw[at+4:at+8], raw[at+8:at+8+size]
        need(at+12+size <= len(raw) and zlib.crc32(kind+data) == struct.unpack_from(">I",raw,at+8+size)[0],
             "invalid Lab PNG chunk")
        at += 12+size
        if kind == b"IHDR":
            need(not parts and struct.unpack(">IIBBBBB", data)==(128,256,4,3,0,0,0),
                 "Lab must remain 128x256 indexed 4bpp")
            parts.append(chunk(kind,data))
        elif kind == b"PLTE":
            need(bool(parts) and not palette and 3 <= size <= 48 and size%3==0, "invalid Lab palette")
            parts.append(chunk(kind,data)); palette=True
        elif kind == b"tRNS":
            parts.append(chunk(kind,data))
        elif kind == b"IEND":
            need(palette and at==len(raw), "invalid Lab PNG end")
            parts += [chunk(b"IDAT",zlib.compress(bytes(65*256))),chunk(kind,b"")]
            end=True
    need(end,"missing Lab PNG end")
    return raw[:8]+b"".join(parts)


def prepare(project, grids):
    rows = read(project, LAYOUTS)["layouts"]
    original = json.loads(stock_file(project, LAYOUTS))["layouts"]
    need(tuple(i for i,r in enumerate(original,1) if r["secondary_tileset"]=="gTileset_Lab")==LAB_LAYOUTS,
         "pinned Lab layout inventory changed")
    need(all(rows[i-1]["id"] == original[i-1]["id"] and rows[i-1]["secondary_tileset"]=="gTileset_Lab"
             for i in LAB_LAYOUTS), "base Lab layout bindings must stay intact")
    need(all(i in LAB_LAYOUTS or i>len(original) for i,r in enumerate(rows,1)
             if r["secondary_tileset"]=="gTileset_Lab"), "additional stock Lab binding is not reviewed")
    authored = {g.index:g.map_id for g in grids}
    need(all(i in LAB_LAYOUTS or authored.get(i) for i,r in enumerate(rows,1)
             if r["secondary_tileset"]=="gTileset_Lab"), "unreviewed authored Lab binding")
    for name in ("src/data/tilesets/graphics.h","src/data/tilesets/headers.h"):
        need(safe_source_path(project,name).read_bytes()==stock_file(project,name),
             "shared Lab requires the pinned tileset declarations")
    lab_layouts = {r["id"] for r in rows if r["secondary_tileset"]=="gTileset_Lab"}
    registry = read_registry(project)[0]
    links = tuple(sorted(ident for ident, (_,_,r) in registry.items() if r["layout"] in lab_layouts))
    need(LAB_MAP in links and all(ident in links for idx,ident in authored.items()
         if rows[idx-1]["secondary_tileset"]=="gTileset_Lab"), "missing shared Lab ingress map binding")
    sheet = safe_source_path(project,SHEET)
    raw=sheet.read_bytes()
    blank_png(raw)
    subprocess.run(["make","-C","tools/gbagfx"],cwd=project,check=True)
    with tempfile.TemporaryDirectory(prefix="xgba-lab-") as tmp:
        target=Path(tmp)/"lab.4bpp"
        subprocess.run([project/"tools/gbagfx/gbagfx",sheet,target,"-num_tiles","500","-Wnum_tiles"],
                       cwd=project,check=True)
        payload=target.read_bytes()
    need(len(payload)==SECONDARY_BYTES and any(payload), "shared Lab must contain 500 nonblank GBA tiles")
    return SharedLab(payload,links)


@contextmanager
def blank_for_link(project):
    path=safe_source_path(project,SHEET)
    raw=path.read_bytes()
    try:
        path.write_bytes(blank_png(raw))
        yield
    finally:
        path.write_bytes(raw)
