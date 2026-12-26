"""Exact original FireRed save/record adapter. Common reviewed Cyndaquil only.
The entire canonical original remains authoritative; FR uses foreign location
MAPSEC_NONE and the original New Bark provenance is restored on return.
"""
from xgba_tardis_hoenn_roster import *
from xgba_tardis_party import FR_PARTY_COUNT,FR_PARTY,FR_FLAGS,FR_GET_POKEMON
from xgba_tardis_shared_potion import FR_LAYOUT
from xgba_tardis_hoenn_party import check_changes,check_crc
FR_STORAGE_SIZE=33744;FR_FOREIGN_MET=197 # MAPSEC_NONE: 197 ordered native map sections, Kanto starts at 88
FR_ITEMS=(0x310,42);FR_TM=(0x464,58);FR_KEY=(0x3b8,30);FR_TM_CASE=364;FR_KEY_OFFSET=0xf20
EMPTY=bytes(80)
def fr_eligible(raw):
    try:
        validate_mon(raw,len(raw)==80)
        _,_,b=unpack_record(raw+bytes(20) if len(raw)==80 else raw)
        return u16(b['G'],0)&2047==155 and met_location(raw)==HNS_NEW_BARK_MET
    except ValueError:return False
def project_fr_mon(raw):
    if not fr_eligible(raw):raise ValueError('Record unsupported in stock FireRed')
    _,_,b=unpack_record(raw+bytes(20) if len(raw)==80 else raw);g,m=b['G'],b['M']
    header=bytearray(raw[:32]);put16(header,30,0)
    growth=struct.pack('<HHIBBH',155,0,u32(g,4)&0x1fffff,g[8],g[9],0)
    met=(u16(m,2)&0x87ff)|(4<<11)
    misc=struct.pack('<BBHII',m[0],FR_FOREIGN_MET,met,u32(m,4)&0x3fffffff,u32(m,8)&0x87ffffff)
    return pack_record(header,dict(G=growth,A=b['A'],E=b['E'],M=misc),raw[80:])
def fr_id(raw):
    if len(raw) not in (80,100):raise ValueError('FR record size')
    pid,ot,b=unpack_record(raw+bytes(20) if len(raw)==80 else raw)
    if raw[18]!=2 or raw[19]!=2 or raw[27]&0xf0 or u16(raw,30) or u16(b['G'],0)!=155 or u16(b['G'],2) or u16(b['G'],10) or b['M'][1]!=FR_FOREIGN_MET or u32(b['M'],4)>>30:raise ValueError('Unreviewed native FR record')
    return pid,ot
def restore_fr_mon(original,actual):
    if fr_id(actual)!=validate_mon(original,len(original)==80):raise ValueError('FR identity mismatch')
    _,_,before=unpack_record(original+bytes(20) if len(original)==80 else original);_,_,now=unpack_record(actual+bytes(20) if len(actual)==80 else actual)
    g=bytearray(before['G']);a=bytearray(now['A']);m=bytearray(before['M']);header=bytearray(original[:32])
    if u32(now['G'],4)>0x1fffff:raise ValueError('Canonical experience overflow')
    put32(g,4,(u32(g,4)&~0x1fffff)|u32(now['G'],4));g[8:10]=now['G'][8:10]
    # The native action may teach or replace a reviewed common move. Move IDs
    # and their current PP are one atomic substructure, not independent deltas.
    # validate_mon below rejects unsupported IDs, duplicates, or impossible PP;
    # reprojecting must reproduce the exact native record.
    put32(m,4,(u32(m,4)&0xc0000000)|(u32(now['M'],4)&0x3fffffff))
    if len(actual)==100:
        if u32(actual,80) or actual[85]!=255:raise ValueError('Unreviewed FR party condition')
        hp,mhp=struct.unpack_from('<HH',actual,86)
        if hp>mhp:raise ValueError('FR HP overflow')
        put16(header,30,(u16(header,30)&0xc000)|(mhp-hp))
    result=pack_record(header,dict(G=bytes(g),A=bytes(a),E=now['E'],M=bytes(m)),actual[80:])
    validate_mon(result,len(result)==80)
    if project_fr_mon(result)!=actual:raise ValueError('Unreviewed FR native mutation or lossy metadata')
    return result
def fr_roster(raw,blank=False):
    gen,s=checked_sections(raw,FR_LAYOUT);b=s[1];n=raw[b+FR_PARTY_COUNT]
    if not 0<=n<=6:raise ValueError('Unreviewed FR party count')
    storage=b''.join(raw[s[i]:s[i]+FR_LAYOUT[i][1]] for i in range(5,14))
    if len(storage)!=FR_STORAGE_SIZE or storage[0]>=14:raise ValueError('FR storage geometry')
    if any(raw[b+FR_PARTY+100*i+19]&7 for i in range(n,6)):raise ValueError('FR hidden party ownership')
    roster=Roster(tuple(raw[b+FR_PARTY+i*100:b+FR_PARTY+(i+1)*100] for i in range(n)),tuple(storage[i:i+80] for i in range(BOX_START,BOX_END,80)))
    from xgba_tardis_fr_custody import owned_id
    ids=[owned_id(m) for m in (*roster.party,*roster.boxes) if m!=EMPTY]
    if len(set(ids))!=len(ids) or ((blank or not roster.party) and ids):raise ValueError('FR duplicate or occupied arrival')
    return roster
def write_fr(raw,replacement,*,who=None):
    fr_roster(raw,blank=who is not None)
    if not 0<=len(replacement.party)<=6 or len(replacement.boxes)!=420 or (not replacement.party and any(x!=EMPTY for x in replacement.boxes)):raise ValueError('FR replacement geometry')
    from xgba_tardis_fr_custody import owned_id
    ids=[owned_id(x) for x in (*replacement.party,*replacement.boxes) if x!=EMPTY]
    if len(ids)!=len(set(ids)):raise ValueError('FR replacement duplicate')
    gen,s=checked_sections(raw,FR_LAYOUT);b=s[1];z=s[0];out=bytearray(raw)
    out[b+FR_PARTY_COUNT]=len(replacement.party);out[b+FR_PARTY:b+FR_PARTY+600]=b''.join(replacement.party)+bytes(100*(6-len(replacement.party)))
    allowed={b+FR_PARTY_COUNT,*range(b+FR_PARTY,b+FR_PARTY+600)};changed={1}
    payload=b''.join(replacement.boxes)
    for i in range(5,14):
        start,length=FR_LAYOUT[i];lo=max(start,BOX_START);hi=min(start+length,BOX_END)
        if lo<hi:
            at=s[i]+lo-start;out[at:at+hi-lo]=payload[lo-BOX_START:hi-BOX_START];allowed.update(range(at,at+hi-lo));changed.add(i)
    if who is not None:
        out[z:z+8]=who.name;out[z+8]=who.gender;out[z+10:z+14]=who.trainer_id
        allowed|={*range(z,z+9),*range(z+10,z+14)};changed.add(0)
        if replacement.party:
            flag=FR_FLAGS+FR_GET_POKEMON//8;sid=1+flag//3968;at=s[sid]+flag%3968
            out[at]|=1<<(FR_GET_POKEMON%8);allowed.add(at);changed.add(sid)
    check_crc(out,s,FR_LAYOUT,changed);check_changes(raw,out,allowed,s,changed)
    if fr_roster(out)!=replacement or checked_sections(out,FR_LAYOUT)[0]!=gen:raise ValueError('FR native storage readback')
    return bytes(out)
