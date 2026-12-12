"""Import the original Athanto PokéNav chart using exact private donor pixels."""
import hashlib
from pathlib import Path
import struct
import zlib

from xgba_new_campaign_pages import MONO_SHA, sha
from xgba_unbound_shadow_base_pages import lz


def chart_pages(rom):
    raw = Path(rom).read_bytes()
    if hashlib.sha256(raw).hexdigest() != MONO_SHA:
        raise ValueError("Athanto requires pinned private Monomyth v1.2")
    gfx = lz(raw, 0xA1255C, 35840)
    grid = lz(raw, 0xA15838, 2048)
    palette = raw[0xA124FC:0xA124FC+96]
    if tuple(map(zlib.crc32,(gfx,grid,palette))) != (0x51C20902,0xF6C5E028,0x0FA91ED4):
        raise ValueError("Monomyth chart resources drifted")
    # The frame/footer covers the lower rows, so use exact source rows 2–18 in
    # one 32×32 text map. Resolve a compact 8bpp atlas across guest chars 1/2;
    # charblock 3 is reserved for the stock frame and every source pixel keeps
    # its original BGR555 and palette index. Preserve native flip bits.
    tiles=bytearray(64)
    remap={}
    tilemap=[0]*1024
    for y in range(17):
        for x in range(30):
            e=struct.unpack_from("<H",grid,2*((y+2)*32+x))[0]
            n=(e&1023)-96
            if not 0<=n<len(gfx)//64:
                raise ValueError("Invalid native Athanto text tile")
            tile=gfx[n*64:n*64+64]
            if any(col and not 112<=col<160 for col in tile):
                raise ValueError("Unexpected Athanto palette bank")
            if tile not in remap:
                remap[tile]=len(tiles)//64
                tiles.extend(tile)
            tilemap[y*32+x]=remap[tile]|(e&0xc00)
    if len(tiles)>32768:raise ValueError("Native chart would overlap the frame VRAM")
    tiles=bytes(tiles).ljust(32768,b"\0")
    return {"gfx0":tiles[:16384],"gfx1":tiles[16384:],
            "grid":struct.pack("<1024H",*tilemap),"palette":palette}


def append(rom,sidecar,resources):
    with Path(sidecar).open("ab") as stream:
        for name,block in chart_pages(rom).items():
            stream.write(bytes(-stream.tell()%4))
            offset=stream.tell()
            stream.write(block)
            resources.append(dict(id=f"new.athanto.{name}.00",offset=offset,length=len(block),sha256=sha(block)))
