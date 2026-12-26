"""Exact native FR Pallet Bulbasaur party projection into Unbound 2.1.1.1.

The canonical Kanto raw100 record is retained verbatim. Borrius has no
reviewed Pallet map section; its foreign 255 marker is displayed by this ROM
as a fateful encounter. The actual FR Pallet map/level remain canonical, not
a claim of a local or event encounter. Only the native party record is
reviewed; no native boxed form, new moves/items, evolution or mutation.
"""
import struct
from xgba_tardis_party import unpack_record,pack_record,u16,u32,put16

UB_FOREIGN_MET=255
UB_POKEBALL=3
FR_PALLET_MET=88
FR_POKEBALL=4

def require(ok,msg):
    if not ok:raise ValueError(msg)

def ub_project_fr_starter(raw):
    from xgba_tardis_fr_custody import starter_id,starter_pp
    require(len(raw)==100,'Unreviewed Unbound boxed Pallet starter')
    starter_id(raw)
    _,_,parts=unpack_record(raw);g=parts['G'];m=bytearray(parts['M'])
    require(u32(g,4)<=0x1fffff,'Unreviewed Unbound starter experience width')
    header=bytearray(raw[:32]);header[28:32]=bytes(4)
    growth=struct.pack('<HHIBBH',1,0,u32(g,4),g[8],g[9],UB_POKEBALL)
    m[1]=UB_FOREIGN_MET;put16(m,2,u16(m,2)&~0x7800)
    return bytes(header)+growth+starter_pp(parts['A'],'fr','ub',raw[84])+parts['E']+bytes(m)+raw[80:100]

def ub_fr_starter_id(raw):
    """Validate native unencrypted layout against the exact inverse schema."""
    from xgba_tardis_fr_custody import starter_id,starter_pp
    require(len(raw)==100 and raw[28:32]==bytes(4) and u16(raw,32)==1 and u16(raw,42)==UB_POKEBALL and raw[69]==UB_FOREIGN_MET and not u16(raw,70)&0x7800,'Unreviewed Unbound Pallet party record')
    g=bytearray(raw[32:44]);put16(g,10,0)
    m=bytearray(raw[68:80]);m[1]=FR_PALLET_MET;put16(m,2,u16(m,2)|(FR_POKEBALL<<11))
    # The reconstructed FR checksum is for shape validation only. No new
    # acquisition enters the canonical ledger via this inverse.
    candidate=pack_record(raw[:32],dict(G=bytes(g),A=starter_pp(raw[44:56],'ub','fr',raw[84]),E=raw[56:68],M=bytes(m)),raw[80:100])
    ident=starter_id(candidate)
    require(ub_project_fr_starter(candidate)==raw,'Unreviewed Unbound Pallet record fields')
    return ident

def ub_restore_fr_starter(original,actual,who):
    from xgba_tardis_fr_custody import starter_id
    require(ub_fr_starter_id(actual)==starter_id(original,who),'Unbound Pallet ownership mismatch')
    require(ub_project_fr_starter(original)==actual,'Unreviewed Unbound Pallet mutation: retain canonical custody')
    return original
