"""Canonical PC window reference for reviewed H&S/EE native records.

Host-side only: 70 boxes, five native 14-box pages. A projected page is a
snapshot, not an additional owner. Reconciliation accepts exactly the owned
identities in the active page plus party; all other pages stay in the sidecar.
No capture/release/unknown species or native menu hooking is implied.
"""
from dataclasses import dataclass
from xgba_tardis_fr_roster import fr_eligible,project_fr_mon,restore_fr_mon,fr_id
from xgba_tardis_ub_shared import ub_eligible,project_ub_mon,restore_ub_mon,ub_id,UB_BOX_SLOTS
from xgba_tardis_odyssey_shared import eligible as od_eligible,project_mon as od_project,restore_mon as od_restore,monid as od_id
from xgba_tardis_hoenn_roster import Roster, validate_mon,validate_roster,project_ee,restore_johto_origins,met_location,HNS_NEW_BARK_MET
SLOTS=2100;WINDOW=420;EMPTY=bytes(80)
@dataclass(frozen=True)
class PC:
    party:tuple
    slots:tuple
    active:str
    generation:int

def validate(pc):
    if pc.active not in ('hns','ee','fr','ub','od') or type(pc.generation)!=int or pc.generation<1 or not 0<=len(pc.party)<=6 or len(pc.slots)!=SLOTS or (not pc.party and (pc.active not in ('hns','fr','ub','ee','od') or any(x!=EMPTY for x in pc.slots))):
        raise ValueError('Bad canonical PC shape')
    ids=[]
    for m in pc.party:
        if met_location(m)!=HNS_NEW_BARK_MET:raise ValueError('Unsupported canonical origin')
        ids.append(validate_mon(m))
    for m in pc.slots:
        if m!=EMPTY:
            if met_location(m)!=HNS_NEW_BARK_MET:raise ValueError('Unsupported canonical origin')
            ids.append(validate_mon(m,True))
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate canonical ownership')
    return frozenset(ids)

def from_native(roster):
    validate_roster(roster)
    pc=PC(roster.party,roster.boxes+(EMPTY,)*(SLOTS-WINDOW),'hns',1)
    validate(pc);return pc

@dataclass(frozen=True)
class Page:
    owner:PC
    number:int
    native:Roster

def page(pc,number):
    validate(pc)
    if type(number)!=int or not 0<=number<SLOTS//WINDOW:raise ValueError('Invalid page')
    r=Roster(pc.party,pc.slots[number*WINDOW:(number+1)*WINDOW])
    if pc.active=='ee':r=project_ee(r)
    if pc.active=='fr':
        r=Roster(tuple(project_fr_mon(m) for m in r.party if fr_eligible(m)),tuple(project_fr_mon(m) if m!=EMPTY and fr_eligible(m) else EMPTY for m in r.boxes))
        if pc.party and not r.party:raise ValueError('No compatible FireRed party member; transfer refused without losing ownership')
    if pc.active=='ub':
        r=Roster(tuple(project_ub_mon(m) for m in r.party if ub_eligible(m)),tuple(project_ub_mon(m) if i<UB_BOX_SLOTS and m!=EMPTY and ub_eligible(m) else EMPTY for i,m in enumerate(r.boxes)))
        if pc.party and not r.party:raise ValueError('No compatible Unbound party; transfer refused without losing ownership')
    if pc.active=='od':
        r=Roster(tuple(od_project(m) for m in r.party if od_eligible(m)),tuple(od_project(m) if m!=EMPTY and od_eligible(m) else EMPTY for m in r.boxes))
        if pc.party and not r.party:raise ValueError('No compatible Odyssey party; transfer refused')
    return Page(pc,number,r)

def reconcile(pc,projection,actual,*,next_campaign=None):
    if projection.owner!=pc or projection!=page(pc,projection.number):raise ValueError('Stale or altered PC projection')
    if next_campaign is None:next_campaign=pc.active
    if next_campaign not in ('hns','ee','fr','ub','od'):raise ValueError('Unsupported native adapter')
    if pc.active not in ('fr','ub','od'):validate_roster(actual)
    offset=projection.number*WINDOW;old=Roster(pc.party,pc.slots[offset:offset+WINDOW])
    if pc.active=='ee':new=restore_johto_origins(old,actual)
    elif pc.active=='fr':
        source={validate_mon(m,len(m)==80):m for m in (*old.party,*old.boxes) if m!=EMPTY and fr_eligible(m)}
        actual_ids=[fr_id(m) for m in (*actual.party,*actual.boxes) if m!=EMPTY]
        if len(actual_ids)!=len(set(actual_ids)) or set(actual_ids)!=set(source):raise ValueError('FR native ownership differs')
        party=[restore_fr_mon(source[fr_id(m)],m) for m in actual.party]
        for index,record in enumerate(old.party):
            if not fr_eligible(record):party.insert(min(index,len(party)),record)
        boxes=[restore_fr_mon(source[fr_id(m)],m) if m!=EMPTY else EMPTY for m in actual.boxes]
        for i,record in enumerate(old.boxes):
            if record!=EMPTY and not fr_eligible(record):
                if boxes[i]!=EMPTY:raise ValueError('FR native deposit conflicts with escrowed canonical slot')
                boxes[i]=record
        new=Roster(tuple(party),tuple(boxes));validate_roster(new)
    elif pc.active=='ub':
        source={validate_mon(m,len(m)==80):m for i,m in enumerate((*old.party,*old.boxes)) if m!=EMPTY and ub_eligible(m) and (i<len(old.party) or i-len(old.party)<UB_BOX_SLOTS)}
        ids=[ub_id(m) for m in (*actual.party,*actual.boxes) if m!=EMPTY]
        if len(ids)!=len(set(ids)) or set(ids)!=set(source):raise ValueError('Unbound native ownership differs')
        party=[restore_ub_mon(source[ub_id(m)],m) for m in actual.party]
        for index,record in enumerate(old.party):
            if not ub_eligible(record):party.insert(min(index,len(party)),record)
        boxes=[restore_ub_mon(source[ub_id(m)],m) if m!=EMPTY else EMPTY for m in actual.boxes]
        for i,record in enumerate(old.boxes):
            if record!=EMPTY and (i>=UB_BOX_SLOTS or not ub_eligible(record)):
                if boxes[i]!=EMPTY:raise ValueError('UB native deposit conflicts with escrowed canonical slot')
                boxes[i]=record
        new=Roster(tuple(party),tuple(boxes));validate_roster(new)
    elif pc.active=='od':
        source={validate_mon(m,len(m)==80):m for m in (*old.party,*old.boxes) if m!=EMPTY and od_eligible(m)}
        ids=[od_id(m) for m in (*actual.party,*actual.boxes) if m!=EMPTY]
        if len(ids)!=len(set(ids)) or set(ids)!=set(source):raise ValueError('Odyssey native canonical ownership differs')
        party=[od_restore(source[od_id(m)],m) for m in actual.party]
        for i,m in enumerate(old.party):
            if not od_eligible(m):party.insert(min(i,len(party)),m)
        boxes=[od_restore(source[od_id(m)],m) if m!=EMPTY else EMPTY for m in actual.boxes]
        for i,m in enumerate(old.boxes):
            if m!=EMPTY and not od_eligible(m):
                if boxes[i]!=EMPTY:raise ValueError('Odyssey native deposit conflicts with canonical escrow')
                boxes[i]=m
        new=Roster(tuple(party),tuple(boxes));validate_roster(new)
    else:new=actual
    # Only exact identity-preserving changes are allowed at this first stage.
    # No implicit release on missing native data, no synthetic acquisition.
    def ids(roster):return {validate_mon(m,len(m)==80) for m in (*roster.party,*roster.boxes) if m!=EMPTY}
    if ids(old)!=ids(new):raise ValueError('Native ownership differs')
    updated=PC(new.party,pc.slots[:offset]+new.boxes+pc.slots[offset+WINDOW:],next_campaign,pc.generation+1)
    if validate(updated)!=validate(pc):raise ValueError('Global ownership conservation failed')
    return updated
