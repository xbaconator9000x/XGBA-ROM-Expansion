"""Host reference for regional pockets. Native writers must authenticate exact layouts.

A local slot belongs to its campaign AND pocket. Unknown semantics are retained
only for that exact campaign, never interpreted or projected into another game.
Known shared TM semantics are move-keyed; incompatible/unique moves remain escrow.
This is not a native UI implementation.
"""
from dataclasses import dataclass
from xgba_tardis_machine_bag import _ledger, _ledger_rows, stage

def partition(profile, slots):
    """slots: iterable of (verified pocket name, native item ID, quantity)."""
    shared, local, seen = {}, [], set()
    for pocket, item, count in slots:
        if not isinstance(pocket,str) or not pocket or type(item)!=int or not 0<item<65536 or type(count)!=int or not 0<count<65536 or item in seen:
            raise ValueError('Malformed or duplicate native slot')
        seen.add(item)
        rule=profile.native.get(item)
        if rule is None or rule.local:
            local.append((pocket,item,count))
        else:
            if rule.key in shared:raise ValueError('Ambiguous shared semantic')
            shared[rule.key]=count
    return _ledger_rows(shared),tuple(sorted(local))

@dataclass(frozen=True)
class RegionalLedger:
    shared: tuple
    buckets: tuple # exactly one row per campaign; each local row keeps pocket, raw ID, quantity
    active: str
    generation: int

def project(ledger, profile):
    if len(dict(ledger.buckets))!=len(ledger.buckets):raise ValueError('Duplicate regional bucket')
    shared=stage(profile,ledger.shared)
    local=dict(ledger.buckets).get(profile.name,())
    # Local pocket/raw IDs belong only to this exact profile. No collision with
    # the destination's shared projection, even if a foreign game reuses ID.
    decoded,validated=partition(profile,local)
    if decoded or validated!=local:raise ValueError('Invalid local regional pocket')
    if {i for i,_ in shared.native}&{i for _,i,_ in local}:raise ValueError('Native local/shared collision')
    return shared,local

def reconcile(ledger, profile, native_slots, generation):
    """An ordinary native Save, preserving unsupported canonical escrow.

    Only the active world's full native inventory is authoritative.
    All other regional buckets retain their exact prior values.
    """
    if ledger.active!=profile.name or ledger.generation!=generation:
        raise ValueError('Stale or inactive regional Save')
    visible,local=partition(profile,native_slots)
    prior,_=project(ledger,profile)
    escrow=_ledger(prior.escrow);current=_ledger(visible)
    if set(escrow)&set(current):raise ValueError('Escrow collision')
    buckets=dict(ledger.buckets);buckets[profile.name]=local
    out=RegionalLedger(_ledger_rows(current|escrow),tuple(sorted(buckets.items())),profile.name,generation+1)
    project(out,profile)
    return out

def depart(ledger, profile, native_slots, generation, next_profile):
    if ledger.active!=profile.name or ledger.generation!=generation or next_profile.name==profile.name:
        raise ValueError('Stale or invalid regional departure')
    saved=reconcile(ledger,profile,native_slots,generation)
    new=RegionalLedger(saved.shared,saved.buckets,next_profile.name,saved.generation)
    project(new,next_profile)
    return new
