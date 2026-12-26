"""Native seen/caught flag merge, exact reviewed FR/H&S profiles only.

Keep native dex layout, regional/national unlocks, ordering, local unknown
species and story state. The current semantic witness set is restricted
National IDs actually observed in the native Kanto and Johto runs: Bulbasaur,
Charmander, Caterpie, Pidgey, Rattata, Cyndaquil, Totodile, Sentret,
Hoothoot, Ledyba and Spinarak.
"""
from dataclasses import dataclass
from hashlib import sha256
from xgba_tardis_shared_potion import EXPECTED_TABLE,checked_sections
from xgba_tardis_fr_roster import FR_LAYOUT
from xgba_tardis_hoenn_party import check_crc,check_changes
import struct
NATIONAL=(1,4,10,16,19,155,158,161,163,165,167)
PINS={'hns':'2943c31b8ae129bf757a1ceb416bc8f661ed0740bcee0327f8c7afa0c7210fd5','fr':'d2e795694f5a29b97b9b576735cc2ecf793d0759b1a4a97b4dda6cbd85e23935'}
LAYOUT={'hns':EXPECTED_TABLE,'fr':FR_LAYOUT}
@dataclass(frozen=True)
class Dex:
    seen:frozenset
    caught:frozenset

def verify_rom(rom,mode):
    if mode not in PINS or sha256(rom).hexdigest()!=PINS[mode]:raise ValueError('Unreviewed native Dex cartridge')
    # ROM-native gSaveBlock header seen copy offsets, independently confirmed
    # by actual native Cyndaquil acquisition and actual FR Pidgey catch.
    want=(0x39c0,0x39c0) if mode=='hns' else (0x5f8,0x3a18)
    if struct.unpack_from('<II',rom,0x15c)!=want:raise ValueError('Native Dex header offset drift')

def field(s,mode,block,offset):
    if block==0:return s[0]+offset,0
    for sid in range(1,5):
        start,size=LAYOUT[mode][sid]
        if start<=offset<start+size:return s[sid]+offset-start,sid
    raise ValueError('Dex native logical offset outside checked Flash sections')

def banks(s,mode):
    # H&S exact native seen/caught arrays spaced 191 bytes; FR owned/seen
    # SaveBlock2 offsets + 2 redundant seen copies in SaveBlock1.
    return (((1,0x39c0),),((1,0x3a7f),),191) if mode=='hns' else (((0,0x5c),(1,0x5f8),(1,0x3a18)),((0,0x28),),52)

def raw_field(raw,s,mode,desc,size):
    b,o=desc
    return bytes(raw[field(s,mode,b,o+i)[0]] for i in range(size))

def read(raw,mode):
    if mode not in LAYOUT:raise ValueError('Unsupported Dex native profile')
    _,s=checked_sections(raw,LAYOUT[mode]);seen,caught,n=banks(s,mode)
    se=tuple(raw_field(raw,s,mode,x,n) for x in seen);ca=tuple(raw_field(raw,s,mode,x,n) for x in caught)
    if any(x!=se[0] for x in se) or any(x!=ca[0] for x in ca):raise ValueError('Inconsistent native Dex copies')
    def flags(bb):return frozenset(i for i in NATIONAL if bb[(i-1)//8]&(1<<((i-1)%8)))
    d=Dex(flags(se[0]),flags(ca[0]))
    if not d.caught<=d.seen:raise ValueError('Native caught not seen')
    return d

def merge(*rows):
    seen=frozenset().union(*(x.seen for x in rows));caught=frozenset().union(*(x.caught for x in rows))
    if not caught<=seen or not seen<=frozenset(NATIONAL):raise ValueError('Unreviewed national Dex flags')
    return Dex(seen,caught)

def project(raw,mode,dex):
    old=read(raw,mode);target=merge(old,dex);g,s=checked_sections(raw,LAYOUT[mode]);out=bytearray(raw);allowed=set();changed=set()
    seen,caught,n=banks(s,mode)
    for ids,desc in ((target.seen,seen),(target.caught,caught)):
        for i in ids:
            for b,o in desc:
                pos,sid=field(s,mode,b,o+(i-1)//8);out[pos]|=1<<((i-1)%8);allowed.add(pos);changed.add(sid)
    check_crc(out,s,LAYOUT[mode],changed);check_changes(raw,out,allowed,s,changed)
    if read(out,mode)!=target or checked_sections(out,LAYOUT[mode])[0]!=g:raise ValueError('Native Dex projection readback')
    return bytes(out)
