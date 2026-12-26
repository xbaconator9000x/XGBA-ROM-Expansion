"""Source-only candidate: reviewed Odyssey Coastal Road Pidgey -> stock FR.

Coordinator integration candidate, not end-to-end native acceptance.
Source custody remains byte-exact authoritative.
Exact stationary projection remains the default. The coordinator may opt
into the separately audited HP/PP/friendship overlay; other mutations fail closed.
"""
import struct
from xgba_tardis_party import pack_record, unpack_record, u16, u32, put16, put32, common_chars
from xgba_tardis_odyssey_shared import validate_pidgey, PIDGEY_ID
from xgba_tardis_fr_roster import FR_FOREIGN_MET
from xgba_tardis_hoenn_roster import Roster
EMPTY=bytes(80)

MOVES = (16, 45, 332, 0)
PP = (35, 40, 20, 0)

def require(ok, why):
    if not ok:
        raise ValueError(why)

# Pinned pret/pokefirered ce6406d8 include/constants/battle.h:
# single major statuses only, and the native toxic counter if badly poisoned.
# Odyssey status encoding is not audited; these are FR-only escrow bytes.
def valid_fr_status(value):
    return type(value) is int and (
        value in (0,1,2,3,4,5,6,7,8,16,32,64)
        or (0 <= value <= 0xfff and value & 0xff == 0x80)
    )

def project_fr(original):
    """Encode the exact pinned native Odyssey record as stock FR raw100.

    The foreign met location is a generic sentinel, not a claim that it was
    caught in Kanto. Preserve source custody unchanged. Stock Keen Eye is
    ability slot zero; normalize only the native ability selector bit.
    """
    original = validate_pidgey(original)
    h = bytearray(original[:32])
    g, a, e, m = (bytearray(original[i:i+12]) for i in (32,44,56,68))
    common_chars(h[8:18]); common_chars(h[20:27])
    require(h[18:20] == b'\x02\x02' and not (h[27]&0xf0)
            and h[28:32] == bytes(4), 'Unsupported Odyssey header')
    require(u16(g,0) == 16 and u16(g,2) == 0 and u16(g,10) == 0
            and g[8] == 0, 'Unsupported Pidgey metadata')
    require(struct.unpack_from('<4H',a) == MOVES
            and tuple(a[8:]) == PP, 'Unsupported Pidgey moves/PP')
    require(u32(m,4)&0x40000000 == 0 and u32(m,8) == 0,
            'Unsupported Pidgey egg/ribbons')
    require((u16(m,2)&127) == 3 and ((u16(m,2)>>11)&15) == 4,
            'Unsupported Pidgey met level or ball')
    require(u32(original,80)==0 and original[84:86]==b'\x03\xff'
            and 0<u16(original,86)==u16(original,88),
            'Unsupported Pidgey condition')
    # Keep the real source met-level, gender and ball. The game code is
    # normalized to the reviewed stock FR convention; source original
    # game and map are untouched in the authoritative custody record.
    m[1]=FR_FOREIGN_MET
    put16(m,2,(u16(m,2)&~0x780)|(4<<7))
    put32(m,4,u32(m,4)&0x3fffffff)
    put16(h,30,0)
    projected=pack_record(h,dict(G=bytes(g),A=bytes(a),E=bytes(e),M=bytes(m)),original[80:])
    require(fr_id(projected)==PIDGEY_ID,'Projected Pidgey identity mismatch')
    return projected

def fr_id(raw):
    """Narrow structural native ownership recognition; exact bytes are
    additionally checked against the canonical source by split_fr."""
    require(len(raw) in (80,100),"Invalid native FR Pidgey record size")
    pid,ot,b=unpack_record(raw+bytes(20) if len(raw)==80 else raw)
    require((pid,ot)==PIDGEY_ID,'Unexpected Odyssey Pidgey ownership')
    g,a,m=b['G'],b['A'],b['M']
    require(raw[18:20]==b'\x02\x02' and u16(raw,30)==0
            and not(raw[27]&0xf0) and u16(g,0)==16 and u16(g,2)==0
            and u16(g,10)==0 and g[8]==0 and m[1]==FR_FOREIGN_MET
            and u16(m,2)&0x7fff==(3|(4<<7)|(4<<11))
            and u32(m,4)>>30==0 and u32(m,8)==0,
            'Unsupported native FR Pidgey metadata')
    require(struct.unpack_from('<4H',a)==MOVES and all(n<=cap for n,cap in zip(a[8:],PP))
            and (len(raw)==80 or (raw[84:86]==b'\x03\xff' and valid_fr_status(u32(raw,80))
            and 0<=u16(raw,86)<=u16(raw,88))),'Unsupported native FR Pidgey moves/condition')
    return pid,ot

def rawid(raw):
    return struct.unpack_from('<II',raw)

def split_fr(roster, original):
    """Strip exactly one projected record before canonical reconcile."""
    expected=project_fr(original)
    require(not any(rawid(m)==PIDGEY_ID for m in roster.boxes if m!=EMPTY),
            'Odyssey Pidgey boxed mutation unsupported')
    found=[i for i,m in enumerate(roster.party) if rawid(m)==PIDGEY_ID]
    require(len(found)==1,'Missing/duplicate Odyssey Pidgey')
    pos=found[0]
    require(roster.party[pos]==expected,'Unreviewed native FR Pidgey mutation')
    return Roster(tuple(m for i,m in enumerate(roster.party) if i!=pos),roster.boxes),pos

def split_fr_condition(roster, original):
    """Remove exactly one owned native party or PC record.

    BoxMonRestorePP and BoxMonToMon in pinned FR source heal PP and clear
    the party-only status and HP. This adapter never guesses an Odyssey box
    format; retain the explicit FR slot until withdrawal in FR is observed.
    """
    from xgba_tardis_odyssey_pidgey_condition import read_fr_condition, read_fr_box
    found=[i for i,m in enumerate(roster.party) if rawid(m)==PIDGEY_ID]
    boxed=[i for i,m in enumerate(roster.boxes) if m!=EMPTY and rawid(m)==PIDGEY_ID]
    require(len(found)+len(boxed)==1,"Missing/duplicate Odyssey Pidgey")
    if boxed:
        pos=boxed[0]
        condition=read_fr_box(original,roster.boxes[pos])
        boxes=list(roster.boxes);boxes[pos]=EMPTY
        return Roster(roster.party,tuple(boxes)),pos,condition,True
    pos=found[0]
    condition=read_fr_condition(original,roster.party[pos])
    return Roster(tuple(m for i,m in enumerate(roster.party) if i!=pos),roster.boxes),pos,condition,False

def with_fr(roster, original, position=None, *, condition=None, box_slot=None):
    """Add a single visible Pidgey; capacity fails instead of replacement."""
    require(not any(rawid(m)==PIDGEY_ID for m in (*roster.party,*roster.boxes) if m!=EMPTY),
            'Duplicate Odyssey Pidgey ownership')
    if box_slot is not None:
        from xgba_tardis_odyssey_pidgey_condition import native_fr_box
        require(type(box_slot) is int and 0<=box_slot<420 and roster.boxes[box_slot]==EMPTY,
                "Odyssey Pidgey FireRed box slot unavailable")
        boxes=list(roster.boxes);boxes[box_slot]=native_fr_box(original,condition)
        return Roster(roster.party,tuple(boxes))
    require(len(roster.party)<6,'No free party slot for Odyssey Pidgey')
    pos=len(roster.party) if position is None else position
    require(type(pos)==int and 0<=pos<=len(roster.party),'Invalid Pidgey party slot')
    party=list(roster.party)
    if condition is None: card=project_fr(original)
    else:
        from xgba_tardis_odyssey_pidgey_condition import native_fr_condition
        card=native_fr_condition(original,condition)
    party.insert(pos,card)
    return Roster(tuple(party),roster.boxes)
