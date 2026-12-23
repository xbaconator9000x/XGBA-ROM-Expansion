"""Exact Ghost Grey 1.0.5 native Pallet phonebox and authenticated Home return.

No original ROM/art/saves shipped. Preserves all stock entries, appends a new
graphics ID and palette tag with no replacement of existing actors or palettes.
"""
import argparse,struct
from pathlib import Path
from xgba_tardis_radical_red_fixture import artwork,sha,u32
from xgba_tardis_radical_red_return import request
from xgba_tardis_direct_ee import Script,text
PIN='2acb9cfc6e31400a6fe254cb2f0f061e9e997849a647c39a77cd0e897b2e965c'
REQ='4ec5bf1a77d93a41a958b00bcc9f9e1fd39aa13a9ade97f6b34a487f4c036167'
BASE=0x08000000
FREE=0x1fd0000
HEADER=0x350618
EVENT=0x3b4e50
GRAPHICS=0x39fdb0
PALETTE=0x3a5158
PALETTE_REFS=(0x5f4d8,0x5f570,0x5f5c8)
def build(rom,art,code):
    if len(rom)!=33554432 or sha(rom)!=PIN:raise ValueError('Expected exact pinned Ghost Grey 1.0.5 donor')
    if sha(code)!=REQ:raise ValueError('Unexpected authenticated Home route Thumb routine')
    u=lambda a:u32(rom,a)
    assert u(HEADER+4)==BASE+EVENT and rom[EVENT]==1
    assert rom[0x5f2e0:0x5f2e4]==bytes.fromhex('972900d9')
    assert u(0x5f2f4)==BASE+GRAPHICS and all(u(a)==BASE+PALETTE for a in PALETTE_REFS)
    assert rom[PALETTE+18*8:PALETTE+19*8]==bytes(8)
    layout=u(HEADER)-BASE;w,h=struct.unpack_from('<II',rom,layout);grid=u(layout+12)-BASE
    x,y=25,13
    assert (w,h)==(32,20)
    for dy in (0,1):assert struct.unpack_from('<H',rom,grid+2*(x+(y+dy)*w))[0]&0x0c00==0
    counts=rom[EVENT:EVENT+4];ptrs=struct.unpack_from('<4I',rom,EVENT+4)
    for count,p,n,d in zip(counts,ptrs,(24,8,16,12),(4,0,0,0)):
        for i in range(count):
            xy=struct.unpack_from('<hh',rom,p-BASE+n*i+d);assert xy not in [(x,y),(x,y+1)]
    tiles,palette=artwork(art);pack=bytearray()
    def chunk(b):
        while len(pack)%4:pack.append(0)
        loc=BASE+FREE+len(pack);pack.extend(b);return loc
    frame=chunk(tiles);pal=chunk(palette);native=chunk(code)+1
    anim=chunk(bytes.fromhex('00000100ffff0000'));anims=chunk(struct.pack('<I',anim))
    frames=chunk(struct.pack('<IHxx',frame,2048))
    donor_info=u(GRAPHICS+108*4)-BASE
    info=bytearray(rom[donor_info:donor_info+36]);assert struct.unpack_from('<HH',info,8)==(64,64)
    struct.pack_into('<HHHHhh',info,0,0xffff,0x111c,0x11ff,2048,64,64)
    info[12:16]=bytes([0xda,0,0,0])
    struct.pack_into('<II',info,24,anims,frames)
    obj_info=chunk(info)
    obj_table=chunk(rom[GRAPHICS:GRAPHICS+152*4]+struct.pack('<I',obj_info))
    pal_table=chunk(rom[PALETTE:PALETTE+18*8]+struct.pack('<IHxx',pal,0x111c)+bytes(8))
    s=Script(BASE+FREE+len(pack));s.emit(0x6a);s.message('prompt',5)
    s.eq(0x800d,1,'request');s.goto('exit')
    s.label('request');s.emit(0x68,0x23);s.pointer(native)
    s.eq(0x800d,0,'refused');s.message('ready');s.goto('exit')
    s.label('refused');s.message('unavailable')
    s.label('exit');s.emit(0x68,0x6c,2)
    for key,msg in [('prompt','Return to New Bark Town?$'),('ready','The phonebox hums...$'),('unavailable','Johto is not ready.\nYour adventure is safe.$')]:
        s.label(key);s.b.extend(text(msg))
    script=chunk(s.done())
    off=ptrs[0]-BASE
    original=rom[off:off+24]
    assert off==0x8ac900 and original[0]==3
    obj=struct.pack('<BBBBhhBBHHHIHxx',6,152,0,0,x,y,3,8,0,0,0,script,0)
    objects=chunk(original+obj)
    evt=bytearray(rom[EVENT:EVENT+20]);evt[0]+=1;struct.pack_into('<I',evt,4,objects)
    event=chunk(evt)
    assert rom[FREE:FREE+len(pack)]==b'\xff'*len(pack)
    out=bytearray(rom);out[FREE:FREE+len(pack)]=pack
    out[0x5f2e0]=0x98
    for a,p in [(HEADER+4,event),(0x5f2f4,obj_table),*((a,pal_table) for a in PALETTE_REFS)]:
        struct.pack_into('<I',out,a,p)
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('donor','sprite','output','toolchain'):p.add_argument(key,type=Path)
    a=p.parse_args();data=build(a.donor.read_bytes(),a.sprite,request(a.toolchain))
    with a.output.open('xb') as f:f.write(data)
    print(sha(data))
