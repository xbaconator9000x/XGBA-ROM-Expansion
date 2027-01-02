"""Version-native stock FireRed 1.0 codec; no pairwise routes.

Read complete native pockets and PC arrays. Region-local rows remain local;
only independently reviewed common Potion, Poké Ball and consumable Protect
are enabled initially. Additional semantics belong in reviewed catalogue
data, not new per-route code. All writes are diagnostic candidates until
the resident host authenticates and accepts exact native readback.
"""
from dataclasses import dataclass,replace
import struct
from xgba_shared_pc_ledger import read,uid,digest,require,Owned,Position
from xgba_shared_pc_hns_fr import profiles
from xgba_tardis_shared_potion import FR_SHA
from xgba_tardis_shared_transition import FIELDS,FR_KEY,field_spans,put_pocket
from xgba_tardis_fr_roster import FR_KEY_OFFSET,FR_TM_CASE,FR_LAYOUT
from xgba_tardis_hoenn_roster import check_crc,check_changes
from xgba_tardis_machine_bag import load_profiles,Profile
from regional_bag import partition,project,project_pocket,validate_case_gated_stock
from xgba_resident_pc_coordinator import binding_pin

WORLD='firered'
POCKETS={**FIELDS['fr'],'keys':FR_KEY}
RULE_POCKETS={4:'balls',13:'items',305:'machines'}
BASE=load_profiles()['firered']
BAG_PROFILE=Profile(WORLD,FR_SHA,tuple(r for r in BASE.rules if r.item_id in RULE_POCKETS or r.local))
require({(r.item_id,r.semantic,r.policy) for r in BAG_PROFILE.rules if not r.local}=={(4,'item:POKE_BALL','single-use'),(13,'item:POTION','single-use'),(305,'tm:PROTECT','single-use')},'FR reviewed policy catalogue drift')
PC_PROFILE=replace(profiles()['fire-red'],allow_empty_seed=True)

@dataclass(frozen=True)
class Native:
    generation:int
    flash:bytes
    snapshot:object
    pockets:tuple
    shared:tuple
    local:tuple

def read_fr(donor,flash):
    n=read(PC_PROFILE,donor,flash);require(digest(donor)==FR_SHA,'exact FireRed 1.0 donor required')
    s=n.sections;key=struct.unpack_from('<H',flash,s[0]+FR_KEY_OFFSET)[0];arrays=[]
    for name,field in POCKETS.items():
        data=b''.join(flash[at:at+size] for _,at,size in field_spans(s,field,'fr'))
        rows=tuple((i,q^key) for i,q in struct.iter_unpack('<HH',data))
        require(len(rows)==field[1] and all(bool(i)==bool(q) for i,q in rows),'malformed native FR pocket')
        occupied=[j for j,(i,q) in enumerate(rows) if i]
        require(not occupied or all(i for i,q in rows[:max(occupied)+1]),'native FR pocket contains hidden rows')
        for i,q in rows:
            if i in RULE_POCKETS:require(RULE_POCKETS[i]==name,'reviewed FR shared item in wrong pocket')
        arrays.append((name,rows))
    shared,local=partition_bag(arrays)
    return Native(n.generation,flash,n,tuple(arrays),shared,local)

def partition_bag(pockets):
    """Admit decoded stock before deriving canonical shared and local rows."""
    validate_case_gated_stock(pockets,FR_TM_CASE,{305})
    return partition(BAG_PROFILE,tuple((name,i,q) for name,rows in pockets for i,q in rows if i))

def _fresh(donor,flash,sha,generation):
    n=read_fr(donor,flash);require(digest(flash)==sha and n.generation==generation,'stale FR complete native checkpoint');return n

def rewrite_bag(donor,flash,ledger,*,expected_sha,expected_save_generation,compact_shared=False):
    old=_fresh(donor,flash,expected_sha,expected_save_generation);visible,local=project(ledger,BAG_PROFILE)
    require(ledger.active==WORLD and local==old.local,'FR regional key/local inventory differs')
    if any(i==305 for i,q in visible.native):require((FR_TM_CASE,1) in dict(old.pockets)['keys'],'FR TM Case not yet locally obtained')
    out=bytearray(flash);changed=set();allowed=set()
    for name,before in old.pockets:
        ids={i for i,k in RULE_POCKETS.items() if k==name}
        if not ids:continue
        want=tuple((i,q) for i,q in visible.native if i in ids)
        rows=tuple(project_pocket(before,ids,want,compact_shared=compact_shared))
        if rows==before:continue
        field=POCKETS[name];allowed.update(put_pocket(out,old.snapshot.sections,field,tuple(x for x in rows if x[0]),'fr'))
        changed.update(k for k,_,_ in field_spans(old.snapshot.sections,field,'fr'))
    check_crc(out,old.snapshot.sections,FR_LAYOUT,changed)
    check_changes(flash,out,allowed,old.snapshot.sections,changed)
    n=read_fr(donor,bytes(out))
    require(n.generation==old.generation and n.snapshot.party==old.snapshot.party and n.snapshot.storage==old.snapshot.storage and n.local==old.local and n.shared==tuple(x for x in visible.ledger if x not in visible.escrow),'FR native bag projection changes unrelated state')
    require(dict(n.pockets)['keys']==dict(old.pockets)['keys'],'FR regional keys changed')
    return bytes(out)

def rewrite_pc(donor,flash,rows,bindings,*,expected_sha,expected_save_generation,expected_binding_sha,authorized_departures=()):
    """Explicit trusted binding views; preserve unbound local records exactly.

    The host must hold the canonical owner transaction. No first-arrival
    trainer or starter flag writes here; initial empty party requires the
    existing separately reviewed first-arrival adapter.
    """
    n=_fresh(donor,flash,expected_sha,expected_save_generation);p=n.snapshot
    require(bool(p.party),'FR native first-arrival gate needs separate reviewed path')
    bindings=tuple(bindings);registry={b.identity:b for b in bindings};require(len(registry)==len(bindings) and binding_pin(bindings)==expected_binding_sha,'FR trusted binding registry differs')
    existing={Position('party',i):c for i,c in enumerate(p.party)}
    existing.update((Position('box',i),c) for i,c in p.boxed)
    requested={};requested_revisions={}
    for row in rows:
        require(type(row)==Owned and row.identity in registry and row.position not in requested,'unknown or duplicate FR native projection')
        require((row.position.kind=='party' and 0<=row.position.index<6) or (row.position.kind=='box' and 0<=row.position.index<PC_PROFILE.slots),'FR projection outside native capacity')
        view=registry[row.identity].revision(row.revision).view(PC_PROFILE.world)
        raw=view.parties[0] if row.position.kind=='party' else view.boxed
        require(type(raw)==bytes and len(raw)==(100 if row.position.kind=='party' else 80) and uid(raw)==row.identity,'unreviewed FR destination record')
        requested[row.position]=raw;requested_revisions[row.identity]=row.revision
    departures=set(authorized_departures);old_ids={uid(c) for c in existing.values()};new_ids={uid(c) for c in requested.values()}
    require(departures<=old_ids&set(registry) and not departures&new_ids,'invalid explicit regional departure')
    for pos,raw in existing.items():
        k=uid(raw)
        if k not in registry:
            require(pos not in requested,'unreviewed local FR record would be replaced');requested[pos]=raw
        else:
            choices=[r for r in registry[k].revisions if any(v.world==PC_PROFILE.world and (raw in v.parties if pos.kind=='party' else raw==v.boxed) for v in r.views)]
            require(bool(choices),'unreviewed native FR prior revision')
            require(k in new_ids or k in departures,'FR canonical custody cannot disappear')
            if k in new_ids:require(registry[k].rank(requested_revisions[k])>=min(registry[k].rank(x.number) for x in choices),'FR projected canonical revision regressed')
    ids=[uid(v) for v in requested.values()];require(len(ids)==len(set(ids)),'duplicate FR native owner')
    party=tuple(requested[Position('party',i)] for i in range(6) if Position('party',i) in requested)
    require(1<=len(party)<=6 and all(Position('party',i) in requested for i in range(len(party))),'invalid native party order')
    boxes={pos.index:c for pos,c in requested.items() if pos.kind=='box'}
    st=bytearray(p.storage)
    for i in range(PC_PROFILE.slots):st[4+80*i:4+80*(i+1)]=boxes.get(i,bytes(80))
    raw=bytearray(flash);s=p.sections;count=PC_PROFILE.count_offset;off=PC_PROFILE.party_offset
    raw[s[1]+count:s[1]+count+4]=len(party).to_bytes(4,'little')
    raw[s[1]+off:s[1]+off+100*max(len(party),len(p.party))]=b''.join(party)+bytes(100*max(0,len(p.party)-len(party)))
    allowed=set(range(s[1]+count,s[1]+off+600));changed={1}
    cursor=0
    for k in range(5,14):
        size=PC_PROFILE.layout[k][1];before=p.storage[cursor:cursor+size];after=st[cursor:cursor+size]
        if before!=after:
            raw[s[k]:s[k]+size]=after;allowed.update(s[k]+i for i,(a,b) in enumerate(zip(before,after)) if a!=b);changed.add(k)
        cursor+=size
    check_crc(raw,s,FR_LAYOUT,changed);check_changes(flash,raw,allowed,s,changed)
    after=read_fr(donor,bytes(raw))
    require(after.generation==n.generation and after.pockets==n.pockets and after.snapshot.party==party and after.snapshot.boxed==tuple(sorted(boxes.items())) and after.snapshot.storage==st,'FR PC projection readback differs')
    return bytes(raw)
