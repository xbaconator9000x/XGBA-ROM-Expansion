"""Pure single-envelope owner/visibility journal design (synthetic tokens only).

No filesystem, native Flash, emulator or owner persistence is performed here.
The real owner transaction must authenticate its complete PC store and native
mirrors and include the visibility receipt in the same atomic envelope.
"""
from dataclasses import asdict,dataclass,replace
from hashlib import sha256
import json

from regional_bag import RegionalLedger
import xgba_slot_budget as slots
import xgba_seven_native_bag as seven

SCHEMA="xgba-owner-visibility-journal-model-v1"

def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(raw):return sha256(raw).hexdigest()
def stable(doc):return json.dumps(doc,separators=(',',':'),sort_keys=True).encode()
def _unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,'Duplicate owner journal JSON field')
        out[k]=v
    return out

@dataclass(frozen=True)
class Mirror:
    world:str
    donor_sha:str
    runtime_sha:str
    native_generation:int
    # Synthetic opaque token in this model, not actual cartridge or Flash.
    token:str
    native_sha:str

def mirror(world,generation,token):
    c=seven.PROFILES[world]
    require(type(token) is str and bool(token),'Missing synthetic mirror token')
    return Mirror(world,c.donor_sha,c.runtime_sha,generation,token,digest(token.encode()))

@dataclass(frozen=True)
class Owner:
    schema:str
    binding_sha:str
    parent_sha:str|None
    ledger:RegionalLedger
    visibility:slots.VisibilityReceipt
    mirrors:tuple
    # Opaque synthetic canonical PC owner token. Real PC validation remains
    # the responsibility of the existing authenticated owner transaction.
    owner_token:str

def _inventory(owner,decoded):
    require(type(owner) is Owner and owner.schema==SCHEMA and slots._digest_text(owner.binding_sha)
            and (owner.parent_sha is None or slots._digest_text(owner.parent_sha))
            and type(owner.owner_token) is str and owner.owner_token,'Invalid owner model schema/identity')
    slots._topology(owner.ledger)
    require(tuple(m.world for m in owner.mirrors)==tuple(sorted(seven.PROFILES)),
            'Incomplete/duplicate native mirror registry')
    for m in owner.mirrors:
        require(type(m) is Mirror and type(m.native_generation) is int and m.native_generation>=0 and
                m==mirror(m.world,m.native_generation,m.token),'Wrong native mirror identity/token')
    active=next(m for m in owner.mirrors if m.world==owner.ledger.active)
    key=(active.world,active.native_sha)
    require(key in decoded,'Missing independent decoded active snapshot evidence')
    pockets=slots._normalize(active.world,decoded[key])
    expected=slots._make_receipt(owner.ledger,pockets,owner.visibility.visible,owner.visibility.escrow,
                    active.native_generation,active.native_sha,active.donor_sha,active.runtime_sha)
    require(owner.visibility==expected,'Owner visibility receipt differs from canonical state/mirror')
    return active,pockets

def encode(owner,decoded):
    _inventory(owner,decoded)
    p=asdict(owner)
    return stable(dict(payload=p,sha256=digest(stable(p))))

def read(raw,*,binding_sha,decoded):
    try:
        envelope=json.loads(raw,object_pairs_hook=_unique)
        require(type(envelope) is dict and set(envelope)=={'payload','sha256'},'Invalid owner journal envelope')
        p=envelope['payload']
        require(type(p) is dict and envelope['sha256']==digest(stable(p)) and
                set(p)=={'schema','binding_sha','parent_sha','ledger','visibility','mirrors','owner_token'},
                'Owner journal checksum/schema differs')
        require(p['binding_sha']==binding_sha,'Wrong owner binding registry')
        l=p['ledger'];require(type(l) is dict and set(l)=={'shared','buckets','active','generation'},'Invalid ledger fields')
        ledger=RegionalLedger(tuple(tuple(x) for x in l['shared']),
                 tuple((w,tuple(tuple(r) for r in rows)) for w,rows in l['buckets']),l['active'],l['generation'])
        v=dict(p['visibility']);v['visible']=tuple(tuple(x) for x in v['visible']);v['escrow']=tuple(tuple(x) for x in v['escrow'])
        visibility=slots.VisibilityReceipt(**v)
        owner=Owner(p['schema'],p['binding_sha'],p['parent_sha'],ledger,visibility,
              tuple(Mirror(**m) for m in p['mirrors']),p['owner_token'])
        _inventory(owner,decoded)
        require(raw==encode(owner,decoded),'Noncanonical owner journal encoding')
        return owner
    except (KeyError,TypeError,UnicodeError,AttributeError,IndexError) as exc:
        raise ValueError('Invalid owner journal document') from exc

def initial(ledger,receipt,mirrors,*,binding_sha,owner_token,decoded):
    o=Owner(SCHEMA,binding_sha,None,ledger,receipt,tuple(sorted(mirrors,key=lambda m:m.world)),owner_token)
    return encode(o,decoded)

def _replace_mirror(owner,new):
    return tuple(new if m.world==new.world else m for m in owner.mirrors)

def save_candidate(current,*,expected_sha,binding_sha,decoded,after,owner_token):
    old=read(current,binding_sha=binding_sha,decoded=decoded)
    require(digest(current)==expected_sha,'Stale owner CAS')
    prior,pockets=_inventory(old,decoded)
    require(type(after) is Mirror and after.world==prior.world and (after.world,after.native_sha) in decoded,
            'Wrong ordinary-save mirror')
    ledger,receipt=slots.settle(old.ledger,old.visibility,pockets,decoded[(after.world,after.native_sha)],
            prior_generation=prior.native_generation,prior_sha=prior.native_sha,
            after_generation=after.native_generation,after_sha=after.native_sha,
            donor_sha=after.donor_sha,runtime_sha=after.runtime_sha)
    return encode(Owner(SCHEMA,binding_sha,expected_sha,ledger,receipt,
                       _replace_mirror(old,after),owner_token),decoded)

def travel_candidate(current,*,expected_sha,binding_sha,decoded,after,owner_token):
    old=read(current,binding_sha=binding_sha,decoded=decoded)
    require(digest(current)==expected_sha,'Stale owner CAS')
    require(type(after) is Mirror and after.world in seven.PROFILES and after.world!=old.ledger.active,
            'Unknown or same-world target')
    prior=next(m for m in old.mirrors if m.world==after.world)
    require(after.native_generation==prior.native_generation and (prior.world,prior.native_sha) in decoded and
            (after.world,after.native_sha) in decoded,'Missing exact destination prior/readback or native generation differs')
    ledger=replace(old.ledger,active=after.world,generation=old.ledger.generation+1)
    proposal=slots.plan(ledger,decoded[(prior.world,prior.native_sha)])
    receipt=slots.confirm(ledger,proposal,decoded[(after.world,after.native_sha)],
                    native_generation=after.native_generation,native_sha=after.native_sha,
                    donor_sha=after.donor_sha,runtime_sha=after.runtime_sha)
    return encode(Owner(SCHEMA,binding_sha,expected_sha,ledger,receipt,
                       _replace_mirror(old,after),owner_token),decoded)

@dataclass(frozen=True)
class Journal:
    current:bytes|None
    pending:bytes|None=None

def publish(journal,candidate,*,expected_sha,binding_sha,decoded,interrupt=None):
    """Simulate existing fsync/atomic-replace protocol. Never touch a filesystem."""
    require(type(journal) is Journal and journal.current is not None and digest(journal.current)==expected_sha,
            'Stale or absent current owner CAS')
    old=read(journal.current,binding_sha=binding_sha,decoded=decoded)
    new=read(candidate,binding_sha=binding_sha,decoded=decoded)
    require(new.parent_sha==expected_sha and new.ledger.generation==old.ledger.generation+1,
            'Candidate parent or generation differs')
    active,_=_inventory(new,decoded)
    if old.ledger.active==new.ledger.active:
        expected=save_candidate(journal.current,expected_sha=expected_sha,binding_sha=binding_sha,
                        decoded=decoded,after=active,owner_token=new.owner_token)
    else:
        expected=travel_candidate(journal.current,expected_sha=expected_sha,binding_sha=binding_sha,
                        decoded=decoded,after=active,owner_token=new.owner_token)
    require(expected==candidate,'Candidate is not exact reviewed model transition')
    require(interrupt in (None,'before-pending-sync','after-pending-sync','after-replace'),
            'Unknown synthetic interruption')
    if interrupt=='before-pending-sync':return Journal(journal.current),'old-current'
    if interrupt=='after-pending-sync':return Journal(journal.current,candidate),'old-current'
    if interrupt=='after-replace':return Journal(candidate),'directory-durability-uncertain'
    return Journal(candidate),'committed'

def recover(journal,*,trusted_current_shas,binding_sha,decoded):
    """Read only authoritative current; a pending candidate is never promoted.

    Caller supplies independently trusted allowed current digest(s), including
    old/new alternatives after directory-fsync uncertainty. This is not a
    trusted anti-rollback store or filesystem implementation.
    """
    require(type(journal) is Journal and journal.current is not None,'Missing current owner; do not promote pending')
    require(type(trusted_current_shas) in (tuple,list,set,frozenset) and
            all(slots._digest_text(x) for x in trusted_current_shas) and digest(journal.current) in trusted_current_shas,
            'Untrusted current owner digest; do not promote pending')
    return read(journal.current,binding_sha=binding_sha,decoded=decoded)
