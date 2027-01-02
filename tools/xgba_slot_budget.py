"""Pure seven-world physical slot-budget and visibility-receipt design.

This is not wired into resident/native staging. It consumes already-decoded,
independently authenticated physical pocket arrays; it never opens or writes
a cartridge, a native save or a live buffer. The owner transaction must
authenticate/persist the receipt before using this model for real travel.
"""
from dataclasses import asdict,dataclass
from hashlib import sha256
import json

import xgba_seven_native_bag as seven
import xgba_tardis_hns_bag as hns
import xgba_tardis_ghost_bag as gg
import xgba_tardis_rr_bag as rr
import xgba_general_fr_codec as fr
import xgba_general_ee_inventory as ee
import xgba_general_ub_od_codec as other
from regional_bag import RegionalLedger,partition,project,project_pocket
from xgba_tardis_machine_bag import _ledger,_ledger_rows

SCHEMA="xgba-slot-visibility-v1"

def require(ok,message):
    if not ok:raise ValueError(message)

def _sha(value):
    return sha256(json.dumps(value,separators=(',',':'),sort_keys=True).encode()).hexdigest()

def _digest_text(value):
    return type(value) is str and len(value)==64 and all(c in '0123456789abcdef' for c in value)

def geometry(world):
    """Derive exact pocket names/counts from existing decoded writer sources."""
    if world in ('heart-soul','ghost-grey','radical-red'):
        fields={'heart-soul':hns.FIELDS,'ghost-grey':gg.FIELDS,'radical-red':rr.FIELDS}[world]
        return tuple((name,f[1]) for name,f in fields.items())
    if world=='firered':return tuple((name,f[1]) for name,f in fr.POCKETS.items())
    if world=='emerald':return tuple((name,count) for name,_,count,_ in ee.FIELDS)
    if world=='unbound':return tuple((name,count) for name,_,count in other.ub.POCKETS)
    require(world=='odyssey','Unknown seven-world pocket geometry')
    return tuple((name,count) for name,_,_,count in other.OD_POCKET_GEOMETRY)

def routes(world):
    """Explicit reviewed native shared ID to physical pocket, not raw-ID inference."""
    if world=='heart-soul':return {i:p for i,(_,p,_) in hns.REVIEWS.items()}
    if world=='ghost-grey':return {i:'balls' for i in gg.REVIEWS}
    if world=='radical-red':return {i:p for i,(_,p,_) in rr.REVIEWS.items()}
    if world=='firered':return fr.RULE_POCKETS.copy()
    if world=='emerald':
        return {r.item_id:ee._shared_pocket(r) for r in seven.ADAPTERS[world].profile.rules if not r.local}
    if world=='unbound':return {13:'items'}
    require(world=='odyssey','Unknown seven-world shared pocket routing')
    return {i:'machines' for i in other.od.REVIEWED}

def _topology(ledger):
    require(type(ledger) is RegionalLedger and ledger.active in seven.PROFILES and
            type(ledger.generation) is int and ledger.generation>=0 and
            len(ledger.buckets)==len(seven.PROFILES) and set(dict(ledger.buckets))==set(seven.PROFILES),
            'Complete regional owner/generation required')
    require(_ledger_rows(_ledger(ledger.shared))==ledger.shared,'Noncanonical owner SKU ledger')

def _normalize(world,pockets):
    entries=tuple(pockets.items()) if isinstance(pockets,dict) else tuple(pockets)
    rows=dict(entries);shape=geometry(world)
    require(len(rows)==len(entries) and set(rows)=={n for n,_ in shape},
            'Incomplete or duplicate decoded physical pockets')
    result=[]
    for name,count in shape:
        pocket=tuple(tuple(r) for r in rows[name])
        require(len(pocket)==count,'Decoded pocket capacity differs from reviewed geometry')
        require(all(len(r)==2 and type(r[0]) is int and type(r[1]) is int and
                    (r==(0,0) or 0<r[0]<=65535 and 0<r[1]<=999) for r in pocket),
                'Malformed decoded physical pocket row')
        result.append((name,pocket))
    return tuple(result)

def _partition(world,pockets):
    profile=seven.ADAPTERS[world].profile
    mapping=routes(world)
    require(set(mapping)=={r.item_id for r in profile.rules if not r.local},'Reviewed shared routes differ')
    totals={}
    for name,rows in pockets:
        if world!='emerald':
            # Validate actual compact writer input without altering rows.
            project_pocket(rows,set(),())
        for i,q in rows:
            if not i:continue
            if i in mapping:require(mapping[i]==name,'Shared item in wrong decoded pocket')
            k=name,i;totals[k]=totals.get(k,0)+q
    if world=='firered':
        fr.validate_case_gated_stock(pockets,fr.FR_TM_CASE,{305})
    elif world=='odyssey':
        other._admit_odyssey_stock(pockets)
    return partition(profile,tuple((p,i,q) for (p,i),q in totals.items()))

def _candidate(world,before,selected):
    profile=seven.ADAPTERS[world].profile
    mapping=routes(world)
    native=tuple((profile.shared[(semantic,policy)].item_id,qty)
                 for semantic,policy,qty in selected)
    result=[]
    for name,rows in before:
        reviewed={i for i,p in mapping.items() if p==name}
        wanted=tuple((i,q) for i,q in native if mapping[i]==name)
        if not reviewed:
            out=rows
        elif world=='emerald':
            out=ee._project_slots(rows,reviewed,wanted,True)
        else:
            out=project_pocket(rows,reviewed,wanted,compact_shared=True)
        require(len(out)==len(rows),'Slot candidate changed physical geometry')
        require(tuple(r for r in out if r[0] and r[0] not in reviewed)==
                tuple(r for r in rows if r[0] and r[0] not in reviewed),
                'Slot candidate changed physical local row order or quantity')
        result.append((name,out))
    return tuple(result)

@dataclass(frozen=True)
class SlotPlan:
    world:str
    owner_generation:int
    ledger_sha:str
    before:tuple
    candidate:tuple
    visible:tuple
    escrow:tuple

def plan(ledger,pockets):
    """Select whole SKUs in canonical semantic/policy order using real pure writer capacity."""
    _topology(ledger);world=ledger.active
    before=_normalize(world,pockets)
    _,local=_partition(world,before)
    require(local==dict(ledger.buckets)[world],'Decoded local custody does not match ledger')
    visible_profile=seven._visible_profile(world,local,ledger.shared)
    compatible,_=project(ledger,visible_profile)
    allowed=set(compatible.ledger)-set(compatible.escrow)
    selected=[]
    # Invoke the *actual* pure slot writer for every tentative full SKU.
    # This accounts for EE duplicated stacks, fragmentation and old holes,
    # not merely an optimistic count of aggregated item IDs.
    candidate=_candidate(world,before,())
    for row in ledger.shared:
        if row not in allowed:continue
        try:trial=_candidate(world,before,tuple((*selected,row)))
        except ValueError as error:
            if str(error) not in ('Native pocket capacity','Native EE pocket capacity exceeded'):raise
            continue
        selected.append(row);candidate=trial
    visible=tuple(selected)
    escrow=tuple(row for row in ledger.shared if row not in visible)
    require(_partition(world,candidate)==(visible,local),'Candidate decoded custody differs')
    return SlotPlan(world,ledger.generation,_sha(asdict(ledger)),before,candidate,visible,escrow)

@dataclass(frozen=True)
class VisibilityReceipt:
    schema:str
    world:str
    owner_generation:int
    ledger_sha:str
    donor_sha:str
    runtime_sha:str
    native_generation:int
    native_sha:str
    pockets_sha:str
    visible:tuple
    escrow:tuple

def _identity(world,donor_sha,runtime_sha):
    c=seven.PROFILES[world]
    require((donor_sha,runtime_sha)==(c.donor_sha,c.runtime_sha),'Wrong reviewed source/runtime identity')

def _make_receipt(ledger,pockets,visible,escrow,native_generation,native_sha,donor_sha,runtime_sha):
    _topology(ledger);_identity(ledger.active,donor_sha,runtime_sha)
    require(type(native_generation) is int and native_generation>=0 and _digest_text(native_sha),
            'Invalid native snapshot receipt')
    a,b=_ledger(visible),_ledger(escrow)
    require(visible==_ledger_rows(a) and escrow==_ledger_rows(b) and
            not set(a)&set(b) and _ledger_rows(a|b)==ledger.shared,
            'Visibility receipt does not conserve complete canonical ledger')
    require(_partition(ledger.active,pockets)==(visible,dict(ledger.buckets)[ledger.active]),
            'Visibility receipt disagrees with decoded prior native stock/local')
    return VisibilityReceipt(SCHEMA,ledger.active,ledger.generation,_sha(asdict(ledger)),
        donor_sha,runtime_sha,native_generation,native_sha,_sha(pockets),visible,escrow)

def confirm(ledger,proposal,decoded_readback,*,native_generation,native_sha,donor_sha,runtime_sha):
    """Pure readback binding; caller must independently authenticate actual snapshot."""
    require(type(proposal) is SlotPlan and proposal==plan(ledger,proposal.before),
            'Stale or forged physical slot plan')
    actual=_normalize(ledger.active,decoded_readback)
    require(actual==proposal.candidate,'Physical slot candidate readback differs')
    return _make_receipt(ledger,actual,proposal.visible,proposal.escrow,
                         native_generation,native_sha,donor_sha,runtime_sha)

def settle(ledger,receipt,prior_decoded,after_decoded,*,prior_generation,prior_sha,
           after_generation,after_sha,donor_sha,runtime_sha):
    """Pure ordinary-save reconciliation using persisted prior visibility.

    An owner journal must independently authenticate both ordinary snapshots.
    Never re-run dynamic capacity choice after a pickup/toss changes occupancy.
    """
    _topology(ledger);_identity(ledger.active,donor_sha,runtime_sha)
    require(type(receipt) is VisibilityReceipt and receipt.schema==SCHEMA and
            receipt.world==ledger.active and receipt.owner_generation==ledger.generation and
            receipt.ledger_sha==_sha(asdict(ledger)) and
            (receipt.donor_sha,receipt.runtime_sha)==(donor_sha,runtime_sha),
            'Stale or wrong visibility receipt owner/source/version')
    require(type(prior_generation) is int and type(after_generation) is int and
            receipt.native_generation==prior_generation and receipt.native_sha==prior_sha and
            after_generation>prior_generation and _digest_text(after_sha) and after_sha!=prior_sha,
            'Stale or wrong native snapshot receipt')
    before=_normalize(ledger.active,prior_decoded)
    require(_sha(before)==receipt.pockets_sha,'Prior physical slot receipt mismatch')
    require(receipt==_make_receipt(ledger,before,receipt.visible,receipt.escrow,
                prior_generation,prior_sha,donor_sha,runtime_sha),'Invalid prior visibility receipt')
    after=_normalize(ledger.active,after_decoded)
    observed,local=_partition(ledger.active,after)
    current,hidden=_ledger(observed),_ledger(receipt.escrow)
    require(not set(current)&set(hidden),'Same-SKU acquisition overlaps prior escrow')
    buckets=dict(ledger.buckets);buckets[ledger.active]=local
    updated=RegionalLedger(_ledger_rows(current|hidden),tuple(sorted(buckets.items())),
                           ledger.active,ledger.generation+1)
    new_receipt=_make_receipt(updated,after,observed,receipt.escrow,after_generation,
                              after_sha,donor_sha,runtime_sha)
    return updated,new_receipt
