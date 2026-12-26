"""Opt-in native PC host plan; compose with disjoint party/bag plans.

Does not alter the existing coordinator. Callers supply exact observed live
aliases from a frozen native field/phonebox context (never inferred addresses).
A paired host can use the emitted before/after byte changes and Flash hashes;
all alias bytes, including unchanged tails and complete PC, are prechecked.
"""
from dataclasses import dataclass
from xgba_shared_pc_ledger import *

PARTY_COUNT=0x02024029;PARTY_ARRAY=0x02024284
@dataclass(frozen=True)
class Aliases:
    sb1:int
    pc:int
    native_count:int=PARTY_COUNT
    native_party:int=PARTY_ARRAY
    count_offset:int=COUNT
    party_offset:int=PARTY
    storage_size:int=PC_SIZE
    def ranges(self):
        return ((self.sb1+self.count_offset,self.party_offset-self.count_offset+CARD*MAX_PARTY),(self.native_count,1),(self.native_party,CARD*MAX_PARTY),(self.pc,self.storage_size))
    def __post_init__(self):
        spans=sorted((a,a+n) for a,n in self.ranges())
        require(self.sb1%4==self.pc%4==0 and all(BASE<=a<b<=BASE+RAM for a,b in spans) and all(a[1]<=b[0] for a,b in zip(spans,spans[1:])),'invalid native PC alias ranges')

@dataclass(frozen=True)
class Change:
    address:int
    before:int
    after:int
    def __post_init__(self):
        require(type(self.address)is int and BASE<=self.address<BASE+RAM and all(type(x)is int and 0<=x<=255 for x in (self.before,self.after)) and self.before!=self.after,'invalid native change byte')

@dataclass(frozen=True)
class LivePlan:
    world:str
    flash_before:str
    flash_after:str
    ram_before:str
    changes:tuple
    # Full proof ranges allow a host to compare unchanged aliases and to
    # reject stale entire RAM snapshots before touching either peer.
    checked_spans:tuple
    def __post_init__(self):
        require(len({c.address for c in self.changes})==len(self.changes),'overlapping native plan bytes')

def _slices(snapshot,aliases):
    p=snapshot.sections[1];profile=snapshot.profile
    require((aliases.count_offset,aliases.party_offset,aliases.storage_size)==(profile.count_offset,profile.party_offset,profile.storage_size),'native alias geometry differs from profile')
    native=snapshot.flash[p+profile.count_offset:p+profile.party_offset+CARD*MAX_PARTY]
    return ((aliases.sb1+profile.count_offset,native),(aliases.native_count,native[:1]),(aliases.native_party,native[profile.party_offset-profile.count_offset:]),(aliases.pc,snapshot.storage))

def plan(before,after,aliases,ewram):
    require(len(ewram)==RAM and before.profile==after.profile and before.generation==after.generation,'incompatible native plan snapshots')
    prior=_slices(before,aliases);projected=_slices(after,aliases);delta=[]
    for (a,old),(b,new) in zip(prior,projected):
        require(a==b and len(old)==len(new) and ewram[a-BASE:a-BASE+len(old)]==old,'stale native party/PC alias')
        for i,(x,y) in enumerate(zip(old,new)):
            if x!=y:delta.append(Change(a+i,x,y))
    return LivePlan(before.profile.world,digest(before.flash),digest(after.flash),digest(ewram),tuple(sorted(delta,key=lambda x:x.address)),tuple((a,len(v)) for a,v in prior))

def compose(pc_plan,other_changes):
    """Merge disjoint native writes; reject overlapping alias ownership.

    External bag/party planner must share the same exact Flash/RAM checkpoint;
    this function only composes byte sets, not independent Flash candidates.
    """
    # Unchanged byte ranges are still claimed by the PC party/storage proof;
    # a bag plan cannot silently mutate a checked alias even if PC itself had
    # no delta there. Overlapping proof is not safe independent composition.
    other=tuple(other_changes);require(all(not any(a<=c.address<a+n for a,n in pc_plan.checked_spans) for c in other),'overlapping PC/party/bag ownership')
    return LivePlan(pc_plan.world,pc_plan.flash_before,pc_plan.flash_after,pc_plan.ram_before,tuple(sorted((*pc_plan.changes,*other),key=lambda c:c.address)),pc_plan.checked_spans)

def apply_bytes(live,ewram,reverse=False):
    require(len(ewram)==RAM,'complete live RAM required')
    if not reverse:require(digest(ewram)==live.ram_before,'stale entire native RAM snapshot')
    out=bytearray(ewram)
    for c in live.changes:
        a=c.address-BASE;old,new=(c.after,c.before) if reverse else (c.before,c.after)
        require(out[a]==old,'stale native change byte');out[a]=new
    if reverse:require(digest(out)==live.ram_before,'native rollback did not restore full RAM')
    return bytes(out)

@dataclass(frozen=True)
class TransferPlan:
    pair:Paired
    source:LivePlan
    destination:LivePlan

def paired_plan(pair,roms,source_aliases,destination_aliases,source_ram,destination_ram):
    a,b=pair.source_before,pair.destination_before
    sa=read(a.profile,roms[a.profile.world],pair.source_after);sb=read(b.profile,roms[b.profile.world],pair.destination_after)
    return TransferPlan(pair,plan(a,sa,source_aliases,source_ram),plan(b,sb,destination_aliases,destination_ram))

def commit(plan_pair,source,destination,publish):
    """Paired runtime adapter contract; explicit compare/write/rollback.

    Each peer supplies read_flash(), read_ram(), write_flash(bytes),
    write_changes(tuple[Change]); its native core must already be frozen.
    publish(ledger) must atomically publish or raise without publication.
    No durable crash journal is claimed; existing coordinator can adopt this
    helper only when it supplies those guarantees. No runtime resumed here.
    """
    pair=plan_pair.pair; peers=((source,plan_pair.source,pair.source_before.flash,pair.source_after),(destination,plan_pair.destination,pair.destination_before.flash,pair.destination_after))
    originals=[];candidates=[]
    for peer,p,before,after in peers:
        ram=peer.read_ram();require(peer.read_flash()==before and digest(before)==p.flash_before and digest(after)==p.flash_after,'stale native Flash preflight');want=apply_bytes(p,ram);originals.append(ram);candidates.append(want)
    touched=[]
    try:
        for i,(peer,p,before,after) in enumerate(peers):
            touched.append(i)
            if before!=after:require(peer.write_flash(after) is not False,'native Flash restore failed')
            if p.changes:require(peer.write_changes(p.changes) is not False,'native live apply failed')
            require(peer.read_flash()==after and peer.read_ram()==candidates[i],'native paired readback drift')
        publish(pair.ledger)
    except Exception:
        # Allow partial byte application: rollback any address still at the
        # reviewed after-value, refuse unexplained writes. Both peers must
        # restore full observed RAM and Flash before the caller can resume.
        failures=[]
        for i in reversed(touched):
            peer,p,before,after=peers[i]
            try:
                now=peer.read_ram();changes=[]
                for c in p.changes:
                    x=now[c.address-BASE];require(x in (c.before,c.after),'unreviewed rollback byte');
                    if x==c.after:changes.append(Change(c.address,c.after,c.before))
                if peer.read_flash()!=before:require(peer.write_flash(before) is not False,'native rollback Flash refused')
                if changes:require(peer.write_changes(tuple(changes)) is not False,'native rollback RAM refused')
                require(peer.read_flash()==before and peer.read_ram()==originals[i],'native rollback readback differs')
            except Exception as exc:failures.append(exc)
        if failures:raise RuntimeError('paired native rollback failure; must not resume either core') from failures[0]
        raise
    return pair.ledger

@dataclass(frozen=True)
class ExternalDelta:
    """Independently reviewed bag/material delta applied to already-staged PC Flash.

    The external adapter owns the byte-to-item semantics. It must produce
    validated native RAM changes for this same prior snapshot and explicitly
    enumerate the only authorized Flash offsets (including shared checksums).
    """
    combined_flash:bytes
    allowed_flash:frozenset
    changes:tuple

def combine(plan_pair,roms,bindings,source_delta=None,destination_delta=None):
    """Compose two disjoint external deltas with PC before native publication."""
    pair=plan_pair.pair;inputs=((pair.source_before,pair.source_after,plan_pair.source,source_delta),(pair.destination_before,pair.destination_after,plan_pair.destination,destination_delta));out=[]
    for snap,pc_flash,pc_plan,delta in inputs:
        if delta is None:out.append((pc_flash,pc_plan));continue
        require(len(delta.combined_flash)==FLASH and all(type(i)is int and 0<=i<FLASH for i in delta.allowed_flash),'invalid external Flash scope')
        require(all(a==b or i in delta.allowed_flash for i,(a,b) in enumerate(zip(pc_flash,delta.combined_flash))),'external Flash mutation outside reviewed scope')
        rom=roms[snap.profile.world];a=read(snap.profile,rom,pc_flash);b=read(snap.profile,rom,delta.combined_flash)
        require(a.generation==b.generation and a.sections==b.sections and a.party==b.party and a.storage==b.storage and a.flash[a.sections[1]+a.profile.count_offset:a.sections[1]+a.profile.party_offset+CARD*MAX_PARTY]==b.flash[b.sections[1]+b.profile.count_offset:b.sections[1]+b.profile.party_offset+CARD*MAX_PARTY],'external delta changed PC or party aliases')
        c=compose(pc_plan,delta.changes);out.append((delta.combined_flash,replace(c,flash_after=digest(delta.combined_flash))))
    worlds=[]
    for cp in pair.ledger.worlds:
        if cp.world==pair.source_before.profile.world:cp=replace(cp,flash_sha=digest(out[0][0]))
        elif cp.world==pair.destination_before.profile.world:cp=replace(cp,flash_sha=digest(out[1][0]))
        worlds.append(cp)
    ledger=validate_ledger(replace(pair.ledger,worlds=tuple(worlds)),bindings)
    combined=replace(pair,source_after=out[0][0],destination_after=out[1][0],ledger=ledger)
    return TransferPlan(combined,out[0][1],out[1][1])

def export_candidate(directory,transfer,bindings):
    """Create an owner-private, immutable candidate bundle, never publish it.

    Intended opt-in bridge handoff for a native coordinator. It must recheck
    exact authenticated bound ROMs, live pointers, Flash/RAM hashes, native
    request and candidate content before any native writes or ledger publish.
    The caller supplies a fresh private directory; no existing saves touched.
    """
    import json,os
    from pathlib import Path
    from dataclasses import asdict
    p=Path(directory);p.mkdir(mode=0o700,parents=False,exist_ok=False)
    pair=transfer.pair
    require(digest(pair.source_after)==transfer.source.flash_after and digest(pair.destination_after)==transfer.destination.flash_after,'candidate Flash hash drift')
    data={'source.sav':pair.source_after,'destination.sav':pair.destination_after,
          'candidate-ledger.json':(json.dumps(ledger_doc(pair.ledger,bindings),sort_keys=True,separators=(',',':'))+'\n').encode(),
          'native-plan.json':(json.dumps({'schema':'xgba-shared-pc-native-plan-v1','source':asdict(transfer.source),'destination':asdict(transfer.destination)},sort_keys=True,separators=(',',':'))+'\n').encode()}
    for name,content in data.items():
        with os.fdopen(os.open(p/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f:f.write(content);f.flush();os.fsync(f.fileno())
    manifest={'schema':'xgba-shared-pc-candidate-v1','generation':pair.ledger.generation,'active':pair.ledger.active,'files':{n:digest(v) for n,v in data.items()}}
    with os.fdopen(os.open(p/'manifest.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as f:json.dump(manifest,f,sort_keys=True,separators=(',',':'));f.write('\n');f.flush();os.fsync(f.fileno())
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return manifest
