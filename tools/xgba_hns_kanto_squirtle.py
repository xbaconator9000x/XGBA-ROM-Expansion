"""Pallet Squirtle custody in the reviewed Heart & Soul native species registry.

Origin is classic FireRed Squirtle; the pinned destination already has the
same species, stats, Torrent, and all three move semantics. Retain destination
balance (Bubble base power 40) and imported legitimately learned moves.
"""
import struct
from xgba_ghost_foreign_squirtle import squirtle_id
from xgba_tardis_party import unpack_record,pack_record,u16,u32,put16
from xgba_foreign_ghost_rowlet_pages import check,digest
from xgba_foreign_rr_battle_diagnostic import enc
from xgba_shared_dex_hns import text_at

PIN='5d72afe520b60a02a400b153ed3d36def8adb1246a5e2ed4a416d27c6df7e6b2'
SQUIRTLE=7
WATER=12
PALLET_MET=20

def verify_native_registry(rom):
    """Audit the exact running combined private H&S cartridge."""
    from xgba_battle_sprite_framing import HEART_SOUL_FRAMED
    from xgba_origin_follower_palette import HEART_SOUL_GHOST_FOLLOWER
    from xgba_tardis_visual_polish import HNS_COMBINED_DOOR,HNS_DOOR_ONLY
    check(digest(rom) in (PIN,HEART_SOUL_FRAMED,HEART_SOUL_GHOST_FOLLOWER,HNS_DOOR_ONLY,HNS_COMBINED_DOOR),'unreviewed Johto Squirtle destination')
    species=u32(rom,0x1bc)-0x08000000
    moves=u32(rom,0x1cc)-0x08000000
    row=rom[species+7*268:species+8*268]
    check(row[:8]==bytes((44,48,65,43,50,64,WATER,WATER))
          and row[44:57].startswith(enc('SQUIRTLE')) and u16(row,24)==67,
          'Johto native Squirtle identity or stats drift')
    expected={33:('TACKLE',1,1,0,40,100,35),39:('TAIL WHIP',16,1,2,0,100,30),145:('BUBBLE',1,WATER,1,40,100,30)}
    for ident,(name,effect,typ,cat,power,acc,pp) in expected.items():
        r=rom[moves+68*ident:moves+68*(ident+1)];v=u16(r,10)
        check(text_at(rom,u32(r,0))==enc(name).hex()
              and (u16(r,8),v&31,(v>>5)&3,v>>7,u16(r,12)&127,r[14])==(effect,typ,cat,power,acc,pp),
              'Johto native imported move drift')
    return True

def hns_project_squirtle(raw):
    squirtle_id(raw)
    _,_,p=unpack_record(raw)
    g,m,header=bytearray(p['G']),bytearray(p['M']),bytearray(raw[:32])
    put16(g,0,SQUIRTLE|(WATER<<11))
    put16(g,10,1)
    m[1]=PALLET_MET
    put16(m,2,u16(m,2)&~0x7800)
    put16(header,30,u16(raw,88)-u16(raw,86))
    return pack_record(header,{**p,'G':g,'M':m},raw[80:])

def hns_restore_squirtle(original,actual,who=None):
    """Preserve current native HP, PP, XP, friendship and EVs exactly.

    Reject all unreviewed mutations, no implicit evolution, move/item
    remapping or clamping. For all allowed data, reprojection must be exact.
    """
    squirtle_id(original,who)
    expected=hns_project_squirtle(original)
    _,_,before=unpack_record(original);_,_,after=unpack_record(actual)
    check(actual[:28]==expected[:28],'Johto Squirtle identity drift')
    check(after['M']==unpack_record(expected)[2]['M'],'Johto Squirtle origin/IV drift')
    g=bytearray(after['G'])
    check(u16(g,0)==SQUIRTLE|(WATER<<11) and u16(g,10)==1,'Johto Squirtle species/ball drift')
    put16(g,0,SQUIRTLE);put16(g,10,0)
    canonical=pack_record(original[:32],{**after,'G':g,'M':before['M']},actual[80:])
    squirtle_id(canonical,who)
    check(hns_project_squirtle(canonical)==actual,'Johto canonical inverse mismatch')
    return canonical
