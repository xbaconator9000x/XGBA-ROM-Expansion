"""Exact Odyssey native TM Case bridge, restricted reusable TM witnesses.

Native diagnostic: actual TM19 chest event and ordinary teaching retain
quantity one (no consumption). Native ROM table identifies TM09 Bullet Seed
as move331, TM19 Giga Drain as move202. Other native machine rows remain
local raw bytes; no single-use inventory becomes reusable automatically.
"""
from hashlib import sha256
import struct
from xgba_tardis_odyssey_shared import banks,checksum,LAYOUT,require
OD_ROM_SHA='44c7e3eafab19c39df7c39d54bafb78a1d9caf7c371244b6f5efb12cfd98d0d0'
OD_MACHINE_OFFSET=0x310;OD_MACHINE_COUNT=128
OD_KEY_SECTION=13;OD_KEY_OFFSET=0x7fc;OD_KEY_COUNT=60
OD_TM_CASE=364
OD_MACHINE_LIVE_PTR=0x020398a4
OD_KEY_LIVE_PTR=0x02039894
OD_KEY_LIVE=0x0203c7d0
REVIEWED={297:'tm:BULLET_SEED',307:'tm:GIGA_DRAIN'}
# Real native TM40 acquisition, but no compatible teacher witness. Keep this
# exact regional ownership/slot local; never turn it into foreign TM40.
LOCAL_REVIEWED={328:'tm:AERIAL_ACE'}
ALL_REVIEWED={**REVIEWED,**LOCAL_REVIEWED}

def validate_rom(data):
    require(len(data)==0x2000000 and sha256(data).hexdigest()==OD_ROM_SHA,'Wrong exact Odyssey native ROM')
    require(struct.unpack_from('<H',data,0x45a5a4+2*8)[0]==331 and struct.unpack_from('<H',data,0x45a5a4+2*18)[0]==202 and struct.unpack_from('<H',data,0x45a5a4+2*39)[0]==332,'Odyssey native machine table drift')
    require(struct.unpack_from('<6I',data,0x1b226b0)==(0x0203c930,200,OD_KEY_LIVE,30,0x0203c8c0,14),'Odyssey native bag descriptor drift')

def rows(raw,base,count):
    result=tuple(struct.iter_unpack('<HH',raw[base:base+count*4]));require(len(result)==count,'Truncated Odyssey pocket')
    require(all((i,q)==(0,0) or i>0 and 1<=q<=99 for i,q in result),'Malformed Odyssey native pocket')
    ids=[i for i,q in result if i];require(len(ids)==len(set(ids)),'Duplicate Odyssey native item')
    return result

def machine_rows(raw):
    _,s=banks(raw);result=rows(raw,s[1]+OD_MACHINE_OFFSET,OD_MACHINE_COUNT)
    require(all(i==0 or 289<=i<=346 for i,q in result),'Unreviewed Odyssey native machine item ID')
    require(all(q==1 for i,q in result if i in ALL_REVIEWED),'Unreviewed Odyssey machine quantity')
    return result

def key_rows(raw):
    _,s=banks(raw);result=rows(raw,s[OD_KEY_SECTION]+OD_KEY_OFFSET,OD_KEY_COUNT)
    require(all(q==1 for i,q in result if i==OD_TM_CASE),'Unreviewed Odyssey TM Case quantity')
    return result

def native_machines(raw):
    result=tuple(('machines',i,q) for i,q in machine_rows(raw) if i in ALL_REVIEWED)
    if result:require((OD_TM_CASE,1) in key_rows(raw),'Odyssey visible native machine requires TM Case')
    return result

def write_machines(raw,desired):
    """Write only independently reviewed reusable machines; preserve local raw rows.

    The caller is responsible for authenticated semantic ownership and policy.
    Every underlying native row and both Flash banks are otherwise immutable.
    A diagnostic projection is not an acquisition witness. The native TM
    Case must already be owned in this world. This legacy helper cannot
    reconcile a gated shared ledger: use the seven-native planner for escrow.
    """
    desired=tuple(desired);require(len({i for i,q in desired})==len(desired) and all(i in ALL_REVIEWED and q==1 for i,q in desired),'Unreviewed reusable Odyssey machine projection')
    g,s=banks(raw);prior=machine_rows(raw);keys=key_rows(raw);want=dict(desired)
    require(dict((i,q) for i,q in prior if i in LOCAL_REVIEWED)=={i:q for i,q in want.items() if i in LOCAL_REVIEWED},'Odyssey regional TM40 must remain exact native custody')
    # Never repair malformed prior stock or manufacture a local progression
    # key to make foreign stock visible. The seven-native planner keeps gated
    # shared machines in escrow; this older direct writer must fail closed.
    existing=dict((i,q) for i,q in prior if i in ALL_REVIEWED)
    if existing or want:
        require((OD_TM_CASE,1) in keys,'Odyssey native TM Case must already be owned locally; use seven-native planner for gated machine escrow')
    shared_want={i:q for i,q in want.items() if i in REVIEWED}
    if existing==want:return bytes(raw)
    updated=list(prior)
    # Retain each unrelated row at its exact native index. Removed reviewed
    # rows become vacancies; only vacant slots are filled for new machines.
    for j,(i,q) in enumerate(prior):
        if i in REVIEWED and i not in shared_want:updated[j]=(0,0)
    visible={i for i,q in updated if i in REVIEWED}
    for i,q in desired:
        if i in REVIEWED and i not in visible:
            require((0,0) in updated,'Odyssey native TM Case full')
            updated[updated.index((0,0))]=(i,q)
    # Native pocket scanning compacts at the first empty record. Do not create
    # holes before an unrelated item, because that would hide local ownership.
    nonzero=[j for j,(i,q) in enumerate(updated) if i]
    require(not nonzero or all(updated[j][0] for j in range(max(nonzero)+1)),'Odyssey TM projection would create native pocket hole')
    out=bytearray(raw);allowed=set();base=s[1]+OD_MACHINE_OFFSET
    for j,(old,new) in enumerate(zip(prior,updated)):
        if old!=new:
            at=base+j*4;struct.pack_into('<HH',out,at,*new);allowed.update(range(at,at+4))
    at=s[1]+0xff6;struct.pack_into('<H',out,at,checksum(out[s[1]:s[1]+LAYOUT[1][1]]));allowed.update((at,at+1))
    require(banks(out)==(g,s),'Odyssey machine writer changed native generation')
    require(key_rows(out)==keys,'Odyssey machine writer changed local keys')
    require(dict((i,q) for _,i,q in native_machines(out))==want,'Odyssey native machine readback differs')
    require(all(x==y or i in allowed for i,(x,y) in enumerate(zip(raw,out))),'Odyssey machine writer escaped reviewed bytes')
    return bytes(out)
