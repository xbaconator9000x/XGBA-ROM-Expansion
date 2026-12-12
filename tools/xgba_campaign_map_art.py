"""Export the exact original H&S Johto-only Fly map into private art pages."""
from __future__ import annotations

import hashlib
import struct

from xgba_hns_goldenrod_preflight import BinaryMapDiscovery, SOURCE, checked, pointer
from xgba_tre_scene_preflight import smol_extent

JOHTO_ART_OFFSETS = (0xD4F0FC, 0xD4F334, 0xD4FD94)
JOHTO_ART_POINTERS = (0xD4D3C8, 0xD4D3CC, 0xD4D3D0)


def pages(rom_path):
    rom=BinaryMapDiscovery(rom_path)
    if rom.digest!=SOURCE.rom_sha256:
        raise ValueError("Need the exact original H&S v2.0.6 ROM")
    if tuple(pointer(rom,p) for p in JOHTO_ART_POINTERS)!=JOHTO_ART_OFFSETS:
        raise ValueError("Pinned Johto map screen descriptor changed")
    tm,gfx,pal=JOHTO_ART_OFFSETS
    smol_size,decoded=smol_extent(*struct.unpack("<II",checked(rom,gfx,8)))
    tilemap_head=struct.unpack("<I",checked(rom,tm,4))[0]
    if (smol_size,decoded,gfx-tm,pal-gfx)!=(2656,16384,568,2656) or (
            tilemap_head&15,(tilemap_head>>4)&0x3fff)!=(8,4096):
        raise ValueError("Pinned Johto map compressed stream sizes changed")
    return {"grid":checked(rom,tm,568),"gfx":checked(rom,gfx,2656),"palette":checked(rom,pal,64)}


def append_pages(rom_path, sidecar, resources):
    for role,data in pages(rom_path).items():
        with sidecar.open("ab") as stream:
            offset=stream.tell()
            stream.write(data)
        resources.append(dict(id=f"hns.fly.johto.{role}.00",offset=offset,length=len(data),
                              sha256=hashlib.sha256(data).hexdigest()))
