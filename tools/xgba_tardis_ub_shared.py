"""Restricted Unbound native shared party and extended Potion bag.

Exact CFRU native profile: distinct section signature, unencrypted ordered
party, 32-bit count, extended raw bag/keys, different machine policy. Native
box projection covers only the first fourteen proven 30-slot boxes with
reviewed compressed records; all other native storage must stay untouched.
"""
import struct
from hashlib import sha256
from xgba_tardis_hoenn_roster import Roster,validate_mon,met_location,HNS_NEW_BARK_MET,BOX_START,BOX_END
from xgba_tardis_party import unpack_record,u16,u32
from xgba_tardis_unbound_bag_witness import banks,checksum,LAYOUT,extension,POCKETS,TAILS,EXT_BASE
EMPTY=bytes(80);VAC=bytes(85)+b'\xff'+bytes(14)
UB_PARTY_COUNT=0x34;UB_PARTY=0x38;UB_FLAG_OFFSET=0xfe5
UB_STORAGE_SIZE=33744;UB_FOREIGN_MET=255
UB_BOX_SLOTS=420;UB_BOX_START=4;UB_BOX_STRIDE=58;UB_BOX_END=UB_BOX_START+UB_BOX_SLOTS*UB_BOX_STRIDE
# Whole untouched native first-arrival storage fingerprint. Do NOT infer box offsets.
UB_STORAGE_EMPTY_SHA="f3d408e349a5de41bef12a82ab331ffd0a6abe3d1580cd36a330746cac823a18"
def require(x,msg):
    if not x:raise ValueError(msg)
def native_ub_party(raw):
    boxed=len(raw)==80
    validate_mon(raw,boxed);_,_,parts=unpack_record(raw+bytes(20) if boxed else raw)
    g=parts['G'];m=bytearray(parts['M'])
    require(u16(g,0)&2047==155 and met_location(raw)==HNS_NEW_BARK_MET,'Record unsupported in Unbound witness')
    header=bytearray(raw[:32]);header[28:32]=bytes(4)
    growth=struct.pack('<HHIBBH',155,0,u32(g,4)&0x1fffff,g[8],g[9],3)
    m[1]=UB_FOREIGN_MET
    return bytes(header)+growth+parts['A']+parts['E']+bytes(m)+(bytes(20) if boxed else raw[80:100])
def compress_reviewed(party):
    ub_id(party)
    require(len(party)==100 and party[27:32]==bytes(5) and party[43]==0 and party[62:69]==bytes(7) and party[76:84]==bytes(8),'Unreviewed compressed fields')
    moves=struct.unpack_from('<4H',party,44)
    require(moves==(33,43,52,0) and party[52:55]==bytes((35,30,25)) and party[55] in (0,35),'Unreviewed move/PP')
    return party[:28]+party[32:43]+sum(v<<(10*i) for i,v in enumerate(moves)).to_bytes(5,'little')+party[56:62]+b'\0'+party[69:76]
def ub_eligible(raw):
    try:
        native=native_ub_party(raw)
        if len(raw)==80:compress_reviewed(native)
        return True
    except ValueError:return False
def project_ub_mon(raw):
    native=native_ub_party(raw)
    return compress_reviewed(native) if len(raw)==80 else native
def ub_id(raw):
    if len(raw)==100 and u16(raw,32)==1:
        from xgba_tardis_ub_fr_custody import ub_fr_starter_id
        return ub_fr_starter_id(raw)
    if len(raw)==58:
        require(raw[18]==2 and raw[19]==2 and raw[27]==0 and u16(raw,28)==155 and u16(raw,30)==0 and raw[38]==3 and raw[51]==UB_FOREIGN_MET,'Unreviewed native UB compressed record')
    else:
        require(len(raw)==100 and raw[18]==2 and raw[19]==2 and raw[28:32]==bytes(4) and u16(raw,32)==155 and u16(raw,34)==0 and u16(raw,42)==3 and raw[69]==UB_FOREIGN_MET,'Unreviewed native UB record')
    return struct.unpack_from('<II',raw)
def restore_ub_mon(original,actual):
    require(ub_id(actual)==validate_mon(original,len(original)==80),'Unreviewed UB ownership')
    expected=native_ub_party(original)
    if len(actual)==58:
        require(compress_reviewed(expected)==actual,'Unreviewed UB compressed mutation')
        out=original[:80];validate_mon(out,True);return out
    if len(original)==80:
        # Only proven native withdrawal stat tuple for this reviewed fixture.
        require(actual[80:]==bytes.fromhex('0000000008ff1a001a000f000e000f0010000b00'),'Unreviewed withdrawal battle stats')
        original=original+actual[80:];expected=native_ub_party(original)
    # Native storage restores PP for the unused move. The value has no
    # gameplay meaning and canonical source keeps the original zero.
    if actual[55]==35 and expected[55]==0 and u16(actual,50)==0:
        actual=actual[:55]+b'\0'+actual[56:]
    require(expected==actual,'Unreviewed UB record mutation')
    return original
def ub_storage(raw,s):
    return b''.join(raw[s[i]:s[i]+LAYOUT[i][1]] for i in range(5,14))
def ub_roster(raw,blank=False):
    gen,s=banks(raw);b=s[1];n=u32(raw,b+UB_PARTY_COUNT)
    require(0<=n<=6,'Unreviewed UB party count')
    records=tuple(raw[b+UB_PARTY+100*i:b+UB_PARTY+100*(i+1)] for i in range(6))
    require(all(x==VAC for x in records[n:]),'Unreviewed UB vacant party template')
    st=ub_storage(raw,s)
    require(st[0]<14,'Unsupported native current box outside projected window')
    masked=b'\0'+st[1:UB_BOX_START]+bytes(UB_BOX_END-UB_BOX_START)+st[UB_BOX_END:]
    require(len(st)==UB_STORAGE_SIZE and sha256(masked).hexdigest()==UB_STORAGE_EMPTY_SHA,'Unreviewed changed UB storage outside reviewed first fourteen boxes')
    box=tuple(st[i:i+UB_BOX_STRIDE] for i in range(UB_BOX_START,UB_BOX_END,UB_BOX_STRIDE))
    boxes=tuple(EMPTY if x==bytes(UB_BOX_STRIDE) else x for x in box)+(EMPTY,)*(420-UB_BOX_SLOTS)
    ids=[ub_id(r) for r in (*records[:n],*boxes) if r!=EMPTY]
    require(len(set(ids))==len(ids) and not((blank or not n) and ids),'Duplicate or occupied UB arrival')
    return Roster(records[:n],boxes)
def write_ub(raw,replacement,*,who=None):
    prior=ub_roster(raw,blank=who is not None)
    require(0<=len(replacement.party)<=6 and (replacement.party or all(x==EMPTY for x in replacement.boxes)) and len(replacement.boxes)==420 and replacement.boxes[UB_BOX_SLOTS:]==(EMPTY,)*(420-UB_BOX_SLOTS),'Native UB first fourteen boxes only')
    ids=[ub_id(x) for x in (*replacement.party,*replacement.boxes) if x!=EMPTY];require(len(ids)==len(set(ids)),'Duplicate UB roster')
    gen,s=banks(raw);b=s[1];z=s[0];out=bytearray(raw);struct.pack_into('<I',out,b+UB_PARTY_COUNT,len(replacement.party))
    out[b+UB_PARTY:b+UB_PARTY+600]=b''.join(replacement.party)+VAC*(6-len(replacement.party))
    allow={*range(b+UB_PARTY_COUNT,b+UB_PARTY_COUNT+4),*range(b+UB_PARTY,b+UB_PARTY+600)};changed={1}
    payload=b''.join(bytes(UB_BOX_STRIDE) if x==EMPTY else x for x in replacement.boxes[:UB_BOX_SLOTS])
    require(len(payload)==UB_BOX_END-UB_BOX_START,'UB compressed box payload')
    for i in range(5,14):
        start,length=LAYOUT[i];lo=max(start,UB_BOX_START);hi=min(start+length,UB_BOX_END)
        if lo<hi:
            at=s[i]+lo-start;out[at:at+hi-lo]=payload[lo-UB_BOX_START:hi-UB_BOX_START];allow.update(range(at,at+hi-lo));changed.add(i)
    if who is not None:
        old_gender=raw[z+8]
        require(old_gender in (0,1) and who.gender in (0,1),'Unreviewed UB native gender')
        if old_gender!=who.gender:
            # Exact independently native male/female Shadow Base player rows.
            # The native ordinary postescape town save uses the other reviewed
            # bit in byte2. Only normal player movement and local ID FF allowed.
            at=b+0x6a0;row=raw[at:at+32]
            require(row[:5] in (bytes.fromhex('c180810000'),bytes.fromhex('c180010000')) and row[5]==7*old_gender and row[6:9]==bytes.fromhex('0b00ff'),'Unreviewed UB normal native player event for identity change')
            out[at+5]=7*who.gender;allow.add(at+5)
        out[z:z+8]=who.name;out[z+8]=who.gender;out[z+10:z+14]=who.trainer_id
        allow|={*range(z,z+9),*range(z+10,z+14)};changed.add(0)
    # The reviewed native party menu bit is the sole flag change. This
    # also applies on a revisit of an empty resident context, not only
    # when the trainer identity is being assigned for the first time.
    if replacement.party and not prior.party:out[b+UB_FLAG_OFFSET]|=1;allow.add(b+UB_FLAG_OFFSET)
    for i in changed:
        at=s[i];struct.pack_into('<H',out,at+0xff6,checksum(out[at:at+LAYOUT[i][1]]));allow.update((at+0xff6,at+0xff7))
    require(all(a==b or i in allow for i,(a,b) in enumerate(zip(raw,out))),'Unexpected UB native party/box write')
    require(banks(out)==(gen,s) and ub_roster(out)==replacement,'Native UB roster readback')
    return bytes(out)
def ub_pockets(raw):
    _,s=banks(raw);ext=extension(raw,s);rows=[];seen=set()
    for key,address,count in POCKETS:
        at=address-EXT_BASE;part=ext[at:at+count*4];require(len(part)==count*4,'Truncated UB pocket')
        for i,q in struct.iter_unpack('<HH',part):
            if (i,q)==(0,0):continue
            require(i and 1<=q<=99 and i not in seen and (i!=13 or key=='items'),'Malformed UB pocket or duplicate')
            seen.add(i);rows.append((key,i,q))
    return tuple(rows)
def ub_write_pockets(raw,rows):
    g,s=banks(raw);old=ub_pockets(raw)
    require(len(set(i for _,i,_ in rows))==len(rows) and all(0<i<65536 and 1<=q<=99 and (i!=13 or k=='items') for k,i,q in rows),'Unsupported UB pocket rows')
    require(set(r for r in old if r[1]!=13)==set(r for r in rows if r[1]!=13),'Unexpected UB local pocket change')
    desired=next((q for k,i,q in rows if i==13),0);prior=next((q for k,i,q in old if i==13),0)
    if desired==prior:return bytes(raw)
    # Change only the reviewed Items pocket; preserve all other local raw
    # bytes and existing local item order, not a sorted cross-region copy.
    items=[(i,q) for k,i,q in old if k=='items' and i!=13]
    if desired:items.append((13,desired))
    _,address,count=POCKETS[0];require(len(items)<=count,'UB item pocket capacity')
    offsets=[off for i,a,z in TAILS for off in range(s[i]+a,s[i]+z)]+[off for i in (30,31) for off in range(i*4096,i*4096+0xff0)]
    data=b''.join(struct.pack('<HH',i,q) for i,q in items).ljust(count*4,b'\0');out=bytearray(raw);allowed=set()
    for pos,value in enumerate(data,address-EXT_BASE):
        at=offsets[pos];out[at]=value;allowed.add(at)
    require(set(ub_pockets(out))==set(rows),'UB pocket write readback')
    require(banks(out)==(g,s) and all(a==b or i in allowed for i,(a,b) in enumerate(zip(raw,out))),'UB pocket write escaped native extension')
    return bytes(out)
