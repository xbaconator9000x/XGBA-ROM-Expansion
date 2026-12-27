"""R99 private chained canonical TM acceptance, ordinary native sessions.

Original exact user-owned donor bytes and pre-existing private diagnostic
fixtures are inputs; the only output is source-safe JSON proof.
"""
from pathlib import Path
import argparse,json
from xgba_shared_tm_transaction import *
from xgba_shared_tm_transaction import _project_row
from xgba_rr_held_xp_battle import NativeSession,BOOT as RR_BOOT
from xgba_tm_acquired_policy_accept import SELECT as RR_SELECT,LEARN as RR_LEARN,SAVE as RR_SAVE
from xgba_tm_acquired_reverse_accept import BOOT as EE_BOOT,SELECT as EE_SELECT,LEARN as EE_LEARN,SAVE as EE_SAVE
from xgba_item_compatibility import HNS_ID,FR_ID

RR_FIXTURE='e457805783538c367533fec1964b7a8bd12fb147455e439e8ca63cef18d64e4c'
EE_FIXTURE='d8bbdb632f5f37b3678d065ec7f5e07501cd9cce199e6e0e34ba5250e17e7112'

def refused(call):
    try:call()
    except ValueError:return True
    raise AssertionError('invalid transition accepted')

def accept(core,rrrom,eerom,rr_seed,ee_seed):
    require(digest(rr_seed)==RR_FIXTURE and digest(ee_seed)==EE_FIXTURE,'unreviewed exact private fixture')
    # Clear the diagnostic machine voucher from the incoming checkpoints.
    # Existing RR regional TM Case remains; no automatic acquisition.
    rf=_project_row(RR_ID,rrrom,rr_seed,())
    ef=_project_row(EE_ID,eerom,ee_seed,())
    state=Ownership(20,tuple(sorted((lot(EE_ID,616,2),lot(RR_ID,323,1),lot(FR_ID,323,1),lot(HNS_ID,632,1)))))
    proof=[]
    for target,rom,base,boot,sel,learn,save,choice in (
        (EE_ID,eerom,ef,EE_BOOT,EE_SELECT,EE_LEARN,EE_SAVE,None),
        (RR_ID,rrrom,rf,RR_BOOT,RR_SELECT,RR_LEARN,RR_SAVE,(EE_ID,616))):
        require(refused(lambda:prepare(state,target,rom,rr_seed if target==RR_ID else ee_seed)),'unregistered projection accepted')
        plan,staged=prepare(state,target,rom,base,explicit=choice)
        n=NativeSession(core,rom,staged)
        try:
            n.drive(boot);n.drive(sel+' '+learn)
            applied=apply_live(state,plan,rom,staged,n,completed=True)
            n.drive(save);saved=n.flash()
        finally:n.close()
        cold=NativeSession(core,rom,saved)
        try:
            cold.drive(boot);obs=observe_cold(target,rom,saved,cold)
        finally:cold.close()
        require(refused(lambda:commit(state,plan,rom,staged,applied,saved,replace(obs,save_sha=ROOT_HASH))),'forged cold witness accepted')
        require(refused(lambda:commit(state,replace(plan,base_sha=ROOT_HASH),rom,staged,applied,saved,obs)),'forged base accepted')
        nxt=commit(state,plan,rom,staged,applied,saved,obs)
        require(refused(lambda:commit(nxt,plan,rom,staged,applied,saved,obs)),'replayed plan accepted')
        require(ownership_from_document(json.loads(json.dumps(ownership_document(nxt))))==nxt,'serialized state differs')
        proof.append(dict(target=target,selected=plan.selected,plan_sha=seal(plan),staged_sha=digest(staged),
            state_before=asdict(state),state_after=asdict(nxt),cold=asdict(obs),replay_refused=True,
            unregistered_projection_refused=True,forged_cold_refused=True,forged_base_refused=True))
        state=nxt
        if target==EE_ID:ee_saved=saved
    revisit,staged=prepare(state,EE_ID,eerom,ee_saved)
    require(staged==ee_saved and revisit.selected==(RR_ID,323),'cached destination view was re-acquired')
    require(refused(lambda:prepare(state,EE_ID,eerom,ef)),'stale cached destination baseline accepted')
    require([x.quantity for x in state.lots if x.key==(RR_ID,323)]==[1],'reusable canonical lot changed')
    require([x.quantity for x in state.lots if x.key==(EE_ID,616)]==[1],'wrong consumable lot')
    require([x.quantity for x in state.lots if x.key==(FR_ID,323)]==[1],'equal-slot foreign lot changed')
    require([x.quantity for x in state.lots if x.key==(HNS_ID,632)]==[1],'unsupported Roost escrow changed')
    return dict(schema='xgba-shared-tm-transaction-r99',proof=proof,revisit_same_physical_row=True,
        stale_prior_refused=True,final_state=asdict(state),native_sessions_separate=True,
        resident_tardis_travel=False,fixture_entitlements=True,regional_keys_compared=True)

def cancel_accept(core,rom,rr_seed):
    require(digest(rr_seed)==RR_FIXTURE,'unreviewed RR private fixture')
    base=_project_row(RR_ID,rom,rr_seed,())
    state=Ownership(30,(lot(EE_ID,616,2),));p,staged=prepare(state,RR_ID,rom,base)
    require(p.selected==(EE_ID,616),'consumable-only default mismatch')
    n=NativeSession(core,rom,staged)
    try:
        n.drive(RR_BOOT);n.drive(RR_SELECT+' b8 -100 b8 -180')
        a=apply_live(state,p,rom,staged,n,completed=False);saved=n.flash()
        require(saved==staged,'native cancellation modified Flash')
    finally:n.close()
    cold=NativeSession(core,rom,saved)
    try:
        cold.drive(RR_BOOT);obs=observe_cold(RR_ID,rom,saved,cold)
    finally:cold.close()
    after=commit(state,p,rom,staged,a,saved,obs)
    require(after.lots==state.lots and after.generation==31 and after.views[0].row==((323,1),),'cancel charged canonical entitlement')
    return dict(selected=p.selected,canonical_before=asdict(state),canonical_after=asdict(after),native_cancel_unchanged=True,cold=asdict(obs))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('core','rr_rom','ee_rom','rr_fixture','ee_fixture'):p.add_argument(name,type=Path)
    a=p.parse_args();rrrom=a.rr_rom.read_bytes();eerom=a.ee_rom.read_bytes();rr_seed=a.rr_fixture.read_bytes()
    data=accept(a.core,rrrom,eerom,rr_seed,a.ee_fixture.read_bytes())
    data['cancel']=cancel_accept(a.core,rrrom,rr_seed)
    print(json.dumps(data,indent=2))
