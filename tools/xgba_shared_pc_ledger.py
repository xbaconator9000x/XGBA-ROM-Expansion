"""Reusable native PC custody ledger and opt-in paired transaction planner.

Canonical identity is (PID, OT), not species slot or box location. A dormant
party is a projection, not an additional owner. No implicit capture/release,
unknown card encoding, or stale native checkpoint can cross worlds. Profiles and
binding revisions are provided by an independently reviewed adapter; a raw ROM
species ID is never used as a global identity.
"""
from dataclasses import dataclass, replace
from hashlib import sha256
import struct
from xgba_tardis_party import checked_sections, checksum, u32, put16

FLASH=0x20000;RAM=0x40000;BASE=0x02000000;PC_SIZE=33744
PARTY=0x38;COUNT=0x34;CARD=100;MAX_PARTY=6
SIDE_SLOTS=2100

def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(x):return sha256(x).hexdigest()
def uid(card):
    require(len(card)>=8 and any(card[:8]),'empty native identity')
    return card[:8].hex()

@dataclass(frozen=True)
class Profile:
    world:str
    layout:tuple
    width:int
    slots:int
    # Data through reserved_end is known native record storage; a smaller
    # supported prefix may be reviewed without guessing the remaining slots.
    reserved_end:int
    validate:object              # exact donor/native save guard
    count_offset:int=COUNT
    party_offset:int=PARTY
    count_width:int=4
    storage_size:int=PC_SIZE
    allow_empty_seed:bool=False # reviewed pre-starter dormant world only
    def __post_init__(self):
        require(bool(self.world) and self.width in (58,80) and 0<self.slots<=SIDE_SLOTS and 4+self.width*self.slots<=self.reserved_end<=self.storage_size,'invalid native PC profile')
        require(len(self.layout)==14 and sum(x[1] for x in self.layout[5:14])==self.storage_size,'invalid native PC sector geometry')
        require(self.count_width in (1,4) and 0<=self.count_offset and self.count_offset+self.count_width<=self.party_offset and self.party_offset+MAX_PARTY*CARD<=self.layout[1][1],'invalid native party layout')

@dataclass(frozen=True)
class View:
    world:str
    parties:tuple                 # exact native accepted 100-byte variants; first preferred
    boxed:bytes|None              # reviewed native compressed/encrypted record or unsupported
    def __post_init__(self):
        require(bool(self.world) and bool(self.parties) and all(len(x)==CARD for x in self.parties),'invalid native party binding')
        require(len({uid(x) for x in self.parties})==1 and len(set(self.parties))==len(self.parties),'native party variant mismatch')
        if self.boxed is not None:require(len(self.boxed) in (58,80) and uid(self.boxed)==uid(self.parties[0]),'invalid box binding')

@dataclass(frozen=True)
class Revision:
    number:int
    canonical:bytes              # full exact origin party record, even while boxed
    views:tuple
    def __post_init__(self):
        require(type(self.number)is int and self.number>=0 and len(self.canonical)==CARD and self.views and len({v.world for v in self.views})==len(self.views),'invalid binding revision')
        require(all(uid(v.parties[0])==uid(self.canonical) for v in self.views),'canonical binding identity drift')
    def view(self,world):
        found=[v for v in self.views if v.world==world]
        require(len(found)==1,'no reviewed destination binding')
        return found[0]

@dataclass(frozen=True)
class Binding:
    identity:str
    origin:str
    species:str
    revisions:tuple
    # Stable revision identifiers need not be chronological ranks when a
    # newly reviewed intermediate native state is registered later.
    progression:tuple=()
    def __post_init__(self):
        require(self.origin and self.species and self.revisions and all(uid(r.canonical)==self.identity for r in self.revisions),'invalid canonical identity/binding')
        require(tuple(r.number for r in self.revisions)==tuple(range(len(self.revisions))),'binding revisions must be contiguous')
        require(all(r.canonical in r.view(self.origin).parties for r in self.revisions),'origin canonical record not a reviewed native variant')
        if self.progression:
            require(len(self.progression)==len(self.revisions) and all(type(x)is int and x>=0 for x in self.progression) and len(set(self.progression))==len(self.progression) and self.progression[0]==min(self.progression),'invalid reviewed revision progression')
    def rank(self,n):
        self.revision(n)
        return self.progression[n] if self.progression else n
    def revision(self,n):
        require(type(n)is int and 0<=n<len(self.revisions),'unknown binding revision')
        return self.revisions[n]

@dataclass(frozen=True)
class Position:
    kind:str
    index:int
    def __post_init__(self):
        require(type(self.index)is int and ((self.kind=='party' and 0<=self.index<MAX_PARTY) or (self.kind=='box' and 0<=self.index<SIDE_SLOTS)),'invalid PC position')

@dataclass(frozen=True)
class Owned:
    identity:str
    revision:int
    position:Position

@dataclass(frozen=True)
class Checkpoint:
    world:str
    generation:int
    flash_sha:str
    observed:tuple               # exact physical ownership/position mirror for this checkpoint

@dataclass(frozen=True)
class Ledger:
    active:str
    generation:int
    owned:tuple
    worlds:tuple
    def checkpoint(self,w):
        found=[c for c in self.worlds if c.world==w];require(len(found)==1,'missing native world checkpoint');return found[0]

@dataclass(frozen=True)
class Snapshot:
    profile:Profile
    flash:bytes
    generation:int
    sections:tuple
    party:tuple
    storage:bytes
    boxed:tuple
    def checkpoint(self,rows):return Checkpoint(self.profile.world,self.generation,digest(self.flash),tuple(rows))

def read(profile,rom,flash):
    require(len(flash)==FLASH,'complete native Flash required')
    profile.validate(rom,flash)
    gen,sec=checked_sections(flash,profile.layout);p=sec[1];count=int.from_bytes(flash[p+profile.count_offset:p+profile.count_offset+profile.count_width],'little')
    require((0 if profile.allow_empty_seed else 1)<=count<=MAX_PARTY,'invalid native party count')
    full=flash[p+profile.party_offset:p+profile.party_offset+MAX_PARTY*CARD]
    # Native PC deposit may leave stale bytes beyond native party count. Only
    # active records are owners; inactive tail is preserved, never reactivated.
    cards=tuple(full[i*CARD:(i+1)*CARD] for i in range(count))
    if not count:
        require(all(full[i*CARD:(i+1)*CARD] in (bytes(CARD),bytes(85)+b'\xff'+bytes(14)) for i in range(MAX_PARTY)), 'pre-starter native empty party has stale occupied data')
    st=b''.join(flash[sec[k]:sec[k]+profile.layout[k][1]] for k in range(5,14))
    require(len(st)==profile.storage_size and u32(st,0)<profile.slots//30,'unreviewed active box page')
    end=4+profile.width*profile.slots
    require(not any(st[end:profile.reserved_end]),'unreviewed native PC records outside supported window')
    boxes=tuple((i,st[4+i*profile.width:4+(i+1)*profile.width]) for i in range(profile.slots) if any(st[4+i*profile.width:4+(i+1)*profile.width]))
    ids=[uid(c) for c in cards]+[uid(c) for _,c in boxes];require(len(ids)==len(set(ids)),'duplicate native identity across party and PC')
    return Snapshot(profile,flash,gen,tuple(sec[k] for k in range(14)),cards,st,boxes)

def _registry(bindings):
    result={b.identity:b for b in bindings};require(len(result)==len(bindings),'duplicate binding identity');return result

def _matches(binding,world,raw,pos,minimum=None):
    found=[]
    for rev in binding.revisions:
        if minimum is not None and binding.rank(rev.number)<binding.rank(minimum):continue
        try:v=rev.view(world)
        except ValueError:continue
        if (raw in v.parties if pos.kind=='party' else raw==v.boxed):found.append(rev.number)
    return found

def observe(snapshot,bindings,prior=()):
    reg=_registry(bindings);old={x.identity:x.revision for x in prior};rows=[]
    cards=[(Position('party',i),c) for i,c in enumerate(snapshot.party)]+[(Position('box',i),c) for i,c in snapshot.boxed]
    for pos,raw in cards:
        key=uid(raw);require(key in reg,'unreviewed native identity')
        choices=_matches(reg[key],snapshot.profile.world,raw,pos,old.get(key));
        # If multiple revision encodings coincide (e.g. a boxed record), retain
        # the already-authoritative revision; never infer changed hidden data.
        n=old.get(key);require(n in choices or len(choices)==1,'unsupported or ambiguous native record revision')
        rows.append(Owned(key,n if n in choices else choices[0],pos))
    return tuple(rows)

def _check_owned(rows,*,allow_empty=False):
    require(len({r.identity for r in rows})==len(rows) and len({r.position for r in rows})==len(rows),'duplicate canonical ownership or position')
    require(sorted(r.position.index for r in rows if r.position.kind=='party')==list(range(sum(r.position.kind=='party' for r in rows))) and (any(r.position.kind=='party' for r in rows) or (allow_empty and not rows)),'invalid canonical party order')

def initialize(active, snapshots, bindings, generation=0):
    require(type(generation)is int and generation>=0 and len({x.profile.world for x in snapshots})==len(snapshots),'invalid ledger seed')
    by={x.profile.world:x for x in snapshots};require(active in by,'missing active seed')
    owned=observe(by[active],bindings);_check_owned(owned);ids={x.identity for x in owned}
    checkpoints=[]
    for snap in snapshots:
        rows=observe(snap,bindings,owned);_check_owned(rows,allow_empty=snap.profile.allow_empty_seed and snap.profile.world!=active);require({x.identity for x in rows}<=ids,'unreviewed dormant owner; explicit acquisition required')
        checkpoints.append(snap.checkpoint(rows))
    return validate_ledger(Ledger(active,generation,owned,tuple(checkpoints)),bindings)

def validate_ledger(ledger,bindings):
    reg=_registry(bindings);_check_owned(ledger.owned)
    require(type(ledger.generation)is int and ledger.generation>=0 and len({w.world for w in ledger.worlds})==len(ledger.worlds),'bad shared PC ledger shape')
    canonical={x.identity:x for x in ledger.owned};require(set(canonical)<=set(reg),'ledger identity missing trusted binding')
    for x in ledger.owned:reg[x.identity].revision(x.revision)
    require(ledger.checkpoint(ledger.active).observed==ledger.owned,'active ledger checkpoint not authoritative')
    for w in ledger.worlds:
        require(type(w.generation)is int and w.generation>=0 and len(w.flash_sha)==64 and all(x in '0123456789abcdef' for x in w.flash_sha),'bad native checkpoint metadata')
        _check_owned(w.observed,allow_empty=w.world!=ledger.active)
        for x in w.observed:
            require(x.identity in canonical and reg[x.identity].rank(x.revision)<=reg[x.identity].rank(canonical[x.identity].revision),'dormant unknown or future revision')
            reg[x.identity].revision(x.revision).view(w.world)
    return ledger

def ledger_doc(ledger,bindings):
    validate_ledger(ledger,bindings);reg=_registry(bindings)
    def pack(x):return {'identity':x.identity,'revision':x.revision,'position':[x.position.kind,x.position.index]}
    entries=[]
    for x in ledger.owned:
        b=reg[x.identity];entries.append({**pack(x),'origin':b.origin,'species':b.species,'canonical':b.revision(x.revision).canonical.hex()})
    return {'schema':'xgba-shared-pc-v1','active':ledger.active,'generation':ledger.generation,'owned':entries,'worlds':[{'world':w.world,'generation':w.generation,'sha256':w.flash_sha,'observed':[pack(x) for x in w.observed]} for w in ledger.worlds]}

def load_ledger(doc,bindings):
    require(isinstance(doc,dict) and set(doc)=={'schema','active','generation','owned','worlds'} and doc['schema']=='xgba-shared-pc-v1','unsupported PC ledger document')
    reg=_registry(bindings)
    def unpack(x,canonical=False):
        expected={'identity','revision','position'}|({'origin','species','canonical'} if canonical else set())
        require(isinstance(x,dict) and set(x)==expected and x['identity'] in reg and isinstance(x['position'],list) and len(x['position'])==2,'invalid PC ledger entry')
        b=reg[x['identity']];r=b.revision(x['revision'])
        if canonical:require(x['origin']==b.origin and x['species']==b.species and x['canonical']==r.canonical.hex(),'ledger canonical provenance/record drift')
        return Owned(b.identity,r.number,Position(*x['position']))
    worlds=[]
    for w in doc['worlds']:
        require(isinstance(w,dict) and set(w)=={'world','generation','sha256','observed'},'invalid native checkpoint')
        worlds.append(Checkpoint(w['world'],w['generation'],w['sha256'],tuple(unpack(x) for x in w['observed'])))
    return validate_ledger(Ledger(doc['active'],doc['generation'],tuple(unpack(x,True) for x in doc['owned']),tuple(worlds)),bindings)

def reconcile(ledger,source,bindings,expected_generation):
    validate_ledger(ledger,bindings)
    require(type(expected_generation)is int and ledger.generation==expected_generation and ledger.active==source.profile.world,'stale shared PC owner/generation')
    _check_owned(ledger.owned);prior=ledger.checkpoint(ledger.active)
    require(source.generation>=prior.generation and (source.generation>prior.generation or digest(source.flash)==prior.flash_sha),'stale or divergent active Flash')
    rows=observe(source,bindings,ledger.owned);_check_owned(rows)
    require({x.identity for x in rows}=={x.identity for x in ledger.owned},'native acquisition/release outside explicit custody transaction')
    return rows

def accept_checkpoint(ledger,source,bindings,expected_generation,rom):
    """Accept native party/PC relocation without changing worlds or owners."""
    require(read(source.profile,rom,source.flash)==source,'forged native snapshot')
    rows=reconcile(ledger,source,bindings,expected_generation)
    states=tuple(source.checkpoint(rows) if w.world==ledger.active else w for w in ledger.worlds)
    return validate_ledger(Ledger(ledger.active,ledger.generation+1,rows,states),bindings)


def rewrite(snapshot,rows,bindings):
    _check_owned(rows);reg=_registry(bindings);p=snapshot.profile;party=[];st=bytearray(snapshot.storage)
    # All supported slots are accounted by observed ownership. Metadata and
    # opaque native slots never get overwritten or reinterpreted.
    st[4:4+p.width*p.slots]=bytes(p.width*p.slots)
    for member in sorted(rows,key=lambda x:(x.position.kind!='party',x.position.index)):
        view=reg[member.identity].revision(member.revision).view(p.world)
        if member.position.kind=='party':party.append(view.parties[0])
        else:
            require(member.position.index<p.slots and view.boxed is not None and len(view.boxed)==p.width,'unreviewed destination box capacity/encoding')
            at=4+p.width*member.position.index;st[at:at+p.width]=view.boxed
    raw=bytearray(snapshot.flash);s=snapshot.sections;content=bytearray(snapshot.flash[s[1]+p.party_offset:s[1]+p.party_offset+MAX_PARTY*CARD]);content[:len(party)*CARD]=b''.join(party)
    if len(party)<len(snapshot.party):content[len(party)*CARD:len(snapshot.party)*CARD]=bytes((len(snapshot.party)-len(party))*CARD)
    raw[s[1]+p.count_offset:s[1]+p.count_offset+p.count_width]=len(party).to_bytes(p.count_width,'little');raw[s[1]+p.party_offset:s[1]+p.party_offset+MAX_PARTY*CARD]=content
    changed={1} if raw[s[1]+p.count_offset:s[1]+p.party_offset+MAX_PARTY*CARD]!=snapshot.flash[s[1]+p.count_offset:s[1]+p.party_offset+MAX_PARTY*CARD] else set()
    off=0
    for k in range(5,14):
        n=p.layout[k][1]
        if st[off:off+n]!=snapshot.storage[off:off+n]:raw[s[k]:s[k]+n]=st[off:off+n];changed.add(k)
        off+=n
    for k in changed:put16(raw,s[k]+0xff6,checksum(raw[s[k]:s[k]+p.layout[k][1]]))
    require(checked_sections(raw,p.layout)==(snapshot.generation,{k:s[k] for k in range(14)}),'native projected bank changed')
    return bytes(raw)

@dataclass(frozen=True)
class Paired:
    source_before:Snapshot
    destination_before:Snapshot
    source_after:bytes
    destination_after:bytes
    ledger:Ledger

def stage(ledger,source,destination,bindings,expected_generation,roms):
    require(source.profile.world!=destination.profile.world,'same world route')
    require(read(source.profile,roms[source.profile.world],source.flash)==source and read(destination.profile,roms[destination.profile.world],destination.flash)==destination,'forged or stale native snapshot')
    rows=reconcile(ledger,source,bindings,expected_generation);d=ledger.checkpoint(destination.profile.world)
    require(destination.generation==d.generation and digest(destination.flash)==d.flash_sha,'stale dormant destination Flash')
    require(observe(destination,bindings,d.observed)==d.observed,'dormant native ownership drift')
    # Preserve native source party as a dormant, explicitly non-authoritative
    # mirror (engine must retain one playable member); remove moved PC records.
    # Preserve exact source native party variants, never normalize them on exit.
    src_rows=tuple(x for x in rows if x.position.kind=='party')
    src=bytearray(rewrite(source,src_rows,bindings));p=source.sections[1];profile=source.profile
    src[p+profile.count_offset:p+profile.party_offset+MAX_PARTY*CARD]=source.flash[p+profile.count_offset:p+profile.party_offset+MAX_PARTY*CARD]
    put16(src,p+0xff6,checksum(src[p:p+source.profile.layout[1][1]]));src=bytes(src)
    dst=rewrite(destination,rows,bindings)
    a=read(source.profile,roms[source.profile.world],src);b=read(destination.profile,roms[destination.profile.world],dst)
    require(observe(a,bindings,src_rows)==src_rows and observe(b,bindings,rows)==rows,'paired native ownership readback mismatch')
    states=tuple(a.checkpoint(src_rows) if x.world==source.profile.world else b.checkpoint(rows) if x.world==destination.profile.world else x for x in ledger.worlds)
    return Paired(source,destination,src,dst,validate_ledger(Ledger(destination.profile.world,ledger.generation+1,rows,states),bindings))
