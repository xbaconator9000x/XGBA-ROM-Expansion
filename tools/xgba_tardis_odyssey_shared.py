"""Exact restricted Odyssey local native custody + common Cyndaquil projection.
Native PC has 80-byte plaintext cards. First arrival's Plusle/Minun are
not overwritten: retain full original records in sidecar custody and native
cards in reserved PC slots. Native foreign met display is generic, not
claimed to represent actual Johto; exact canonical original is restored.
"""
import struct
from hashlib import sha256
from xgba_tardis_odyssey_profile_probe import bank_candidates,LAYOUT,checksum
from xgba_tardis_hoenn_roster import Roster,validate_mon,met_location,HNS_NEW_BARK_MET
from xgba_tardis_ub_shared import native_ub_party,VAC
from xgba_tardis_party import u16,u32
EMPTY=bytes(80);COUNT=0x34;PARTY=0x38;BOX_START=4;BOX_END=4+420*80
ARRIVAL_SHA='421e7cbf525e939b3e60873c120f9322e633aa6cf1f135971c2c06e873a6e32e'
STORAGE_SHA='345779302d692654e57b1809293a4ac28285d17c36771a1762c24e5013e9ecc8'
CUSTODY_SHA=('e49a6bfd4655802345e44dbdd4a4e5d19959498088a35f58f5e16500a573c46d','6683af0fd12a504b60b45ca7686bb2e41a2069cffc16208293e1138eb47747f0')
NATURAL_ARRIVAL_SHA='b0ad102bc4ed84439cce8c7c027809928ea4983cf25c8a54c4317e42d427fefd'
NATURAL_CUSTODY_SHA=('6eb93f58394c3277531b198a1dcf4fb8037bbe0c819be27d01a97786093d992b','bfc28f1319ec3d4402c6f0c25fc6afad1d4f716887e1bb0aafd1030c07d04592')
NATURAL_ARRIVAL_R50_SHA='6fc6a53a79759904ef66f2262f325f0abe3568fe5bad1c77946ba358a4915efb'
NATURAL_CUSTODY_R50_SHA=('4bd190639388dccaf71498a1b68467d827f6e9870b75d83d9203cda38e0e465f','992464d87fbc30208a53be58117cc23be400c7a178e10d4840d4b9ca4c4ae9de')
ARRIVAL_CUSTODY={ARRIVAL_SHA:CUSTODY_SHA,NATURAL_ARRIVAL_SHA:NATURAL_CUSTODY_SHA,NATURAL_ARRIVAL_R50_SHA:NATURAL_CUSTODY_R50_SHA}
def require(x,msg):
    if not x:raise ValueError(msg)
def banks(raw):
    g,sig,s=bank_candidates(raw);require(sig==0x08012025,'Unreviewed Odyssey bank signature');return g,s
def rawid(record):
    require(len(record) in (80,100) and record[18:20]==b'\x02\x02','Unreviewed Odyssey native card')
    return struct.unpack_from('<II',record)
def eligible(record):
    try:
        project_mon(record);return True
    except ValueError:return False
def project_mon(record):
    out=bytearray(native_ub_party(record))
    # Actual native Odyssey Cyndaquil ability slot 0 is White Smoke;
    # slot 1 (IV bit31) resolves to source Blaze. IV low30 unchanged.
    out[42]=0;out[75]|=0x80
    return bytes(out[:len(record)])
def monid(record):
    rawid(record)
    if len(record)==100 and u16(record,32)==1:
        from xgba_tardis_odyssey_fr_custody import od_fr_starter_id
        return od_fr_starter_id(record)
    require(record[28:32]==bytes(4) and u16(record,32)==155 and not u16(record,34) and u16(record,42)==0 and record[69]==255 and u32(record,72)>>30==2,'Unreviewed Odyssey canonical native card')
    return rawid(record)
def restore_mon(original,actual):
    require(monid(actual)==validate_mon(original,len(original)==80),'Odyssey ownership mismatch')
    if len(actual)==80:
        require(project_mon(original)[:80]==actual,'Unreviewed Odyssey box mutation');return original[:80]
    if len(original)==80:
        # Not yet native-proven for a projected Cyndaquil: fail closed.
        raise ValueError('Odyssey projected box withdrawal requires native stat witness')
    require(project_mon(original)==actual,'Unreviewed Odyssey native mutation')
    return original
def storage(raw,s):
    return b''.join(raw[s[i]:s[i]+LAYOUT[i][1]] for i in range(5,14))
def roster(raw):
    g,s=banks(raw);b=s[1];n=u32(raw,b+COUNT);require(1<=n<=6,'Odyssey party count')
    records=tuple(raw[b+PARTY+i*100:b+PARTY+(i+1)*100] for i in range(6))
    require(all(x==VAC for x in records[n:]),'Odyssey trailing party')
    st=storage(raw,s);require(len(st)==33744 and st[0]<14,'Odyssey storage geometry')
    masked=b'\0'+st[1:BOX_START]+bytes(BOX_END-BOX_START)+st[BOX_END:]
    require(sha256(masked).hexdigest()==STORAGE_SHA,'Odyssey unknown native PC metadata')
    boxes=tuple(st[i:i+80] for i in range(BOX_START,BOX_END,80))
    ids=[rawid(m) for m in (*records[:n],*boxes) if m!=EMPTY]
    require(len(ids)==len(set(ids)),'Duplicate Odyssey native ownership')
    return Roster(records[:n],boxes)
# Source-verified Odyssey native base stats @ 0x254784, 28-byte records.
# The exact reviewed natural native pair has 31 in all six IV fields.
PAIR_STATS={353:(80,40,95,55,50,95),354:(65,40,55,105,95,55)}
def expected_pair_stats(raw):
    sp=u16(raw,32);base=PAIR_STATS[sp];lv=raw[84];iv=u32(raw,72);ev=raw[56:62];nature=u32(raw,0)%25
    values=[]
    for i,b in enumerate(base):
        v=((2*b+((iv>>(5*i))&31)+ev[i]//4)*lv)//100
        if i==0:v+=lv+10
        else:
            v+=5
            if nature//5!=nature%5:
                if i-1==nature//5:v=v*110//100
                if i-1==nature%5:v=v*90//100
        values.append(v)
    return tuple(values)
def validate_pair_mutation(initial,actual):
    require(len(initial)==len(actual)==100 and rawid(actual)==rawid(initial),'Odyssey local party identity changed')
    require(actual[:36]==initial[:36] and actual[40]==initial[40] and actual[42:44]==initial[42:44] and actual[62:80]==initial[62:80],'Odyssey local party species/moves/origin/ability/IV mutation unreviewed')
    # Actual native level10 learning witness: Plusle Heal160 (not stock
    # Conversion), Minun Quick Attack98. Keep these original native-only.
    species=u16(initial,32);new={353:160,354:98}[species];old=struct.unpack_from('<4H',initial,44);moves=struct.unpack_from('<4H',actual,44)
    learned=(new,*old[1:]);reminded=(new,old[1],84,old[3])
    # Native Guild Move Reminder restores Thunder Shock to slot2 by
    # explicitly forgetting Helping Hand; both real local records observed.
    # Real native Minun Lv15 Charge268 replaced by Swift129 (20PP)
    # after the actual Guild reminder. Its original native-only custody
    # may reconcile directly from the original first-arrival or last visit.
    swift=(98,33,84,129)
    swift_progress=species==354 and moves==swift and initial[84]<15<=actual[84] and old in ((84,33,270,268),(98,33,84,268),(98,33,270,268))
    require(moves==old or (old[0]==84 and old[2]==270 and moves in (learned,reminded) and initial[84]<10<=actual[84]) or swift_progress,'Unreviewed Odyssey local level-up/reminder move transition')
    caps=(10 if moves[0]==160 else 30,35,30 if moves[2]==84 else 20,20)
    require(all(x<=y for x,y in zip(actual[52:56],caps)) and all(x<=y<=252 for x,y in zip(initial[56:62],actual[56:62])) and sum(actual[56:62])<=510,'Odyssey local pair PP/EV mutation unreviewed')
    lv=actual[84];xp=u32(actual,36);require(initial[84]<=lv<=100 and u32(initial,36)<=xp and lv**3<=xp and (lv==100 or xp<(lv+1)**3),'Odyssey local pair XP/level mutation unreviewed')
    hp,mhp,*stats=struct.unpack_from('<7H',actual,86)
    require(u32(actual,80)==0 and actual[85]==255 and 0<hp<=mhp and (mhp,*stats)==expected_pair_stats(actual),'Odyssey local pair condition/stats mutation unreviewed')
    return actual

def custody(raw,source_projection):
    arrival=sha256(raw).hexdigest();require(arrival in ARRIVAL_CUSTODY,'Unreviewed occupied Odyssey arrival')
    r=roster(raw);require(len(r.party)==2 and r.boxes==(EMPTY,)*420 and [u16(m,32) for m in r.party]==[353,354],'Odyssey native Plusle/Minun arrival')
    require(tuple(sha256(m).hexdigest() for m in r.party)==ARRIVAL_CUSTODY[arrival],'Native Odyssey arrival custody drift')
    if arrival in (NATURAL_ARRIVAL_SHA,NATURAL_ARRIVAL_R50_SHA):
        # The natural Guild registration requires native two-member doubles.
        # Keep both reviewed local starters visible alongside imported party,
        # with exact original source records anchored separately for review.
        require(1<=len(source_projection.party)<=4,'Odyssey needs two free native party spaces for local story starters')
        return dict(kind='native-party',initial=[m.hex() for m in r.party],records=[m.hex() for m in r.party],slots=[0,1])
    free=[i for i in range(419,-1,-1) if source_projection.boxes[i]==EMPTY]
    require(len(free)>=2,'No PC slots to preserve Odyssey original native starters')
    return dict(records=[m.hex() for m in r.party],slots=sorted(free[:2]))
# Reviewed actual native Coastal Road capture + TM40 + ordinary Guild heal
# and door Save. Native-origin Pidgey is exact source-only escrow until a
# separate foreign species/move/origin projection has been validated.
PIDGEY_WITNESS_SHA='6a0fa4ee5fb80484e5a2ccba4962555292acb808f8e735e9f8a63450296f8434'
PIDGEY_ID=(3402398744,1713291362)
def validate_pidgey(record):
    require(len(record)==100 and rawid(record)==PIDGEY_ID and sha256(record).hexdigest()==PIDGEY_WITNESS_SHA,'Unreviewed Odyssey Coastal Road Pidgey native record')
    return record

def validate_custody(local):
    records=tuple(bytes.fromhex(x) for x in local['records']);slots=tuple(local['slots'])
    require(len(records)==len(slots)==2 and len(set(slots))==2,'Invalid Odyssey native custody')
    if local.get('kind')=='native-party':
        require(set(local) in ({'kind','initial','records','slots'},{'kind','initial','records','slots','wild'}) and all(type(i) is int and 0<=i<6 for i in slots),'Invalid Odyssey native party custody placement')
        if 'wild' in local:
            wild=local['wild'];require({'record','slot'}<=set(wild)<={'record','slot','condition','fr_box_slot'} and type(wild['slot']) is int and 0<=wild['slot']<6 and wild['slot'] not in slots,'Invalid Odyssey Coastal Road custody placement')
            validate_pidgey(bytes.fromhex(wild['record']))
            if 'condition' in wild:
                from xgba_tardis_odyssey_pidgey_condition import validate_condition,original_condition
                original=validate_condition(bytes.fromhex(wild['record']),wild['condition'])
                require(wild['condition']!=original_condition(original),'Redundant Pidgey condition overlay')
            if 'fr_box_slot' in wild:
                from xgba_tardis_odyssey_pidgey_condition import native_fr_box
                require(type(wild['fr_box_slot']) is int and 0<=wild['fr_box_slot']<420,
                        'Invalid Pidgey FireRed box slot')
                native_fr_box(bytes.fromhex(wild['record']),wild.get('condition'))
        initial=tuple(bytes.fromhex(x) for x in local['initial'])
        require(tuple(sha256(m).hexdigest() for m in initial) in (NATURAL_CUSTODY_SHA,NATURAL_CUSTODY_R50_SHA),'Unreviewed initial Odyssey natural custody anchor')
        for a,b in zip(initial,records):validate_pair_mutation(a,b)
    else:
        require(set(local)=={'records','slots'} and all(type(i) is int and 0<=i<420 for i in slots),'Invalid Odyssey native PC custody placement')
        require(tuple(sha256(m).hexdigest() for m in records) in ARRIVAL_CUSTODY.values(),'Unreviewed exact local custody records')
    return records,slots
def split_native(r,local):
    records,slots=validate_custody(local)
    ids={rawid(m):i for i,m in enumerate(records)};require(len(ids)==2,'Duplicate Odyssey custodied IDs')
    if local.get('kind')=='native-party':
        found={};common=[];wild_found=None
        for i,m in enumerate(r.party):
            mid=rawid(m)
            if mid in ids:
                n=ids[mid];require(n not in found,'Duplicate Odyssey native pair');validate_pair_mutation(records[n],m);found[n]=(i,m)
            elif mid==PIDGEY_ID:
                require(wild_found is None,'Duplicate Odyssey Coastal Road custody')
                if 'wild' in local:
                    from xgba_tardis_odyssey_pidgey_condition import read_od_condition,update_wild_condition
                    wild_found=dict(local['wild']);wild_found['slot']=i
                    update_wild_condition(wild_found,read_od_condition(bytes.fromhex(wild_found['record']),m))
                else:
                    validate_pidgey(m);wild_found=dict(record=m.hex(),slot=i)
            else:monid(m);common.append(m)
        require(len(found)==2,'Odyssey local pair must remain in native party for reviewed custody')
        require(all(rawid(m) not in ids for m in r.boxes if m!=EMPTY),'Unreviewed Odyssey local pair boxed mutation or duplicate')
        for m in r.boxes:
            if m!=EMPTY:monid(m)
        require('wild' not in local or wild_found is not None,'Missing Odyssey Coastal Road native record')
        if wild_found is not None:local['wild']=wild_found
        # Existing caller passes canonical local dict by reference; update copy
        # only after all validation, keeping actual latest full100 records.
        local['slots']=[found[i][0] for i in range(2)];local['records']=[found[i][1].hex() for i in range(2)]
        return Roster(tuple(common),r.boxes)
    require(all(rawid(m) not in ids for m in r.party),'Odyssey local starters must remain in native PC before travel')
    boxes=list(r.boxes)
    for i,m in zip(slots,records):
        require(boxes[i]==m[:80],'Odyssey original native starter custody changed')
        boxes[i]=EMPTY
    for m in (*r.party,*boxes):
        if m!=EMPTY:monid(m)
    return Roster(r.party,tuple(boxes))
def with_local(r,local):
    records,slots=validate_custody(local)
    if local.get('kind')=='native-party':
        if 'wild' in local:
            require('fr_box_slot' not in local['wild'],'Withdraw Pidgey from the FireRed PC before returning to Odyssey')
            from xgba_tardis_odyssey_pidgey_condition import wild_native_od
            records=(*records,wild_native_od(local['wild']))
            slots=(*slots,local['wild']['slot'])
        prior={rawid(m) for m in (*r.party,*r.boxes) if m!=EMPTY}
        require(not prior.intersection(rawid(m) for m in records) and 1<=len(r.party)<=6-len(records),'Odyssey local native party capacity or duplicate custody')
        party=list(r.party)
        for i,m in sorted(zip(slots,records)):
            require(i<=len(party),'Odyssey native pair position out of range');party.insert(i,m)
        return Roster(tuple(party),r.boxes)
    boxes=list(r.boxes)
    for i,record in zip(slots,records):
        require(boxes[i]==EMPTY,'Canonical Odyssey PC slot conflicts with native custody')
        boxes[i]=record[:80]
    return Roster(r.party,tuple(boxes))
def write(raw,replacement,who=None):
    roster(raw);g,s=banks(raw);b=s[1];z=s[0];out=bytearray(raw)
    require(1<=len(replacement.party)<=6 and len(replacement.boxes)==420,'Odyssey replacement geometry')
    ids=[rawid(m) for m in (*replacement.party,*replacement.boxes) if m!=EMPTY]
    require(len(ids)==len(set(ids)),'Duplicate Odyssey projection')
    struct.pack_into('<I',out,b+COUNT,len(replacement.party))
    out[b+PARTY:b+PARTY+600]=b''.join(replacement.party)+VAC*(6-len(replacement.party))
    allow={*range(b+COUNT,b+COUNT+4),*range(b+PARTY,b+PARTY+600)};changed={1}
    payload=b''.join(replacement.boxes)
    require(len(payload)==BOX_END-BOX_START,'Odyssey box payload')
    for i in range(5,14):
        start,n=LAYOUT[i];lo=max(start,BOX_START);hi=min(start+n,BOX_END)
        if lo<hi:
            at=s[i]+lo-start;out[at:at+hi-lo]=payload[lo-BOX_START:hi-BOX_START];allow.update(range(at,at+hi-lo));changed.add(i)
    if who is not None:
        old_gender=raw[z+8]
        require(old_gender in (0,1) and who.gender in (0,1),'Unreviewed Odyssey native gender')
        if old_gender!=who.gender:
            at=b+0x6a0;row=raw[at:at+32]
            require(row[:5] in (bytes.fromhex('c180010000'),bytes.fromhex('c180810000')) and row[5]==7*old_gender and row[6:9]==bytes.fromhex('0b00ff'),'Unreviewed Odyssey normal player event for identity change')
            out[at+5]=7*who.gender;allow.add(at+5)
        out[z:z+8]=who.name;out[z+8]=who.gender;out[z+10:z+14]=who.trainer_id
        allow|={*range(z,z+9),*range(z+10,z+14)};changed.add(0)
    for i in changed:
        at=s[i];struct.pack_into('<H',out,at+0xff6,checksum(out[at:at+LAYOUT[i][1]]));allow.update((at+0xff6,at+0xff7))
    require(all(x==y or i in allow for i,(x,y) in enumerate(zip(raw,out))),'Odyssey unexpected native write')
    require(roster(out)==replacement and banks(out)==(g,s),'Odyssey native roster readback')
    return bytes(out)
