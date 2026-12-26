"""Local exact Unbound Gold/Kris normal walking and running import.

The native Unbound normal player uses twenty 32x32 tiled frames; actual
H&S 16x32 normal frames are centred in those unchanged native dimensions.
Separate appended palette tags retain all existing palette rows and other
native character/special-mode art. No embedded sprite payload.
"""
from hashlib import sha256
from pathlib import Path
import struct,argparse
from xgba_tardis_fr_johto_avatar import HNS,HNS_GFX,ROWS,RUN_ORDER,require,u32,u16,ptr,BASE
UB='b5abdfe1f2ee9c98a4793eca9a8fc54ee9f3905fd3481e6d828e3a3e46a36faa'
GFX=0x8110e0;PAL=0xeb9e9c;FREE=0x1ff8000
PTRS=(0x5f4d8,0x5f570,0x5f5c8)
UB_ROWS=((0xec0dbc,0xec0ff0,0xef3ec8),(0xec09ec,0xec0c20,0xfcaba8))
def centre(frame):
    require(len(frame)==256,'Source frame dimensions')
    # GBA 4bpp tiles: native four tile rows each 2→4 tile columns.
    return b''.join(bytes(32)+frame[i:i+64]+bytes(32) for i in range(0,256,64))
def build(hns,ub):
    require(sha256(hns).hexdigest()==HNS and sha256(ub).hexdigest()==UB,'Exact reviewed originals required')
    require(all(u32(ub,p)==BASE+PAL for p in PTRS),'Native palette anchors changed')
    require(set(u32(ub,PAL+8*i+4) for i in range(255))==set(range(0x1100,0x11ff)) and ub[PAL+255*8:PAL+256*8]==bytes(8),'Unbound palette bank11 changed')
    require(all(u32(ub,PAL+2048+8*i+4)==0x1200+i for i in range(104)) and ub[PAL+2048+104*8:PAL+2048+105*8]==bytes(8),'Unbound palette bank12 changed')
    table=bytearray(ub[PAL:PAL+2048+104*8]);palette_base=FREE+len(table)+5*8
    require(ub[FREE:palette_base+128]==b'\xff'*(palette_base+128-FREE),'Reserved span occupied')
    out=bytearray(ub);allowed=set()
    for k,((hid,fid,hw,hr,hp,hreflect,_,_),(info,desc,art)) in enumerate(zip(ROWS,UB_ROWS)):
        require(ptr(ub,GFX+fid*4)==info and ptr(ub,info+28)==desc and struct.unpack_from('<HH',ub,info+8)==(32,32),'Unbound native descriptor drift')
        require(all(ptr(ub,desc+i*8)==art+i*512 and u32(ub,desc+i*8+4)==512 for i in range(20)),'Unbound normal frame geometry drift')
        require(ptr(hns,ptr(hns,ptr(hns,HNS_GFX+hid*4)+28))==hw,'Source normal table drift')
        raw=b''.join(centre(hns[hw+i*256:hw+(i+1)*256]) for i in range(9))+b''.join(centre(hns[hr+i*256:hr+(i+1)*256]) for i in RUN_ORDER)
        out[art:art+len(raw)]=raw;allowed.update(range(art,art+len(raw)))
        tags=(0x1268+2*k,0x1269+2*k)
        for j,source in enumerate((hp,hreflect)):
            at=palette_base+32*(2*k+j);table.extend(struct.pack('<II',BASE+at,tags[j]));out[at:at+32]=hns[source:source+32];allowed.update(range(at,at+32))
        struct.pack_into('<HH',out,info+2,*tags);allowed.update(range(info+2,info+6))
    table.extend(bytes(8));out[FREE:FREE+len(table)]=table;allowed.update(range(FREE,FREE+len(table)))
    for p in PTRS:struct.pack_into('<I',out,p,BASE+FREE);allowed.update(range(p,p+4))
    require(all(x==y or i in allowed for i,(x,y) in enumerate(zip(out,ub))),'Unexpected ROM change')
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('hns','ub','output'):p.add_argument(k,type=Path)
    a=p.parse_args();b=build(a.hns.read_bytes(),a.ub.read_bytes())
    with a.output.open('xb') as f:f.write(b)
    print(sha256(b).hexdigest())
