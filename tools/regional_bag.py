"""Host reference for regional pockets. Native writers must authenticate exact layouts.

A local slot belongs to its campaign AND pocket. Unknown semantics are retained
only for that exact campaign, never interpreted or projected into another game.
Known shared TM semantics are move-keyed; incompatible/unique moves remain escrow.
This is not a native UI implementation.
"""
from dataclasses import dataclass
from xgba_tardis_machine_bag import _ledger, _ledger_rows, stage

PROJECT_POCKET_MAX_SHARED_STACK = 99

def partition(profile, slots):
    """slots: iterable of (verified pocket name, native item ID, quantity)."""
    shared, local, seen = {}, [], set()
    for pocket, item, count in slots:
        if not isinstance(pocket,str) or not pocket or type(item)!=int or not 0<item<65536 or type(count)!=int or not 0<count<65536 or item in seen:
            raise ValueError('Malformed or duplicate native slot')
        seen.add(item)
        rule=profile.native.get(item)
        # A verified native key pocket is progression custody. A mistaken
        # shared catalogue rule must not merge it into the worldwide bag.
        # Other pockets may legitimately carry regional machines or objects.
        if pocket in ('key', 'keys') and rule is not None and not rule.local:
            raise ValueError('Shared item rule conflicts with native key pocket')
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


def validate_case_gated_stock(pockets, case_id, reviewed_machines, *, reusable_machines=()):
    """Admission guard for explicitly reviewed, case-gated native machine rows.

    A missing or malformed local case is not evidence of acquisition or
    ownership. Never turn inconsistent decoded stock into shared escrow.
    Unreviewed native rows remain local and are not classified here.
    """
    rows = dict(pockets)
    cases = [q for i, q in rows['keys'] if i == case_id]
    if cases and cases != [1]:
        raise ValueError('Invalid native TM Case quantity or duplicate local case')
    stock = [(i, q) for i, q in rows['machines'] if i in reviewed_machines]
    if stock and cases != [1]:
        raise ValueError('Reviewed native machine stock requires locally owned TM Case')
    if any(type(q) is not int or q != 1 for i, q in stock if i in reusable_machines):
        raise ValueError('Reviewed reusable native machine quantity must remain one')


def project_pocket(before, reviewed_ids, wanted_rows, *, compact_shared=False):
    """Compute the same deterministic native projection for the two reviewed codecs.

    Existing shared slots are updated in place, newly visible shared IDs enter
    the first vacant slot in ascending native-ID order, and other rows stay
    untouched unless removing the final shared stack leaves a hole. Only the
    paused joint owner opts into compaction. Every surviving local row retains
    its exact identity, quantity and relative order. The adapters still own
    authenticated pocket geometry, encryption, CRCs and complete readback.
    """
    if type(compact_shared) is not bool:
        raise ValueError('Explicit shared pocket projection mode required')
    wanted = {}
    for item, qty in wanted_rows:
        if item not in reviewed_ids:
            raise ValueError('Unreviewed shared pocket item')
        if type(item) is not int or type(qty) is not int or not 1 <= qty <= PROJECT_POCKET_MAX_SHARED_STACK or item in wanted:
            raise ValueError('Invalid shared pocket row or quantity')
        wanted[item] = qty
    seen = set(); vacant = False
    for item, qty in before:
        if type(item) is not int or type(qty) is not int or not 0 <= item < 65536:
            raise ValueError('Invalid native pocket row')
        if not item:
            if qty:
                raise ValueError('Invalid native pocket vacancy')
            vacant = True
        elif vacant or item in seen or not 1 <= qty <= 999:
            raise ValueError('Native pocket is not a canonical compact array')
        else:
            seen.add(item)
    rows = [(i, wanted[i]) if i in reviewed_ids and i in wanted else
            (0, 0) if i in reviewed_ids else (i, q) for i, q in before]
    for i, q in sorted(wanted.items()):
        if i not in {x for x, _ in rows}:
            if (0, 0) not in rows:
                raise ValueError('Native pocket capacity')
            rows[rows.index((0, 0))] = (i, q)
    occupied = [j for j, (i, _) in enumerate(rows) if i]
    if occupied and not all(i for i, _ in rows[:max(occupied)+1]):
        if not compact_shared:
            raise ValueError('Native projection would hide local item')
        filled = [row for row in rows if row[0]]
        rows = filled + [(0, 0)] * (len(rows) - len(filled))
    if [row for row in rows if row[0] and row[0] not in reviewed_ids] != [
            row for row in before if row[0] and row[0] not in reviewed_ids]:
        raise ValueError('Native projection changed regional custody or order')
    return tuple(rows)

