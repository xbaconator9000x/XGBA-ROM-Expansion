"""R100 expandable canonical PC placement over R77 identity/revision bindings.

Logical 30-slot boxes are independent from a game's reviewed physical window.
Native mirrors are caches, never additional owners. This is an opt-in
standalone contract, not a resident PC UI or native acquisition/release hook.
"""
from dataclasses import dataclass,replace
from hashlib import sha256
from pathlib import Path
import json,re,os,tempfile,fcntl
from xgba_shared_pc_ledger import (Binding,Owned,Position,Profile,Ledger,
    uid,require,digest,read,observe,rewrite,validate_ledger,SIDE_SLOTS)

BOX_SIZE=30
MAX_BOXES=1000 # bounded durable format, 30,000 logical slots
SCHEMA='xgba-virtual-pc-v2'
HEX64=re.compile(r'^[0-9a-f]{64}$')
HEX16=re.compile(r'^[0-9a-f]{16}$')

def stable(obj):return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def hashdoc(obj):return digest(stable(obj))
def registry(bindings):
    r={b.identity:b for b in bindings}
    require(len(r)==len(bindings) and all(type(b)==Binding for b in bindings),'duplicate or invalid trusted binding')
    return r

@dataclass(frozen=True)
class Logical:
    kind:str
    index:int
    def __post_init__(self):
        require(type(self.index)==int and ((self.kind=='party' and 0<=self.index<6) or
                (self.kind=='box' and 0<=self.index<MAX_BOXES*BOX_SIZE)),'invalid logical position')

@dataclass(frozen=True)
class Entry:
    identity:str
    origin:str
    species:str
    revision:int
    canonical:bytes
    position:Logical

def entry(binding,revision,position):
    r=binding.revision(revision)
    return Entry(binding.identity,binding.origin,binding.species,r.number,r.canonical,position)

def order(x):return x.position.kind!='party',x.position.index

@dataclass(frozen=True)
class Cache:
    world:str
    page:int
    capacity:int
    native_generation:int
    flash_sha:str
    observed:tuple          # existing R77 physical Owned rows only
    epoch:int               # store generation of active projection

@dataclass(frozen=True)
class Store:
    active:str
    generation:int
    boxes:int
    entries:tuple
    caches:tuple=()
    def cache(self,world):return next((x for x in self.caches if x.world==world),None)

def validate(store,bindings):
    require(type(store)==Store and type(store.active)==str and bool(store.active) and
        type(store.generation)==int and store.generation>=0 and type(store.boxes)==int and
        1<=store.boxes<=MAX_BOXES,'invalid store header')
    require(type(store.entries)==tuple and all(type(e)==Entry and type(e.position)==Logical for e in store.entries),'bad canonical entry type')
    require(store.entries==tuple(sorted(store.entries,key=order)),'noncanonical logical entry ordering')
    r=registry(bindings);ids=set();pos=set();party=0
    for e in store.entries:
        require(type(e.identity)==str and HEX16.fullmatch(e.identity) and type(e.canonical)==bytes and
            len(e.canonical)==100 and uid(e.canonical)==e.identity and type(e.origin)==str and bool(e.origin)
            and len(e.origin)<=128 and type(e.species)==str and bool(e.species) and len(e.species)<=256
            and type(e.revision)==int and e.revision>=0,'invalid canonical record/provenance')
        require(e.identity not in ids and e.position not in pos,'duplicate canonical identity or position')
        ids.add(e.identity);pos.add(e.position)
        b=r.get(e.identity)
        if b is not None:
            require((e.origin,e.species,e.canonical)==(b.origin,b.species,b.revision(e.revision).canonical),'trusted binding provenance or revision mismatch')
        if e.position.kind=='party':
            require(e.position.index==party and b is not None,'party order or unreviewed escrow recipient');party+=1
            # A current active party must have a reviewed party encoding.
            b.revision(e.revision).view(store.active)
        else:require(e.position.index<store.boxes*BOX_SIZE,'logical box beyond allocated capacity')
    require(1<=party<=6,'party must retain one reviewed playable member')
    require(type(store.caches)==tuple and all(type(c)==Cache and type(c.world)==str for c in store.caches),'invalid cache list')
    require(len({c.world for c in store.caches})==len(store.caches) and
            store.caches==tuple(sorted(store.caches,key=lambda c:c.world)),'duplicate/noncanonical world cache')
    by={e.identity:e for e in store.entries}
    for c in store.caches:
        require(type(c.world)==str and bool(c.world) and type(c.capacity)==int and c.capacity>=BOX_SIZE
            and c.capacity<=SIDE_SLOTS and c.capacity%BOX_SIZE==0 and type(c.page)==int and 0<=c.page and c.page*c.capacity<store.boxes*BOX_SIZE
            and type(c.native_generation)==int and c.native_generation>=0 and type(c.flash_sha)==str and HEX64.fullmatch(c.flash_sha)
            and type(c.epoch)==int and 0<=c.epoch<=store.generation and type(c.observed)==tuple
            and all(type(x)==Owned and type(x.position)==Position and type(x.identity)==str and HEX16.fullmatch(x.identity)
                    and type(x.revision)==int and x.revision>=0 for x in c.observed),'invalid cached native window')
        require(len({x.position for x in c.observed})==len(c.observed) and len({x.identity for x in c.observed})==len(c.observed),'duplicate cached identity or position')
        pc=[x.position.index for x in c.observed if x.position.kind=='party']
        require(pc==list(range(len(pc))),'cached native party order')
        for x in c.observed:
            require(x.identity in by and (x.position.kind=='party' or x.position.index<min(c.capacity,store.boxes*BOX_SIZE-c.page*c.capacity)),'cached unknown owner or physical slot')
            if x.identity in r:
                b=r[x.identity];require(b.rank(x.revision)<=b.rank(by[x.identity].revision),'cached future native revision')
                view=b.revision(x.revision).view(c.world)
                require(x.position.kind=='party' or view.boxed is not None,'cached missing box encoding')
    return store

def make(active,generation,boxes,entries,bindings,caches=()):
    return validate(Store(active,generation,boxes,tuple(sorted(entries,key=order)),tuple(sorted(caches,key=lambda x:x.world))),bindings)

def _doc_entry(e):
    return dict(identity=e.identity,origin=e.origin,species=e.species,revision=e.revision,
        canonical=e.canonical.hex(),position=[e.position.kind,e.position.index])
def _physical(x):return dict(identity=x.identity,revision=x.revision,position=[x.position.kind,x.position.index])
def document(s,bindings):
    validate(s,bindings)
    return dict(schema=SCHEMA,active=s.active,generation=s.generation,boxes=s.boxes,
        entries=[_doc_entry(e) for e in s.entries],caches=[dict(world=c.world,page=c.page,capacity=c.capacity,
            native_generation=c.native_generation,flash_sha=c.flash_sha,epoch=c.epoch,
            observed=[_physical(x) for x in c.observed]) for c in s.caches])
def state_hash(s,bindings):return hashdoc(document(s,bindings))

def encode(s,bindings):
    d=document(s,bindings);return stable({'payload':d,'sha256':hashdoc(d)})+b'\n'
def _unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,'duplicate JSON key');out[k]=v
    return out

def decode(raw,bindings):
    require(type(raw)==bytes and 0<len(raw)<=32*1024*1024,'invalid/oversize canonical checkpoint')
    try:d=json.loads(raw,object_pairs_hook=_unique)
    except (UnicodeError,ValueError) as e:raise ValueError('invalid canonical checkpoint JSON') from e
    require(type(d)==dict and set(d)=={'payload','sha256'} and type(d['payload'])==dict and d['sha256']==hashdoc(d['payload']),'canonical checkpoint checksum mismatch')
    p=d['payload']
    require(set(p)=={'schema','active','generation','boxes','entries','caches'} and p['schema']==SCHEMA
            and type(p['entries'])==list and type(p['caches'])==list,'unsupported store schema')
    def unpack(row):
        require(type(row)==dict and set(row)=={'identity','origin','species','revision','canonical','position'}
            and type(row['position'])==list and len(row['position'])==2 and type(row['canonical'])==str
            and re.fullmatch(r'[0-9a-f]{200}',row['canonical']),'invalid entry data')
        return Entry(row['identity'],row['origin'],row['species'],row['revision'],bytes.fromhex(row['canonical']),Logical(*row['position']))
    def phys(row):
        require(type(row)==dict and set(row)=={'identity','revision','position'} and type(row['position'])==list and len(row['position'])==2
                and type(row['identity'])==str and HEX16.fullmatch(row['identity'])
                and type(row['revision'])==int and row['revision']>=0,'invalid native cached item')
        return Owned(row['identity'],row['revision'],Position(*row['position']))
    caches=[]
    for x in p['caches']:
        require(type(x)==dict and set(x)=={'world','page','capacity','native_generation','flash_sha','epoch','observed'}
                and type(x['observed'])==list,'invalid cached window document')
        caches.append(Cache(x['world'],x['page'],x['capacity'],x['native_generation'],x['flash_sha'],tuple(phys(r) for r in x['observed']),x['epoch']))
    return validate(Store(p['active'],p['generation'],p['boxes'],tuple(unpack(e) for e in p['entries']),tuple(caches)),bindings)

def migrate_v1(old,bindings,profiles,boxes=70):
    """Only a validated old R77 ledger; preserve exact cached native windows."""
    validate_ledger(old,bindings);r=registry(bindings)
    require(type(boxes)==int and 70<=boxes<=MAX_BOXES,'migration must retain legacy 2100 logical slots')
    entries=tuple(entry(r[x.identity],x.revision,Logical(x.position.kind,x.position.index)) for x in old.owned)
    caches=[]
    for v in old.worlds:
        p=profiles[v.world];require(type(p)==Profile and p.world==v.world and p.slots%BOX_SIZE==0,'unreviewed migration window profile')
        require(all(x.position.kind=='party' or x.position.index<p.slots for x in v.observed),'legacy cache beyond native scope')
        caches.append(Cache(v.world,0,p.slots,v.generation,v.flash_sha,v.observed,old.generation))
    return make(old.active,old.generation,boxes,entries,bindings,caches)

def _confirm(s,bindings,expected):
    validate(s,bindings);require(type(expected)==int and expected==s.generation,'stale logical PC generation')

def expand(s,boxes,bindings,expected):
    _confirm(s,bindings,expected)
    require(type(boxes)==int and s.boxes<boxes<=MAX_BOXES,'invalid expansion')
    return make(s.active,s.generation+1,boxes,s.entries,bindings,s.caches)

def relocate(s,identity,destination,bindings,expected,*,swap=False):
    """Deposit, withdraw or move. Stable identity; party order kept compact."""
    _confirm(s,bindings,expected)
    require(type(destination)==Logical and type(swap)==bool,'invalid destination')
    by={e.identity:e for e in s.entries};require(identity in by,'unknown canonical identity')
    e=by[identity];require(e.position!=destination,'no-op relocation')
    occupied=next((x for x in s.entries if x.position==destination),None)
    require(not occupied or swap,'occupied destination')
    if destination.kind=='box':require(destination.index<s.boxes*BOX_SIZE,'logical box outside capacity')
    if destination.kind=='party' and not occupied:
        require(destination.index==sum(x.position.kind=='party' for x in s.entries),'withdraw only into next empty party slot')
    rows=[replace(x,position=destination) if x.identity==identity else
          replace(x,position=e.position) if occupied and x.identity==occupied.identity else x for x in s.entries]
    party=sorted((x for x in rows if x.position.kind=='party'),key=order)
    rest=[x for x in rows if x.position.kind=='box']
    rows=[replace(x,position=Logical('party',i)) for i,x in enumerate(party)]+rest
    return make(s.active,s.generation+1,s.boxes,rows,bindings,s.caches)

def sort_boxes(s,first_box,box_count,bindings,expected):
    _confirm(s,bindings,expected)
    require(type(first_box)==type(box_count)==int and 0<=first_box and 1<=box_count and first_box+box_count<=s.boxes,'invalid sort range')
    lo,hi=first_box*BOX_SIZE,(first_box+box_count)*BOX_SIZE
    group=[e for e in s.entries if e.position.kind=='box' and lo<=e.position.index<hi]
    selected={e.identity for e in group}
    group.sort(key=lambda e:(e.species,e.origin,e.identity))
    rows=[e for e in s.entries if e.identity not in selected]+[replace(e,position=Logical('box',lo+i)) for i,e in enumerate(group)]
    return make(s.active,s.generation+1,s.boxes,rows,bindings,s.caches)

@dataclass(frozen=True)
class Window:
    owner_sha:str
    world:str
    page:int
    capacity:int
    width:int
    native:tuple
    escrow:tuple              # logical occupied position and identity; never silently omitted
    limit:int                 # last partial page may forbid native aliases past logical cap

def project(s,profile,page,bindings):
    validate(s,bindings)
    require(type(profile)==Profile and profile.slots%BOX_SIZE==0 and type(page)==int and page>=0,'invalid native page profile')
    start=page*profile.slots;limit=min(profile.slots,s.boxes*BOX_SIZE-start)
    require(limit>0,'logical page outside capacity')
    r=registry(bindings);visible=[];escrow=[]
    for e in s.entries:
        if e.position.kind=='box' and not start<=e.position.index<start+limit:continue
        b=r.get(e.identity)
        view=None
        if b is not None:
            try:view=b.revision(e.revision).view(profile.world)
            except ValueError:pass
        if e.position.kind=='party':
            require(view is not None,'unsupported native party member; box it first')
            visible.append(Owned(e.identity,e.revision,Position('party',e.position.index)))
        elif view is None or view.boxed is None or len(view.boxed)!=profile.width:
            escrow.append((e.position.index,e.identity))
        else:visible.append(Owned(e.identity,e.revision,Position('box',e.position.index-start)))
    return Window(state_hash(s,bindings),profile.world,page,profile.slots,profile.width,tuple(visible),tuple(escrow),limit)

def reconcile_page(s,profile,window,actual,bindings,expected):
    """Trusted observed physical rows only; no capture/release or new identities."""
    _confirm(s,bindings,expected)
    require(window==project(s,profile,window.page,bindings),'stale or altered native page')
    require(type(actual)==tuple and all(type(x)==Owned and type(x.position)==Position and type(x.identity)==str and HEX16.fullmatch(x.identity) and type(x.revision)==int and x.revision>=0 for x in actual),'invalid native observation')
    require(len({x.position for x in actual})==len(actual) and len({x.identity for x in actual})==len(actual)
            and {x.identity for x in actual}=={x.identity for x in window.native},'native ownership changed or duplicate')
    r=registry(bindings);old={x.identity:x for x in s.entries};visible={x.identity for x in window.native}
    rows=[e for e in s.entries if e.identity not in visible];blocked={i for i,_ in window.escrow}
    start=window.page*window.capacity
    for x in actual:
        b=r[x.identity];prior=old[x.identity]
        require(b.rank(x.revision)>=b.rank(prior.revision),'native revision rollback')
        view=b.revision(x.revision).view(profile.world)
        if x.position.kind=='party':pos=Logical('party',x.position.index)
        else:
            require(x.position.index<window.limit and start+x.position.index not in blocked
                and view.boxed is not None and len(view.boxed)==window.width,'native slot outside page or conflicts with escrow')
            pos=Logical('box',start+x.position.index)
        rows.append(entry(b,x.revision,pos))
    return make(profile.world,s.generation+1,s.boxes,rows,bindings,s.caches)

@dataclass(frozen=True)
class Prepared:
    window:Window
    base_sha:str
    staged:bytes

def stage_native(s,profile,page,bindings,rom,snapshot):
    require(read(profile,rom,snapshot.flash)==snapshot,'forged native snapshot')
    w=project(s,profile,page,bindings);cache=s.cache(profile.world)
    if cache:
        require((cache.capacity,cache.native_generation,cache.flash_sha)==(profile.slots,snapshot.generation,digest(snapshot.flash)),
                'stale or unregistered native window')
        require(observe(snapshot,bindings,cache.observed)==cache.observed,'native cached owner drift')
    else:
        require(not snapshot.boxed,'unregistered native PC row; explicit migration required')
        observed=observe(snapshot,bindings,w.native)
        require(set(observed)<=set(x for x in w.native if x.position.kind=='party'),'unregistered native party owner')
    staged=rewrite(snapshot,w.native,bindings)
    after=read(profile,rom,staged)
    require(observe(after,bindings,w.native)==w.native,'native staged page readback drift')
    return Prepared(w,digest(snapshot.flash),staged)

def _cache_update(s,profile,window,snapshot,rows,bindings):
    c=Cache(profile.world,window.page,profile.slots,snapshot.generation,digest(snapshot.flash),rows,s.generation)
    return make(s.active,s.generation,s.boxes,s.entries,bindings,tuple(x for x in s.caches if x.world!=profile.world)+(c,))

def commit_page(s,profile,prepared,bindings,rom,before,after):
    require(prepared==stage_native(s,profile,prepared.window.page,bindings,rom,before),'stale page prepare')
    require(read(profile,rom,after.flash)==after and after.flash==prepared.staged,'native page readback differs')
    out=make(profile.world,s.generation+1,s.boxes,s.entries,bindings,s.caches)
    return _cache_update(out,profile,prepared.window,after,prepared.window.native,bindings)

def reconcile_native(s,profile,bindings,rom,actual,expected):
    _confirm(s,bindings,expected);c=s.cache(profile.world)
    require(s.active==profile.world and c is not None and c.epoch==s.generation and c.capacity==profile.slots,
            'no current active native page; reproject edited store first')
    require(read(profile,rom,actual.flash)==actual and actual.generation>=c.native_generation and
            (actual.generation>c.native_generation or digest(actual.flash)==c.flash_sha),'stale/divergent native checkpoint')
    w=project(s,profile,c.page,bindings)
    require(w.native==c.observed,'cached canonical page drift')
    rows=observe(actual,bindings,c.observed)
    out=reconcile_page(s,profile,w,rows,bindings,expected)
    return _cache_update(out,profile,w,actual,rows,bindings)

class DurabilityUncertain(RuntimeError):pass

def publish(path,s,bindings,*,expected_sha):
    """Trusted local POSIX checkpoint publication, generation CAS and fsync.

    Native Flash paired publication is the future coordinator's job. A crash
    after replace but before directory fsync is reported as uncertain, not
    falsely rolled back. Only the named committed file is recovered.
    """
    path=Path(path);data=encode(s,bindings)
    with open(path.with_name(path.name+'.lock'),'a+b') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if path.exists():
            raw=path.read_bytes();old=decode(raw,bindings)
            require(digest(raw)==expected_sha and s.generation==old.generation+1,'stale checkpoint publication')
            previous={e.identity:e for e in old.entries};current={e.identity:e for e in s.entries};reg=registry(bindings)
            require(set(previous)==set(current) and s.boxes>=old.boxes,'implicit acquisition/release or capacity shrink before publication')
            for key,e in previous.items():
                n=current[key]
                require((n.origin,n.species)==(e.origin,e.species),'canonical provenance changed before publication')
                if key in reg:require(reg[key].rank(n.revision)>=reg[key].rank(e.revision),'published revision rollback')
                else:require((n.revision,n.canonical)==(e.revision,e.canonical),'opaque origin record changed')
        else:require(expected_sha is None,'missing checkpoint for CAS publication')
        fd,tmp=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
        replaced=False
        try:
            with os.fdopen(fd,'wb') as out:
                out.write(data);out.flush();os.fsync(out.fileno())
            os.replace(tmp,path);replaced=True
            try:
                directory=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
                try:os.fsync(directory)
                finally:os.close(directory)
            except OSError as e:raise DurabilityUncertain('checkpoint replaced; directory durability uncertain; stop and recover') from e
        finally:
            if not replaced:
                try:os.unlink(tmp)
                except FileNotFoundError:pass
        return digest(data)

def recover(path,bindings):
    raw=Path(path).read_bytes();return decode(raw,bindings),digest(raw)
