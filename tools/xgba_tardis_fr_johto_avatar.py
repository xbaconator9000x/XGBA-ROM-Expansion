"""Private exact H&S Gold/Kris import into reviewed native FR walking/running.

No pixel payloads in source. Both gender-specific normal descriptors use
native palettes isolated from untouched original special modes/NPCs.
A static local cartridge adaptation, not a dynamic appearance selector.
"""
from pathlib import Path
import argparse,struct
from hashlib import sha256
HNS='cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191'
FR='d2e795694f5a29b97b9b576735cc2ecf793d0759b1a4a97b4dda6cbd85e23935'
FR_GFX=0x39fdb0;HNS_GFX=0x50c6f4;BASE=0x08000000
PAL_PTRS=(0x5f4d8,0x5f570,0x5f5c8);OLD_PAL=0xffef24;FREE=0xfff040
ROWS=(
    # source native graphics id, target native graphics id, source walk/run,
    # source OW and reflection palettes, target walk/run.
    (527,0,0x51f954,0x520254,0x51f934,0x51f914,0x35bb68,0x35c768),
    (536,7,0x515c14,0x516514,0x515bf4,0x515bd4,0x35d268,0x35de68),
)
RUN_ORDER=(0,3,4,1,5,6,2,7,8,3,4)
def require(v,msg):
    if not v:raise ValueError(msg)
def u32(b,o):return struct.unpack_from('<I',b,o)[0]
def u16(b,o):return struct.unpack_from('<H',b,o)[0]
def ptr(b,o):return u32(b,o)-BASE
def build(hns,fr):
    require(sha256(hns).hexdigest()==HNS and sha256(fr).hexdigest()==FR,'Exact reviewed local donor/target required')
    require(all(u32(fr,x)==BASE+OLD_PAL for x in PAL_PTRS),'Native patched palette pointer drift')
    require(fr[FREE:]==b'\xff'*(len(fr)-FREE),'Native palette scratch span occupied')
    # Existing 18 original + TARDIS palette table, terminated by tag0.
    rows=bytearray(fr[OLD_PAL:OLD_PAL+19*8])
    require(all(u16(rows,i*8+4) for i in range(19)) and fr[OLD_PAL+19*8:OLD_PAL+20*8]==bytes(8),'Palette table drift')
    require(len({u16(rows,i*8+4) for i in range(19)})==19,'Palette tag collision')
    out=bytearray(fr);allowed=set();tags=(0x111d,0x111e,0x111f,0x1120)
    palette_base=FREE+24*8
    for k,(hid,fid,hw,hr,hp,hreflect,fw,frun) in enumerate(ROWS):
        hs=ptr(hns,HNS_GFX+hid*4);fs=ptr(fr,FR_GFX+fid*4)
        require(struct.unpack_from('<HH',hns,hs+8)==(16,32) and struct.unpack_from('<HH',fr,fs+8)==(16,32),'Native dimensions drift')
        require(ptr(hns,ptr(hns,hs+28))==hw,'Johto walking descriptor drift')
        ft=ptr(fr,fs+28)
        require(all(ptr(fr,ft+8*i)==fw+256*i and u16(fr,ft+8*i+4)==256 for i in range(9)),'FR walking frame drift')
        require(all(ptr(fr,ft+8*(i+9))==frun+256*i and u16(fr,ft+8*(i+9)+4)==256 for i in range(11)),'FR running frame drift')
        out[fw:fw+9*256]=hns[hw:hw+9*256]
        out[frun:frun+11*256]=b''.join(hns[hr+256*i:hr+256*(i+1)] for i in RUN_ORDER)
        allowed.update(range(fw,fw+9*256));allowed.update(range(frun,frun+11*256))
        for j,source in enumerate((hp,hreflect)):
            tag=tags[k*2+j];at=palette_base+(k*2+j)*32
            require(tag not in {u16(rows,i+4) for i in range(0,len(rows),8)},'New palette tag occupied')
            rows.extend(struct.pack('<IHxx',BASE+at,tag));out[at:at+32]=hns[source:source+32]
            allowed.update(range(at,at+32))
        struct.pack_into('<HH',out,fs+2,*tags[k*2:k*2+2]);allowed.update(range(fs+2,fs+6))
    rows.extend(bytes(8));require(len(rows)==24*8,'Native palette row geometry')
    out[FREE:FREE+len(rows)]=rows;allowed.update(range(FREE,FREE+len(rows)))
    for at in PAL_PTRS:struct.pack_into('<I',out,at,BASE+FREE);allowed.update(range(at,at+4))
    require(all(a==b or i in allowed for i,(a,b) in enumerate(zip(fr,out))),'Unexpected byte mutation')
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('hns','fr','output'):p.add_argument(k,type=Path)
    a=p.parse_args();r=build(a.hns.read_bytes(),a.fr.read_bytes())
    with a.output.open('xb') as f:f.write(r)
    print(sha256(r).hexdigest())
