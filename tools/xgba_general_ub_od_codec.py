"""Exact Unbound/Odyssey native candidate writer; no semantic inference.

Caller authenticates ownership and registered native views before projection.
Native local rows and unregistered cards stay resident, never silently shared.
"""
from dataclasses import dataclass
from hashlib import sha256
import struct
import xgba_tardis_unbound_bag_witness as ub
import xgba_tardis_odyssey_machine as od
import xgba_tardis_ub_shared as up
import xgba_tardis_odyssey_shared as op
from regional_bag import project_pocket,validate_case_gated_stock

def require(ok,message):
    if not ok: raise ValueError(message)

@dataclass(frozen=True)
class Native:
    world: str
    generation: int
    sha: str
    banks: tuple
    pockets: tuple
    party: tuple
    boxes: tuple

# Same reviewed physical geometry used by native read and pure slot budget.
OD_POCKET_GEOMETRY=(('items',13,0x95c,400),('keys',13,0x7fc,60),('balls',13,0x8ec,28),('machines',1,0x310,128),('berries',1,0x510,67))

def _profile(world,rom,raw):
    if world=='unbound':
        ub.exact_rom(rom);g,s=ub.banks(raw)
        ext=[x for i,a,z in ub.TAILS for x in range(s[i]+a,s[i]+z)]+[x for i in (30,31) for x in range(i*4096,i*4096+0xff0)]
        pockets=tuple((p,tuple(ext[a-ub.EXT_BASE:a-ub.EXT_BASE+n*4])) for p,a,n in ub.POCKETS)
        return g,s,ub,pockets,58,up.UB_STORAGE_EMPTY_SHA,0x876200,728
    require(world=='odyssey','Unreviewed world')
    od.validate_rom(rom);g,s=od.banks(raw)
    geometry=OD_POCKET_GEOMETRY
    pockets=tuple((p,tuple(range(s[i]+a,s[i]+a+n*4))) for p,i,a,n in geometry)
    return g,s,od,pockets,80,op.STORAGE_SHA,0x3db028,374

def _id(card):
    require(len(card) in (58,80,100) and any(card[:8]) and card[18:20]==b'\x02\x02','Unknown native card header')
    return card[:8]

def read(world,rom,raw):
    raw=bytes(raw)
    g,s,mod,pockets,stride,meta,item_base,item_max=_profile(world,rom,raw)
    require(struct.unpack_from('<I',rom,0x1c8)[0]==0x08000000+item_base,'Item table drift')
    result=[];seen=set()
    for pidx,(p,offsets) in enumerate(pockets,1):
        rows=tuple(struct.iter_unpack('<HH',bytes(raw[x] for x in offsets)))
        # Validate canonical compact layout without changing any bytes.
        project_pocket(rows,set(),())
        for i,q in rows:
            if not i: continue
            require(i<=item_max and rom[item_base+i*44+26]==pidx and i not in seen,'Unknown item or wrong native pocket')
            require(p!='keys' or q==1,'Invalid key stack')
            seen.add(i)
        result.append((p,rows))
    b=s[1];n=struct.unpack_from('<I',raw,b+0x34)[0]
    require((0 if world=='unbound' else 1)<=n<=6,'Invalid native party count')
    party=tuple(raw[b+0x38+i*100:b+0x38+(i+1)*100] for i in range(6))
    require(all(x==up.VAC for x in party[n:]),'Unknown vacant party template')
    st=b''.join(raw[s[i]:s[i]+mod.LAYOUT[i][1]] for i in range(5,14));end=4+420*stride
    require(len(st)==33744 and st[0]<14 and sha256(b'\0'+st[1:4]+bytes(end-4)+st[end:]).hexdigest()==meta,'Unreviewed native PC metadata')
    boxes=tuple(st[i:i+stride] for i in range(4,end,stride))
    ids=[_id(r) for r in (*party[:n],*boxes) if any(r)]
    require(len(set(ids))==len(ids) and (n or not ids),'Duplicate or invalid native roster')
    return Native(world,g,sha256(raw).hexdigest(),tuple(sorted(s.items())),tuple(result),party[:n],boxes)

def _fresh(world,rom,raw,expected_sha,expected_generation):
    n=read(world,rom,raw)
    require(n.sha==expected_sha and n.generation==expected_generation,'Stale complete native save')
    return n

def _finish(world,rom,raw,out,n,allowed,changed):
    _,s,mod,*_=_profile(world,rom,raw)
    for i in changed:
        a=s[i]+0xff6
        struct.pack_into('<H',out,a,mod.checksum(out[s[i]:s[i]+mod.LAYOUT[i][1]]));allowed.update((a,a+1))
    check=read(world,rom,out)
    require(check.generation==n.generation and check.banks==n.banks and all(x==y or i in allowed for i,(x,y) in enumerate(zip(raw,out))),'Native candidate escaped reviewed bytes')
    return bytes(out),check

def rewrite_bag(world,rom,raw,wanted,*,expected_sha,expected_generation,compact_shared=False):
    """wanted native IDs/quantities for reviewed shared rows only; local escrow immutable."""
    n=_fresh(world,rom,raw,expected_sha,expected_generation)
    if world=='odyssey':_admit_odyssey_stock(n.pockets)
    g,s,mod,pockets,*_=_profile(world,rom,raw);rows=dict(n.pockets)
    name,reviewed=('items',{13}) if world=='unbound' else ('machines',set(od.REVIEWED))
    wanted=tuple(wanted)
    if world=='odyssey':
        require(all(q==1 for i,q in wanted),'Reusable machine quantity must remain one')
        require(not wanted or (od.OD_TM_CASE,1) in rows['keys'],'Native TM Case must already be owned locally')
    result=project_pocket(rows[name],reviewed,wanted,compact_shared=compact_shared)
    offsets=dict(pockets)[name];out=bytearray(raw);allowed=set();changed=set()
    for a,v in zip(offsets,b''.join(struct.pack('<HH',*r) for r in result)):
        if out[a]!=v:
            out[a]=v;allowed.add(a)
            if world=='odyssey':changed.add(1)
    final,check=_finish(world,rom,raw,out,n,allowed,changed)
    rows[name]=result
    require(dict(check.pockets)==rows and check.party==n.party and check.boxes==n.boxes,'Native bag projection readback')
    return final

def rewrite_pc(world,rom,raw,party,boxes,*,approved_views,expected_sha,expected_generation):
    """Only exact authenticated Views may move; local unregistered cards never move.

    No implicit compression, re-encoding, first-party story flag or trainer edit.
    A higher-level owner must prevent cross-world duplication and enforce policy.
    """
    n=_fresh(world,rom,raw,expected_sha,expected_generation)
    _,s,mod,_,stride,*_=_profile(world,rom,raw)
    party=tuple(party);boxes=tuple(boxes);views={}
    require(1<=len(party)<=6 and len(boxes)==420 and all(len(x)==100 for x in party) and all(len(x)==stride for x in boxes),'Native roster capacity or first-party condition')
    require(bool(n.party),'First native party initialization requires separate reviewed path')
    for v in approved_views:
        require(v.world==world and (v.boxed is None or len(v.boxed)==stride),'Wrong reviewed native view')
        uid=_id(v.parties[0]);require(uid not in views,'Duplicate reviewed view');views[uid]=v
    def slots(p,b):
        result={}
        for kind,records in (('party',p),('box',b)):
            for i,r in enumerate(records):
                if not any(r):continue
                uid=_id(r);require(uid not in result,'Duplicate native identity')
                result[uid]=(kind,i,r)
        return result
    old,new=slots(n.party,n.boxes),slots(party,boxes)
    for uid in old.keys()|new.keys():
        a,b=old.get(uid),new.get(uid)
        if a==b:continue
        require(uid in views,'Unregistered native custody cannot change')
        v=views[uid]
        for slot in (a,b):
            if slot:
                kind,_,r=slot
                require(r in v.parties if kind=='party' else r==v.boxed,'Unreviewed exact native card')
    out=bytearray(raw);allowed=set();changed=set()
    def put(a,data,section):
        for off,v in enumerate(data,a):
            if out[off]!=v:out[off]=v;allowed.add(off);changed.add(section)
    put(s[1]+0x34,struct.pack('<I',len(party)),1)
    put(s[1]+0x38,b''.join(party)+up.VAC*(6-len(party)),1)
    payload=b''.join(boxes);end=4+len(payload)
    for i in range(5,14):
        start,length=mod.LAYOUT[i];lo=max(start,4);hi=min(start+length,end)
        if lo<hi:put(s[i]+lo-start,payload[lo-4:hi-4],i)
    final,check=_finish(world,rom,raw,out,n,allowed,changed)
    require(check.party==party and check.boxes==boxes and check.pockets==n.pockets,'Native PC projection readback')
    return final

# Common owner-facing adapter boundary. Unknown native items retain their own
# full region/pocket/ID/qty; numeric equality is never a shared equivalence.
from xgba_tardis_machine_bag import Profile,Rule
from regional_bag import partition,project
from xgba_shared_pc_ledger import Owned,Position,uid
from xgba_resident_pc_coordinator import binding_pin
BAG_PROFILES={
 'unbound':Profile('unbound',ub.ROM_SHA,(Rule(13,'item:POTION','single-use'),)),
 'odyssey':Profile('odyssey',od.OD_ROM_SHA,tuple(Rule(i,semantic,'reusable') for i,semantic in sorted(od.REVIEWED.items()))),
}
def _admit_odyssey_stock(pockets):
    validate_case_gated_stock(pockets,od.OD_TM_CASE,od.ALL_REVIEWED,
                              reusable_machines=od.ALL_REVIEWED)

def capture(world,rom,raw):
    n=read(world,rom,raw)
    if world=='odyssey':_admit_odyssey_stock(n.pockets)
    return partition(BAG_PROFILES[world],tuple((p,i,q) for p,rows in n.pockets for i,q in rows if i))

def rewrite_shared(world,rom,raw,ledger,*,expected_sha,expected_save_generation,compact_shared=False):
    n=_fresh(world,rom,raw,expected_sha,expected_save_generation)
    shared,prior=capture(world,rom,raw);visible,local=project(ledger,BAG_PROFILES[world])
    require(ledger.active==world and prior==local,'Native regional custody differs')
    result=rewrite_bag(world,rom,raw,visible.native,expected_sha=expected_sha,expected_generation=expected_save_generation,compact_shared=compact_shared)
    require(capture(world,rom,result)==(tuple(x for x in visible.ledger if x not in visible.escrow),local),'Owner-facing native shared projection differs')
    return result

def rewrite_bound_pc(world,rom,raw,rows,bindings,*,expected_sha,expected_save_generation,expected_binding_sha,authorized_departures=()):
    """Version-neutral owner rows mapped to exact native reviewed views.
    Never compress an unreviewed card or delete a locally owned unknown.
    """
    n=_fresh(world,rom,raw,expected_sha,expected_save_generation);bindings=tuple(bindings);reg={b.identity:b for b in bindings}
    require(len(reg)==len(bindings) and binding_pin(bindings)==expected_binding_sha,'Native trusted binding registry differs')
    require(bool(n.party),'First native party requires separate reviewed arrival')
    existing={Position('party',i):c for i,c in enumerate(n.party)}
    existing.update((Position('box',i),c) for i,c in enumerate(n.boxes) if any(c))
    expected={};desired_revisions={};approved={}
    for row in rows:
        require(type(row)==Owned and row.identity in reg and row.position not in expected,'Unknown or duplicate native owner row')
        b=reg[row.identity];v=b.revision(row.revision).view(world);raw_card=v.parties[0] if row.position.kind=='party' else v.boxed
        require(type(raw_card)==bytes and _id(raw_card).hex()==row.identity and len(raw_card)==(100 if row.position.kind=='party' else len(n.boxes[0])),'Unreviewed native destination encoding')
        require(row.position.index<(6 if row.position.kind=='party' else 420),'Native projection outside physical capacity')
        expected[row.position]=raw_card;desired_revisions[row.identity]=row.revision;approved[row.identity]=v
    old_ids={uid(c) for c in existing.values()};new_ids={uid(c) for c in expected.values()};depart=set(authorized_departures)
    require(depart<=old_ids&set(reg) and not depart&new_ids,'Invalid explicit native departure')
    for pos,raw_card in existing.items():
        k=uid(raw_card)
        if k not in reg:
            require(pos not in expected,'Unreviewed native local card would be overwritten');expected[pos]=raw_card
        else:
            b=reg[k];prior=[r for r in b.revisions if any(v.world==world and (raw_card in v.parties if pos.kind=='party' else raw_card==v.boxed) for v in r.views)]
            require(prior and (k in new_ids or k in depart),'Native canonical custody cannot disappear or regress')
            if k in new_ids:require(b.rank(desired_revisions[k])>=min(b.rank(r.number) for r in prior),'Native canonical revision regressed')
            # Existing native raw may be a prior reviewed revision; low-level
            # writer must validate both exact old and new forms without
            # fabricating a second binding. Revision-changing projection is
            # deferred until a distinct actual native proof exists.
            if k in approved:
                v=approved[k];require(raw_card in v.parties if pos.kind=='party' else raw_card==v.boxed,'Native revision change requires separate witnessed transition')
            else:approved[k]=prior[-1].view(world)
    ids=[uid(c) for c in expected.values()];require(len(ids)==len(set(ids)),'Duplicate native owner')
    party=tuple(expected[Position('party',i)] for i in range(6) if Position('party',i) in expected)
    require(1<=len(party)<=6 and all(Position('party',i) in expected for i in range(len(party))),'Invalid native party order')
    boxes=tuple(expected.get(Position('box',i),bytes(len(n.boxes[0]))) for i in range(420))
    return rewrite_pc(world,rom,raw,party,boxes,approved_views=tuple(approved.values()),expected_sha=expected_sha,expected_generation=expected_save_generation)
