"""Exact male H&S Gold native walking/running and RR trainer back animation.
Private cartridge adaptation only; no embedded art. Other modes not mapped.
"""
import struct
from xgba_foreign_ghost_rowlet_pages import check,digest
from xgba_foreign_ghost_fr_diagnostic import literal_lz,align
from xgba_tardis_ghost_grey_direct_mono import mono_palette
from xgba_tardis_fr_johto_avatar import RUN_ORDER,HNS

BASE=0x08000000;FREE=0x1fe4000;END=0x1fe8000
def u16(b,o):return struct.unpack_from('<H',b,o)[0]
def u32(b,o):return struct.unpack_from('<I',b,o)[0]
def avatar(hns,target,kind):
    check(digest(hns)==HNS,'exact H&S Gold donor required')
    out=bytearray(target);check(target[FREE:END]==b'\xff'*(END-FREE),'avatar scratch occupied');cursor=FREE
    def append(x):
        nonlocal cursor
        q=cursor;cursor=align(q+len(x));check(cursor<=END,'avatar scratch overflow');out[q:q+len(x)]=x;return BASE+q
    def putptr(a,v):struct.pack_into('<I',out,a,v)
    if kind=='rr':
        gt=0xeb1000;desc=0xeb140c;frames=0xeb3810;walk=0xeb8810;run=walk+9*256
        palbase=0x35ccc8;check(u32(target,0x5f4d8)==BASE+palbase,'RR palettes drift')
        rows=bytearray(target[palbase:palbase+451*8]);end=target[palbase+451*8:palbase+452*8]
        check(end==bytes.fromhex('00000000ff110000'),'RR palette terminator drift')
    elif kind=='ghost':
        gt=u32(target,0x5f2f4)-BASE;desc=0x3a3bb0;frames=0x3a00a0;walk=0x35bb68;run=0x35c768
        palbase=u32(target,0x5f4d8)-BASE
        rows=bytearray(target[palbase:palbase+20*8]);end=target[palbase+20*8:palbase+21*8]
        check(end==bytes.fromhex('00000000ff110000'),'Ghost installed palette terminator drift')
    else:raise ValueError('unreviewed avatar target')
    check(u32(target,gt)==BASE+desc and u32(target,desc+28)==BASE+frames,'native player descriptor drift')
    check(struct.unpack_from('<HH',target,desc+8)==(16,32),'avatar dimensions')
    check(all(u32(target,frames+8*i)==BASE+walk+256*i and u16(target,frames+8*i+4)==256 for i in range(9)),'native walk frames drift')
    check(all(u32(target,frames+8*(i+9))==BASE+run+256*i and u16(target,frames+8*(i+9)+4)==256 for i in range(11)),'native run frames drift')
    check(not {0x111d,0x111f}&{u16(rows,i+4) for i in range(0,len(rows),8)},'avatar palette tag occupied')
    out[walk:walk+9*256]=hns[0x51f954:0x51f954+9*256]
    out[run:run+11*256]=b''.join(hns[0x520254+256*i:0x520254+256*(i+1)] for i in RUN_ORDER)
    for tag,src in ((0x111d,0x51f934),(0x111f,0x51f914)):
        pal=hns[src:src+32];pal=mono_palette(pal) if kind=='ghost' else pal
        rows.extend(struct.pack('<IHxx',append(pal),tag))
    rows.extend(end);p=append(rows)
    for a in (0x5f4d8,0x5f570,0x5f5c8):
        check(u32(target,a)==BASE+palbase,'native palette reference drift');putptr(a,p)
    struct.pack_into('<HH',out,desc+2,0x111d,0x111f)
    if kind=='rr':
        # Actual expanded RR back portrait binding, not the unused legacy Red sheet.
        check(u32(target,0x1149b80)==BASE+0x11c4f4c and u16(target,0x1149b84)==0,'RR expanded palette binding drift')
        check(all(u32(target,0x1149a78+8*i)==BASE+0x11c2f4c+2048*i and u16(target,0x1149a7c+8*i)==2048 for i in range(4)),'RR expanded native trainer frames drift')
        out[0x11c2f4c:0x11c2f4c+4*2048]=b''.join(hns[0x71a068+i*2048:0x71a068+(i+1)*2048] for i in (3,0,1,2))
        putptr(0x1149b80,append(literal_lz(hns[0x713fc8:0x713fe8])))
    return bytes(out)
