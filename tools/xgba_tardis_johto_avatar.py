"""Local authenticated Gold avatar import to reviewed male EE TARDIS ROMs.

No artwork in this module: offsets identify byte-for-byte ranges in the user's
own exact cartridges. This is a static male avatar proof, not a general
per-traveller appearance selector. Battle palette is deliberately independent.
"""
import argparse
import hashlib
from pathlib import Path
import struct

HNS_PIN = "cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191"
EE_PINS = frozenset((
    "fcf389e92a3b8aeccb097e8852159b74874b76d7343c7816f2d337029d8319cf",
    "b6d7deb079dd421943ae12cb955815d286438a92568eec59bd5e50887d1e7f70",
    "a8f3ed0efc1919fefec81477857ada52a9f84c024c64fcdebcd3fa449f79c40e",
))
ROM_SIZE = 32 << 20
# (semantic name, H&S offset, EE offset, frame width, frame height, count)
# Both native compiled tables use these same frame geometries.
SHEETS = (
    ("walking", 0x51f954, 0x516128, 16, 32, 9),
    ("running", 0x520254, 0x516a28, 16, 32, 9),
    ("mach_bike", 0x519b14, 0x5124c8, 32, 32, 9),
    ("acro_bike", 0x519b14, 0x50eec8, 32, 32, 27),
    ("surfing", 0x51e314, 0x5136c8, 32, 32, 6),
    ("fishing", 0x518314, 0x50d6c8, 32, 32, 12),
    ("field_move", 0x51ef14, 0x5142c8, 32, 32, 5),
    ("underwater", 0x516e14, 0x50c0c8, 32, 32, 4),
    ("decorating", 0x517614, 0x50c9c8, 16, 32, 1),
    ("watering", 0x517714, 0x50cac8, 32, 32, 6),
    ("battle_back", 0x71a068, 0x63f950, 64, 64, 4),
)
PALETTES = (
    ("ow_palette", 0x51f934, 0x516108, 32),
    ("reflection_palette", 0x51f914, 0x514ce8, 32),
    ("battle_palette", 0x713fc8, 0x1fe0000, 32),
)
BACK_PAL_PTR = 0x62c7ec
FRONT_PAL_PTR = 0x62c7f8
OLD_PAL = 0x086502e4
FREE_PAL = 0x09fe0000

def digest(data):
    return hashlib.sha256(data).hexdigest()

def spans():
    return tuple((name,s,t,w*h*n//2) for name,s,t,w,h,n in SHEETS)+PALETTES

def import_gold(hns, ee):
    if len(hns)!=ROM_SIZE or digest(hns)!=HNS_PIN:
        raise ValueError("Wrong reviewed Heart & Soul v2.0.6 donor")
    if len(ee)!=ROM_SIZE or digest(ee) not in EE_PINS:
        raise ValueError("Wrong reviewed direct Emerald Expansion cartridge")
    if ee[0x1fe0000:0x1fe0020]!=b"\xff"*32:
        raise ValueError("Reserved battle palette space is occupied")
    for addr in (BACK_PAL_PTR, FRONT_PAL_PTR):
        if struct.unpack_from("<I",ee,addr)[0]!=OLD_PAL:
            raise ValueError("Native trainer palette pointer drift")
    used=set()
    out=bytearray(ee)
    for name,s,t,n in spans():
        if not 0<=s<s+n<=len(hns) or not 0<=t<t+n<=len(ee):
            raise ValueError("Out-of-bounds native range: "+name)
        target=set(range(t,t+n))
        if used&target: raise ValueError("Overlapping native destination range")
        used|=target
        out[t:t+n]=hns[s:s+n]
    struct.pack_into("<I",out,BACK_PAL_PTR,FREE_PAL)
    return bytes(out)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("donor",type=Path)
    p.add_argument("destination",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    data=import_gold(a.donor.read_bytes(),a.destination.read_bytes())
    with a.output.open("xb") as f: f.write(data)
    print(digest(data))

if __name__=="__main__":
    main()
