"""Reviewed native FireRed normal-walking saved player ObjectEvent.
No generic graphics IDs or arbitrary bytes; derived independently from actual
male and female native Pallet arrival saves with matching event structures.
"""
from xgba_tardis_shared_potion import checked_sections,FR_LAYOUT,identity
from xgba_tardis_fr_roster import check_crc,check_changes

FR_ARRIVAL="38b4c9587f5953ebd9dd857ebc839771ba7ec9a3efd1dfa91a273dacbce1f487"
OBJECT=0x6a0
GFX=OBJECT+5

def retarget(before,after):
    g,s=checked_sections(before,FR_LAYOUT);h,t=checked_sections(after,FR_LAYOUT)
    if (g,s)!=(h,t):raise ValueError('Native FireRed save bank changed')
    old=identity(before,s[0]).gender;new=identity(after,t[0]).gender
    if old==new:return after
    at=s[1]+OBJECT;row=after[at:at+32]
    # Exact reviewed player record: active, player, tracked localId FF,
    # graphics 0 or 7, normal movement type 0B. Special modes refuse.
    if row[:5]!=bytes.fromhex('c180010000') or row[5]!=7*old or row[6:9]!=bytes.fromhex('0b00ff') or before[at:at+32]!=row:
        raise ValueError('No reviewed normal FireRed player ObjectEvent for gender change')
    out=bytearray(after);out[at+5]=7*new
    check_crc(out,t,FR_LAYOUT,[1]);check_changes(after,out,{at+5},t,[1]);return bytes(out)

def first_phonebox(before,after):
    """Fill the verified empty saved map-local template on first arrival only.
    Exact stock arrival only; no runtime objects are fabricated or replaced.
    The inserted template matches the locally authored prepared ROM's native
    object, as independently saved by actual fresh native male/female gameplay.
    """
    from hashlib import sha256
    import struct
    if sha256(before).hexdigest()!=FR_ARRIVAL:
        raise ValueError('Unreviewed first FireRed arrival; no map template rewrite')
    g,s=checked_sections(before,FR_LAYOUT);h,t=checked_sections(after,FR_LAYOUT)
    if (g,s)!=(h,t) or struct.unpack_from('<hhBB',after,t[1])!=(6,8,3,0):
        raise ValueError('First FireRed arrival changed geometry')
    at=t[1]+0x928
    if before[at:at+24]!=bytes(24) or after[at:at+24]!=bytes(24):
        raise ValueError('FireRed saved map-local template collision')
    # Authored TARDIS template: local ID4, gfx152, x20/y13, elevation3,
    # stationary direction8, no trainer/flag, authored script pointer.
    template=struct.pack('<BBHhhBBHIIHH',4,152,0,20,13,3,8,0,0,0x08ffe054,0,0)
    assert len(template)==24
    out=bytearray(after);out[at:at+24]=template
    check_crc(out,t,FR_LAYOUT,[1]);check_changes(after,out,set(range(at,at+24)),t,[1]);return bytes(out)
