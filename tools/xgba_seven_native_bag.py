"""Seven exact native bag adapters under a single immutable planning boundary.

No write to source paths, owner publication, travel, remote access, or implied
native equivalence. Later host can stage only an independently verified result.
"""
from dataclasses import dataclass,replace
from hashlib import sha256
from xgba_shared_pc_ledger import require
from xgba_seven_world_admission import PROFILES, native_read
from xgba_tardis_hns_bag import PROFILE as HNS, capture as capture_hns, rewrite as rewrite_hns
from xgba_tardis_ghost_bag import PROFILE as GG, capture as capture_gg, rewrite as rewrite_gg
from xgba_tardis_rr_bag import PROFILE as RR, capture as capture_rr, rewrite as rewrite_rr
from xgba_general_fr_codec import BAG_PROFILE as FR, read_fr, rewrite_bag as rewrite_fr
from xgba_general_ee_inventory import (BAG_PROFILE as EE, capture as capture_ee, rewrite_bag as rewrite_ee,
    FIELDS as EE_FIELDS, MAX_STACK as EE_MAX_STACK, _shared_pocket as ee_shared_pocket)
from xgba_general_ub_od_codec import BAG_PROFILES, capture as capture_other, rewrite_shared
from regional_bag import RegionalLedger,project,PROJECT_POCKET_MAX_SHARED_STACK
from xgba_tardis_machine_bag import _ledger, _ledger_rows
from xgba_tardis_fr_roster import FR_TM_CASE
from xgba_tardis_odyssey_machine import OD_TM_CASE

def digest(raw):return sha256(raw).hexdigest()

@dataclass(frozen=True)
class BagAdapter:
    profile:object
    capture:object
    rewrite:object
    generation_parameter:str="expected_save_generation"

def _fr_capture(donor,raw):
    n=read_fr(donor,raw)
    return n.shared,n.local

def _other(world):
    return BagAdapter(BAG_PROFILES[world],lambda d,f:capture_other(world,d,f),
                      lambda d,f,g,**kw:rewrite_shared(world,d,f,g,**kw))

ADAPTERS={
    "heart-soul":BagAdapter(HNS,capture_hns,rewrite_hns),
    "ghost-grey":BagAdapter(GG,capture_gg,rewrite_gg),
    "radical-red":BagAdapter(RR,capture_rr,rewrite_rr),
    "firered":BagAdapter(FR,_fr_capture,rewrite_fr),
    "emerald":BagAdapter(EE,capture_ee,rewrite_ee,"expected_generation"),
    "unbound":_other("unbound"),
    "odyssey":_other("odyssey"),
}

def capture(world,donor,runtime,raw):
    require(world in ADAPTERS and world in PROFILES,"unknown exact campaign")
    c=PROFILES[world];a=ADAPTERS[world]
    require((digest(donor),digest(runtime))==(c.donor_sha,c.runtime_sha),"unreviewed native cartridge identity")
    generation,sections,party,boxed,storage=native_read(c,donor,raw)
    shared,regional=a.capture(donor,raw)
    return generation,party,boxed,storage,shared,regional

def _write_sku_limit(world,rule):
    """Existing reviewed writers' per-SKU limits, not total free-slot capacity."""
    if world=="odyssey":
        # Exact reviewed reusable native machine quantities must be one.
        return 1
    if world=="emerald":
        # EE can split one SKU over multiple native stacks. This is an upper
        # bound only; other occupied slots may reduce its actual capacity.
        capacities={name:count for name,_,count,_ in EE_FIELDS}
        return EE_MAX_STACK*capacities[ee_shared_pocket(rule)]
    # All five remaining reviewed writers use the compact 99-stack contract.
    return PROJECT_POCKET_MAX_SHARED_STACK

def _visible_profile(world,local,shared=(),*,settled_visible=()):
    # Do not grant a TM Case, copy another world's case, alter the regional
    # progress flags, or drop the canonical TM when the native pocket is gated.
    cases={"firered":FR_TM_CASE,"odyssey":OD_TM_CASE}
    p=ADAPTERS[world].profile
    gated=world in cases and ("keys",cases[world],1) not in local
    canonical,observed=_ledger(shared),_ledger(settled_visible)
    def visible(rule):
        if rule.local:return True
        if gated and rule.semantic.startswith("tm:"):return False
        quantity=canonical.get(rule.key,0)
        # All or nothing per SKU. Do not truncate or artificially consume
        # stock just to fit a target writer. On reconciliation only, an
        # independently captured prior *already visible* native quantity is
        # not a new projection and may exceed that writer's own write limit.
        return quantity<=_write_sku_limit(world,rule) or observed.get(rule.key)==quantity
    return replace(p,rules=tuple(r for r in p.rules if visible(r)))

def _topology(ledger,world):
    require(type(ledger) is RegionalLedger and ledger.active==world and
            type(ledger.generation) is int and ledger.generation>=0 and
            len(ledger.buckets)==len(PROFILES) and set(dict(ledger.buckets))==set(PROFILES),
            "wrong complete regional owner topology")

def stage(world,donor,runtime,raw,ledger,*,expected_sha,expected_generation):
    """Return a local candidate and its explicit visible/escrow split."""
    _topology(ledger,world)
    a=ADAPTERS.get(world);require(a is not None,"unknown exact campaign")
    before=capture(world,donor,runtime,raw)
    require(before[0]==expected_generation and digest(raw)==expected_sha,"stale full native bank")
    p=_visible_profile(world,before[-1],ledger.shared);visible,local=project(ledger,p)
    require(local==before[-1],"exact destination local pockets differ")
    selected=tuple(x for x in visible.ledger if x not in visible.escrow)
    # Pass only native-visible semantics, while retaining the complete owner
    # ledger unchanged. The profile-specific codec still refuses illegal bags.
    native_only=replace(ledger,shared=selected)
    result=a.rewrite(donor,raw,native_only,expected_sha=expected_sha,**{a.generation_parameter:expected_generation},compact_shared=True)
    after=capture(world,donor,runtime,result)
    require(after[:4]==before[:4] and after[4:]==(selected,local),"bag projection touched party/PC/bank or regional custody")
    return result,selected,visible.escrow

def _reconcile(ledger,profile,observed,local):
    prior,_=project(ledger,profile)
    escrow,current=_ledger(prior.escrow),_ledger(observed)
    require(not set(escrow)&set(current),"active bag/escrow ambiguity")
    buckets={**dict(ledger.buckets),ledger.active:local}
    return RegionalLedger(_ledger_rows(current|escrow),tuple(sorted(buckets.items())),ledger.active,ledger.generation+1)

def after_native_save(ledger,donor,runtime,prior_raw,new_raw,*,expected_generation,expected_sha):
    """Update the active bag only when a newer complete native bank is observed.

    Ordinary native local item gains/losses belong only to that exact world.
    Evidence of an actual ordinary save remains the native host's duty.
    """
    require(type(ledger) is RegionalLedger and ledger.active in ADAPTERS and ledger.generation==expected_generation
            and digest(prior_raw)==expected_sha,"stale active bag checkpoint")
    w=ledger.active;_topology(ledger,w)
    before=capture(w,donor,runtime,prior_raw); after=capture(w,donor,runtime,new_raw)
    require(after[0]>before[0],"newer complete native Save required")
    p=_visible_profile(w,before[-1],ledger.shared,settled_visible=before[4]);visible,local=project(ledger,p)
    require(before[4:]==(tuple(x for x in visible.ledger if x not in visible.escrow),local),"prior native projection differs")
    return _reconcile(ledger,p,after[4],after[5])
