"""Canonical reviewed TM ownership and transactional native projection (R99).

The caller is the authoritative trusted coordinator. A sealed plan is an
integrity binding, not a digital authorization signature. Native handoff
integration remains opt-in. This module never creates regional key items.
"""
from dataclasses import dataclass,asdict,replace
import json,re,struct
from hashlib import sha256
from xgba_item_compatibility import Index,PROFILES,RR_ID,EE_ID
from xgba_tm_acquired_policy import (begin,settle,settle_native,SEMANTIC,
    PARTY as RR_PARTY_RAM,MACHINE_FIRST as RR_TM_RAM,PHYSICAL,EMPTY,require)
from xgba_tm_acquired_reverse import (expected_learn,settle_native_reverse,live_pocket,
    EE_PARTY_RAM,EE_SHA,TM_ID as EE_TM_ID)
from xgba_tardis_rr_tm import validate_rom as validate_rr, _write_rows, ITEM as RR_TM_ID,rr
from xgba_tardis_rr_party_witness import RR_LAYOUT
from xgba_tardis_hoenn_party import (EE_LAYOUT,EE_TM,EE_PARTY,EE_PARTY_COUNT,
    pocket,write_pocket,check_crc,check_changes)
from xgba_tardis_shared_potion import checked_sections,digest
from xgba_tardis_shared_transition import native as native_ee
from xgba_tardis_unbound_bag_witness import POCKETS

SCOPE={RR_ID:RR_TM_ID,EE_ID:EE_TM_ID}
HEX=re.compile(r'^[a-f0-9]{64}$')
ROOT_HASH='0'*64

def seal(value):
    return sha256(json.dumps(asdict(value),sort_keys=True,separators=(',',':')).encode()).hexdigest()

@dataclass(frozen=True,order=True)
class Lot:
    origin:str
    slot:int
    donor_sha:str
    source_pin:str
    semantic:str
    policy:str
    quantity:int
    @property
    def key(self):return self.origin,self.slot

def lot(origin,slot,quantity):
    require(type(origin)==str and type(slot)==int,'bad origin/native slot')
    b=Index().refs.get((origin,slot))
    require(b is not None and b.category=='tm' and b.scope=='shared','not a reviewed shared TM')
    require(type(quantity)==int and 1<=quantity<65536 and (b.policy!='reusable' or quantity==1),'invalid acquired TM quantity')
    return Lot(origin,slot,b.donor_sha256,b.source_pin,b.semantic,b.policy,quantity)

@dataclass(frozen=True,order=True)
class View:
    origin:str
    save_sha:str
    native_generation:int
    row:tuple
    receipt:str

@dataclass(frozen=True)
class Ownership:
    generation:int
    lots:tuple
    views:tuple=()
    previous_receipt:str=ROOT_HASH

def validate(state):
    require(type(state)==Ownership and type(state.generation)==int and state.generation>=0,'bad ownership generation')
    require(type(state.lots)==tuple and all(type(x)==Lot and type(x.origin)==str and type(x.slot)==int for x in state.lots),'invalid native lots')
    require(all(x==lot(x.origin,x.slot,x.quantity) for x in state.lots),'unreviewed acquired lot')
    require(state.lots==tuple(sorted(state.lots)),'noncanonical lots')
    require(len({x.key for x in state.lots})==len(state.lots),'duplicate origin lot')
    require(type(state.views)==tuple and all(type(v)==View and type(v.origin)==str for v in state.views),'invalid cached views')
    require(len({x.origin for x in state.views})==len(state.views),'duplicate cached world')
    for v in state.views:
        require(type(v)==View and v.origin in SCOPE and type(v.save_sha)==str and type(v.receipt)==str and HEX.fullmatch(v.save_sha) and HEX.fullmatch(v.receipt)
                and type(v.native_generation)==int and v.native_generation>=0
                and v.row in ((),((SCOPE[v.origin],1),)),'invalid native cached view')
    require(state.views==tuple(sorted(state.views)),'noncanonical cached views')
    require(isinstance(state.previous_receipt,str) and HEX.fullmatch(state.previous_receipt),'invalid receipt chain')
    return state

def ownership_document(state):
    """JSON-ready authoritative state with exact origin lots and world receipts."""
    return {'schema':'xgba-shared-tm-ownership-v1','state':asdict(validate(state))}

def ownership_from_document(doc):
    require(type(doc)==dict and set(doc)=={'schema','state'} and doc['schema']=='xgba-shared-tm-ownership-v1',
            'invalid ownership document schema')
    d=doc['state']
    require(type(d)==dict and set(d)=={'generation','lots','views','previous_receipt'},'invalid ownership fields')
    require(type(d['lots']) in (list,tuple) and type(d['views']) in (list,tuple),'invalid ownership lists')
    try:
        lots=tuple(Lot(**row) for row in d['lots'])
        views=tuple(View(origin=row['origin'],save_sha=row['save_sha'],native_generation=row['native_generation'],
            row=tuple(tuple(x) for x in row['row']),receipt=row['receipt']) for row in d['views']
            if type(row)==dict and set(row)=={'origin','save_sha','native_generation','row','receipt'})
    except (TypeError,KeyError) as e:raise ValueError('invalid ownership lot or world receipt') from e
    require(len(views)==len(d['views']),'invalid cached view fields')
    return validate(Ownership(d['generation'],lots,views,d['previous_receipt']))

def aggregate(state):
    d={}
    for l in validate(state).lots:
        k=(l.semantic,l.policy);d[k]=d.get(k,0)+l.quantity
    require(all(n<65536 for n in d.values()),'combined reviewed TM quantity overflow')
    return tuple((s,p,n) for (s,p),n in sorted(d.items()))

def select(state,semantic,explicit=None):
    candidates=[l for l in validate(state).lots if l.semantic==semantic]
    require(candidates,'TM entitlement absent')
    if explicit is not None:
        require(type(explicit)==tuple and len(explicit)==2,'invalid selected origin lot')
        candidates=[l for l in candidates if l.key==explicit]
        require(len(candidates)==1,'requested origin lot not owned')
    return min(candidates,key=lambda l:(l.policy!='reusable',l.origin,l.slot))

def presentation(state,target):
    """One logical move row; selected physical entitlement is one voucher.
    All exact lot ownership remains available to presentation / escrow.
    """
    validate(state);require(target in PROFILES,'unknown destination origin')
    rows=[]
    for semantic in sorted({l.semantic for l in state.lots}):
        lots=tuple(l for l in state.lots if l.semantic==semantic)
        supported=target in SCOPE and semantic==SEMANTIC
        chosen=select(state,semantic) if supported else None
        rows.append({'semantic':semantic,'usable':supported,'native_slot':SCOPE[target] if supported else None,
             'selected_origin_lot':chosen.key if chosen else None,
             'reusable':sum(x.quantity for x in lots if x.policy=='reusable'),
             'consumable':sum(x.quantity for x in lots if x.policy=='single-use'),
             'lots':tuple(asdict(x) for x in lots)})
    return tuple(rows)

@dataclass(frozen=True)
class Snapshot:
    target:str
    generation:int
    card:bytes
    inactive_party:bytes
    row:tuple
    other:tuple
    trainer:bytes
    sections:tuple

def inspect(target,rom,save):
    require(target in SCOPE,'destination capability is escrow-only')
    if target==RR_ID:
        validate_rr(rom);g,s,rows=rr.native(rom,save);off=s[1]+0x38;count=s[1]+0x34
        require(('keys',364,1) in rows,'existing regional RR TM Case required; no automatic key acquisition')
    else:
        require(digest(rom)==EE_SHA,'wrong exact EE donor')
        g,s,rows=native_ee(save,'ee');off=s[1]+EE_PARTY;count=s[1]+EE_PARTY_COUNT
        # Pinned struct Bag: items[30], keyItems[30], balls[16], TMs[64].
        # Regional keys are read-only and independently compared, never merged.
        rows+=tuple(('keys',i,q) for i,q in pocket(save,s,(0x5d8,30)))
    require(struct.unpack_from('<I',save,count)[0]==1,'scoped native teaching requires one recipient')
    machines=tuple((i,q) for name,i,q in rows if name=='machines')
    require(machines in ((),((SCOPE[target],1),)),'foreign/local machine pocket collision')
    if target==EE_ID:
        offset,length=EE_TM;key=struct.unpack_from('<H',save,s[0]+0xac)[0]
        expected=b''.join(struct.pack('<HH',i,q^key) for i,q in machines+((0,0),)*(length-len(machines)))
        require(save[s[1]+offset:s[1]+offset+length*4]==expected,'noncanonical native machine pocket placement')
    return Snapshot(target,g,save[off:off+100],save[off+100:off+600],machines,
                    tuple(row for row in rows if row[0]!='machines'),save[s[0]:s[0]+14],tuple(sorted(s.items())))

def _project_row(target,rom,save,want):
    before=inspect(target,rom,save)
    require(want in ((),((SCOPE[target],1),)),'unreviewed machine projection')
    if before.row==want:return save
    if target==RR_ID:
        out=_write_rows(rom,save,'machines',{0:want[0] if want else (0,0)})
    else:
        g,s=checked_sections(save,EE_LAYOUT);result=bytearray(save)
        allow=write_pocket(result,s,EE_TM,want);check_crc(result,s,EE_LAYOUT,[1])
        check_changes(save,result,allow,s,[1]);out=bytes(result)
    require(inspect(target,rom,out)==replace(before,row=want),'projection escaped reviewed native row')
    return out

@dataclass(frozen=True)
class Plan:
    state_sha:str
    generation:int
    target:str
    selected:tuple
    semantic:str
    base_sha:str
    staged_sha:str
    save_generation:int
    card_sha:str
    row:tuple

def prepare(state,target,rom,save,semantic=SEMANTIC,explicit=None):
    aggregate(state)
    require(target in SCOPE and semantic==SEMANTIC,'destination/move is escrow-only')
    l=select(state,semantic,explicit)
    snap=inspect(target,rom,save)
    cache=next((v for v in state.views if v.origin==target),None)
    if cache:
        require((cache.save_sha,cache.native_generation,cache.row)==(digest(save),snap.generation,snap.row),'stale destination cache')
    else:
        require(not snap.row,'unregistered native TM row is not canonical ownership')
    staged=_project_row(target,rom,save,((SCOPE[target],1),))
    p=Plan(seal(state),state.generation,target,l.key,semantic,digest(save),digest(staged),
           snap.generation,digest(snap.card),((SCOPE[target],1),))
    return p,staged

def checked_plan(state,p,rom,staged):
    require(type(p)==Plan and p.state_sha==seal(validate(state)) and p.generation==state.generation,
            'stale or replayed plan')
    require(p.target in SCOPE and p.semantic==SEMANTIC and HEX.fullmatch(p.base_sha)
            and digest(staged)==p.staged_sha,'invalid staged native checkpoint')
    sn=inspect(p.target,rom,staged)
    require((sn.generation,digest(sn.card),sn.row)==(p.save_generation,p.card_sha,p.row)
            and p.row==((SCOPE[p.target],1),),'staged native binding drift')
    cache=next((v for v in state.views if v.origin==p.target),None)
    prior_row=cache.row if cache else ()
    base=_project_row(p.target,rom,staged,prior_row)
    require(digest(base)==p.base_sha and (not cache or (cache.save_sha,cache.native_generation)==(p.base_sha,p.save_generation)),
            'plan base/native cached receipt drift')
    l=select(state,p.semantic,p.selected)
    ledger=aggregate(state)
    t=begin(ledger,state.generation,origin=l.origin,source_slot=l.slot,source_pin=l.source_pin,donor_sha=l.donor_sha)
    return sn,l,t,ledger

@dataclass(frozen=True)
class Applied:
    plan_sha:str
    completed:bool
    card_sha:str
    row:tuple

def live_card_row(target,session,rom):
    require(session.buf.raw[:len(rom)]==rom,'mounted original differs')
    if target==RR_ID:
        validate_rr(rom)
        _,addr,count=next(x for x in POCKETS if x[0]=='machines')
        require(addr==RR_TM_RAM,'RR native machine pointer drift')
        raw=session.ram(addr,count*4)
        require(raw in (EMPTY+bytes((count-1)*4),PHYSICAL+bytes((count-1)*4)),'RR native machine collision')
        return session.ram(RR_PARTY_RAM,100),((RR_TM_ID,1),) if raw[:4]==PHYSICAL else ()
    require(target==EE_ID,'unreviewed live target')
    return session.ram(EE_PARTY_RAM,100),live_pocket(session,rom)[2]

def apply_live(state,p,rom,staged,session,*,completed):
    """Call once paused after native result. Do not resume arbitrary gameplay.
    Canonical ownership is unchanged until authenticated native Save+cold commit.
    """
    sn,l,t,ledger=checked_plan(state,p,rom,staged)
    require(type(completed)==bool and session.flash()==staged,'staged native Flash changed before learning gate')
    if p.target==RR_ID:
        result,g=settle_native(session,rom,t,ledger,state.generation,sn.card,completed=completed)
    else:
        result,g=settle_native_reverse(session,rom,t,ledger,state.generation,sn.card,completed=completed)
    require(g==state.generation+1,'wrong gate generation')
    want=debit(state,l,completed)
    require(result==aggregate(want),'native gate disagreed with origin-specific canonical debit')
    card,row=live_card_row(p.target,session,rom)
    expected_row=() if completed and l.policy=='single-use' else p.row
    require(row==expected_row,'live selected projection mismatch')
    return Applied(seal(p),completed,digest(card),row)

def debit(state,l,completed):
    lots=[]
    for owned in state.lots:
        if owned.key==l.key and completed and l.policy=='single-use':
            if owned.quantity>1:lots.append(replace(owned,quantity=owned.quantity-1))
        else:lots.append(owned)
    return replace(state,lots=tuple(lots))

@dataclass(frozen=True)
class Cold:
    target:str
    save_sha:str
    native_generation:int
    card_sha:str
    row:tuple

def observe_cold(target,rom,saved,session):
    """Trusted host supplies a separate newly mounted native core after Continue."""
    sn=inspect(target,rom,saved)
    card,row=live_card_row(target,session,rom)
    require(session.flash()==saved and (card,row)==(sn.card,sn.row),'cold native state mismatch')
    return Cold(target,digest(saved),sn.generation,digest(card),row)

def commit(state,p,rom,staged,applied,saved,cold):
    sn,l,t,ledger=checked_plan(state,p,rom,staged)
    require(type(applied)==Applied and applied.plan_sha==seal(p) and type(applied.completed)==bool,'missing or mismatched native gate receipt')
    after=inspect(p.target,rom,saved)
    expected=() if applied.completed and l.policy=='single-use' else p.row
    require((after.row,digest(after.card))==(expected,applied.card_sha) and applied.row==expected,'native result drift')
    if applied.completed:
        if p.target==RR_ID:
            # RR internal native teaching is reusable before our gate.
            settle(t,ledger,state.generation,sn.card,after.card,PHYSICAL,PHYSICAL,completed=True)
        else:require(after.card==expected_learn(sn.card),'native EE successful lesson mismatch')
    else:require(after.card==sn.card,'cancelled/failed lesson mutated native party')
    # Normal Save for teaching; cancellation may leave projected checkpoint
    # intact, or perform one ordinary Save without changing party/pockets.
    require(after.generation==sn.generation+1 or (not applied.completed and saved==staged),'unexpected native Save generation')
    require(after.other==sn.other and after.inactive_party==sn.inactive_party and after.trainer==sn.trainer,'unrelated native pocket/party changed')
    require(all(saved[off:off+4096]==staged[off:off+4096] for _,off in sn.sections),'previous valid native bank changed')
    require(type(cold)==Cold and cold==Cold(p.target,digest(saved),after.generation,digest(after.card),after.row),'independent cold readback missing or changed')
    pending=debit(state,l,applied.completed)
    receipt=seal(cold)
    # Bind receipt to exact prior state and plan, not merely the destination row.
    chain=sha256((state.previous_receipt+seal(p)+seal(applied)+receipt).encode()).hexdigest()
    views=tuple(sorted(tuple(v for v in state.views if v.origin!=p.target)+(View(p.target,digest(saved),after.generation,after.row,chain),)))
    return validate(Ownership(state.generation+1,pending.lots,views,chain))
