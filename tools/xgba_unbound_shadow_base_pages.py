"""Export pinned Pokémon Unbound Shadow Base scene geometry; keep outputs private."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

SHA = "7aa25bbf568f7cfcf6ee1cf2e9e6ff637350b3d0705c2375cabb6baa7d9739f7"
HEADER, LAYOUT, EVENTS = 0x731B24, 0x731C34, 0xB50850
GBA = 0x08000000

def lz(data, start, cap):
    tag = int.from_bytes(data[start:start+4],"little")
    size = tag >> 8
    if tag & 255 != 0x10 or not 0 < size <= cap:
        raise ValueError("Bad 4bpp LZ extent")
    at = start + 4
    out = bytearray()
    while len(out) < size:
        flags = data[at]
        at += 1
        for mask in (128,64,32,16,8,4,2,1):
            if len(out) == size:
                break
            a = data[at]
            at += 1
            if flags & mask:
                dist = ((a&15)<<8 | data[at])+1
                at+=1
                n=(a>>4)+3
                if dist>len(out) or n+len(out)>size:
                    raise ValueError("Bad LZ backreference")
                for _ in range(n):
                    out.append(out[-dist])
            else:
                out.append(a)
    return bytes(out)

def build_pages(source):
    data = Path(source).read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("Shadow Base requires the pinned private Unbound v2.1.1.1 donor")
    def read(at,n):
        if not 0<=at<=at+n<=len(data):raise ValueError("Invalid ROM span")
        return data[at:at+n]
    def vals(fmt, at):
        return struct.unpack(fmt,read(at,struct.calcsize(fmt)))
    l, e, _, _, *_ = vals("<4IHH8B", HEADER)
    assert (l-GBA,e-GBA)==(LAYOUT,EVENTS)
    w,h,border,grid,*rest = vals("<6I4B",LAYOUT)
    d0,d1,bw,bh,*_=rest
    assert (w,h,bw,bh)==(33,25,2,2)
    grid0,border0=read(grid-GBA,2*w*h),read(border-GBA,2*bw*bh)
    bank=[]
    for idx,dat,capacity in ((0,d0,640),(1,d1,384)):
        is_lz,is_secondary,_,_,gfx,pal,mt,_,attrs = vals("<4B5I",dat-GBA)
        assert (is_lz,is_secondary)==(1,idx)
        count=(attrs-mt)//16
        if not 0<count<=capacity or (attrs-mt)%16:
            raise ValueError("Bad metatile extent")
        tiles=lz(data,gfx-GBA,capacity*32)
        if len(tiles)%32:
            raise ValueError("Unaligned tile bank")
        ntiles=len(tiles)//32
        bank.append((tiles.ljust(capacity*32,b"\0"),pal-GBA,mt-GBA,attrs-GBA,count,ntiles))
    ids=sorted({v & 1023 for v, in struct.iter_unpack("<H",grid0+border0)})
    remap={v:i for i,v in enumerate(ids)}
    layers=[]
    attrs=[]
    blank=bytes(8)
    for i in ids:
        idx=int(i>=640)
        j=i-640*idx
        _,_,mt,attr,count,_=bank[idx]
        if not 0<=j<count: raise ValueError("Missing native metatile")
        a,b=read(mt+j*16,8),read(mt+j*16+8,8)
        (attr_value,)=vals("<I",attr+j*4)
        layer=attr_value>>29
        if layer not in (0,1): raise ValueError("Unsupported layer type")
        for tile, in struct.iter_unpack("<H",a+b):
            t=tile&1023
            j2=int(t>=640)
            if tile>>12>=13 or t-640*j2>=bank[j2][5]:
                raise ValueError("Missing native character tile or palette")
        layers.append((blank+a+b) if layer==0 else (a+b+blank))
        attrs.append(attr_value)
    def remapped(raw):
        return b"".join(struct.pack("<H",(v&0xfc00)|remap[v&1023]) for v, in struct.iter_unpack("<H",raw))
    palette=b"".join(read(bank[int(i>=7)][1]+i*32,32) for i in range(13))
    if any(v>32767 for v, in struct.iter_unpack("<H",palette)):raise ValueError("Not RGB555")
    chars=bank[0][0]+bank[1][0]
    return dict(grid=remapped(grid0),border=remapped(border0),layers=b"".join(layers).ljust(512*24,b"\0"),
                palette=palette,primary=chars[:16384],secondary=chars[16384:]), {
                    "source_sha256":SHA,"shadow_base":{"group":4,"map":10,"x":1,"y":2,
                    "width":w,"height":h,"border_width":bw,"border_height":bh,"header":HEADER,
                    "layout":LAYOUT,"events":EVENTS,"grid":grid-GBA,"map_layout_id":407,
                    "metatile_ids":ids,"metatile_attributes":attrs,
                    "native_exit":{"x":21,"y":23,"group":4,"map":11,"warp":3}},
                    "note":"Terrain pages only; no imported script, story state or donor NPC runtime."}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("rom");p.add_argument("private_output",type=Path)
    a=p.parse_args()
    pages,info=build_pages(a.rom)
    a.private_output.mkdir(parents=True,exist_ok=True)
    info["pages"]={k:dict(size=len(v),sha256=hashlib.sha256(v).hexdigest()) for k,v in pages.items()}
    for k,v in pages.items():(a.private_output/(k+".bin")).write_bytes(v)
    (a.private_output/"manifest.json").write_text(json.dumps(info,indent=2)+"\n")
    print("Shadow Base 33x25, 47 remapped metatiles; six authenticated private terrain pages")
if __name__=="__main__":main()
