"""Exact pinned H&S 2.0.6 native New Bark Flash adapter; no donor bytes."""
from pathlib import Path
from hashlib import sha256
from dataclasses import dataclass
import struct as s
from xgba_whole_rocket_transfer import checksum

def U16(raw, off): return s.unpack_from("<H",raw,off)[0]
def U32(raw, off): return s.unpack_from("<I",raw,off)[0]

HNS_SHA='cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191'
TABLE=0xD5D9B0
EXPECTED_TABLE=((0,3892),(0,3968),(3968,3968),(7936,3968),(11904,3856),(0,3968),(3968,3968),(7936,3968),(11904,3968),(15872,3968),(19840,3968),(23808,3968),(27776,3968),(31744,2400))
NAMES=('emerald','rocket','heart-soul')
MEDICINE=0xE28
HNS_POTION=28
SIG=0x08012025

@dataclass(frozen=True)
class Flash:
    start:int
    generation:int
    key:int
    x:int
    y:int
    group:int
    map:int
    potion_qty:int

def layout(rom):
    b=Path(rom).read_bytes()
    if sha256(b).hexdigest()!=HNS_SHA:raise ValueError('Wrong original H&S executable SHA256')
    f=tuple(s.iter_unpack('<HH',b[TABLE:TABLE+14*4]))
    if f!=EXPECTED_TABLE:raise ValueError('Wrong H&S ROM-native Flash section table')
    return f

def hns_slot(rom,raw):
    f=layout(rom)
    if len(raw)!=0x20000:raise ValueError('H&S requires a 128 KiB Flash')
    good=[]; observed=[]
    for bank in (0,0xe000):
        ids={};broken=False
        for off in range(bank,bank+14*4096,4096):
            ident,check,sig,ctr=s.unpack_from('<HHII',raw,off+0xff4)
            if sig==SIG and ident<14:
                observed.append(ctr)
                if ident in ids or checksum(raw[off:off+f[ident][1]])!=check:
                    broken=True
                ids[ident]=(off,ctr)
            else:
                broken=True
        if not broken and len(ids)==14 and len({v for _,v in ids.values()})==1:
            good.append((ids[0][1],ids[0][0],ids[1][0]))
    if not good or (len(good)==2 and good[0][0]==good[1][0]):
        raise ValueError('No unambiguous fully checked H&S save generation')
    ctr,keybase,base=max(good)
    if any(v>ctr for v in observed):raise ValueError('Refusing a newer partial/corrupt H&S generation')
    if U32(raw,base)!=5:raise ValueError('Unknown H&S save-block revision')
    key=U16(raw,keybase+0xac)
    x,y,g,m=s.unpack_from('<hhBB',raw,base+4)
    item,encrypted=s.unpack_from('<HH',raw,base+MEDICINE)
    n=encrypted^key
    if (item,n) not in ((0,0),(HNS_POTION,1)):
        raise ValueError('Restricted Medicine slot is neither empty nor one Potion')
    return Flash(base,ctr,key,x,y,g,m,n)

def hns_potion(rom,raw,qty):
    slot=hns_slot(rom,raw)
    if qty not in (0,1) or qty==slot.potion_qty:
        raise ValueError('Only one debit/credit is permitted')
    if (slot.group,slot.map)!=(0,0):raise ValueError('H&S proof only supports outdoor New Bark')
    at=slot.start
    result=bytearray(raw)
    s.pack_into('<HH',result,at+MEDICINE,HNS_POTION if qty else 0,qty^slot.key)
    s.pack_into('<H',result,at+0xff6,checksum(result[at:at+EXPECTED_TABLE[1][1]]))
    final=hns_slot(rom,result)
    assert (final.x,final.y,final.group,final.map,final.generation)==(slot.x,slot.y,slot.group,slot.map,slot.generation)
    assert {i-at for i,(a,b) in enumerate(zip(raw,result)) if a!=b}<=set(range(MEDICINE,MEDICINE+4))|{0xff6,0xff7}
    return bytes(result)

def starter_witness(rom, raw):
    """Read the original 2.0.6 cartridge's persisted first-party unlock."""
    active=hns_slot(rom,raw)
    image=Path(rom).read_bytes()
    flags=U32(image,0x150)
    count_off=U32(image,0x190)
    if (flags,count_off)!=(0x198c,0x238):raise ValueError("Wrong H&S embedded save offsets")
    sections={}
    for at in range(0,0x1c000,0x1000):
        ident,crc,sig,ctr=s.unpack_from("<HHII",raw,at+0xff4)
        if sig==SIG and ctr==active.generation and ident<14 and checksum(raw[at:at+EXPECTED_TABLE[ident][1]])==crc:
            if ident in sections: raise ValueError("Ambiguous active H&S section")
            sections[ident]=at
    if len(sections)!=14:raise ValueError("Missing active H&S section")
    if sections[1]!=active.start:raise ValueError("Unexpected active H&S default layout")
    flag_no=0x0890
    rel=flags+flag_no//8-EXPECTED_TABLE[2][0]
    return raw[active.start+count_off],bool(raw[sections[2]+rel]&(1<<(flag_no%8))),active
