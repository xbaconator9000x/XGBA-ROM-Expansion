"""Opt-in unified regional bag + shared PC/party transaction, exact reviewed pair.

Builds on the existing full native bag snapshot guard and R77 canonical PC
ledger. Neither ledger is published until both native peers have read back the
one combined Flash and all live bytes. No topology/common C host changes.
"""
from dataclasses import dataclass,asdict
from xgba_shared_pc_ledger import ledger_doc,load_ledger,stage,initialize,read,validate_ledger,require,digest
from xgba_shared_pc_live import Aliases,Change,ExternalDelta,combine,paired_plan,commit
from xgba_tardis_pair_bag_live import live_read,plan as bag_plan,region,LivePlan as BagLivePlan,HEADER,RR_ROWLET_ONLY_ROM,RR_HELD_RESIDENT_ROM
from regional_bag import RegionalLedger,project
from xgba_shared_pc_rr_ghost import RR,GG
from xgba_rr_boxed_save_guard import require_boxed_departure

GUARDED={RR:'26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140',GG:'3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4'}
SCHEMA='xgba-joint-pc-bag-v1'
TRAINER_SCHEMA='xgba-joint-pc-bag-v2'
from xgba_trainer_identity import Trainer, verify_same, verify_live, verify_binding_ots, _read as trainer_snapshot
@dataclass(frozen=True)
class Joint:
    pc:object
    bag:RegionalLedger
    trainer:Trainer|None=None

    def validate(self,bindings):
        validate_ledger(self.pc,bindings)
        if self.trainer is not None:
            require(isinstance(self.trainer,Trainer),'invalid campaign trainer')
            verify_binding_ots(bindings)
        require(type(self.bag.generation)is int and self.pc.active==self.bag.active and self.pc.generation==self.bag.generation,'shared PC/bag owner or generation differs')
        require(set(w.world for w in self.pc.worlds)==set(k for k,_ in self.bag.buckets) and len(self.pc.worlds)==len(self.bag.buckets),'shared PC/bag topology differs')
        for world,_ in self.bag.buckets:project(self.bag,region(world).PROFILE)
        return self


def seed(active,snapshots,bindings,roms,generation=0,*,trainer=None):
    if trainer is not None:
        verify_same(trainer,*(trainer_snapshot(x.profile.world,x.flash) for x in snapshots))
    pc=initialize(active,snapshots,bindings,generation);local={};shared=None
    for snap in snapshots:
        w=snap.profile.world;visible,bucket=region(w).capture(roms[w],snap.flash);local[w]=bucket
        if w==active:shared=visible
    require(shared is not None,'missing active bag seed')
    return Joint(pc,RegionalLedger(shared,tuple(sorted(local.items())),active,generation),trainer).validate(bindings)


def encode(state,bindings):
    state.validate(bindings);doc={'schema':SCHEMA,'pc':ledger_doc(state.pc,bindings),'bag':asdict(state.bag)}
    if state.trainer is not None:doc.update(schema=TRAINER_SCHEMA,trainer=state.trainer.doc())
    return doc

def decode(doc,bindings,*,expected_trainer=None):
    require(isinstance(doc,dict) and ((set(doc)=={'schema','pc','bag'} and doc['schema']==SCHEMA) or (set(doc)=={'schema','pc','bag','trainer'} and doc['schema']==TRAINER_SCHEMA)),'unsupported joint schema')
    trainer=Trainer.from_doc(doc['trainer']) if doc['schema']==TRAINER_SCHEMA else None
    if expected_trainer is not None:require(trainer==expected_trainer,'campaign trainer ledger missing or changed')
    b=doc['bag'];require(isinstance(b,dict) and set(b)=={'shared','buckets','active','generation'},'bad regional bag document')
    bag=RegionalLedger(tuple(tuple(x) for x in b['shared']),tuple((k,tuple(tuple(x) for x in v)) for k,v in b['buckets']),b['active'],b['generation'])
    return Joint(load_ledger(doc['pc'],bindings),bag,trainer).validate(bindings)

@dataclass(frozen=True)
class JointPlan:
    transfer:object
    candidate:Joint
    source_snapshot_sha:str
    destination_snapshot_sha:str
    def native_packets(self):
        a,b=self.transfer.source,self.transfer.destination
        def packet(p,s):return BagLivePlan(p.world,p.flash_before,p.flash_after,s,tuple((c.address,c.before,c.after) for c in p.changes)).encode()
        return packet(a,self.source_snapshot_sha),packet(b,self.destination_snapshot_sha)


def stage_joint(state,source,destination,bindings,roms,source_snapshot,destination_snapshot,source_pc,destination_pc,*,generation,portal=False,allow_rr_held=False):
    state.validate(bindings);sw=source.profile.world;dw=destination.profile.world
    require((sw,dw) in ((GG,RR),(RR,GG)) and state.pc.active==sw and state.pc.generation==generation,'stale or unsupported joint route')
    a,_,_,_,_,_=live_read(sw,roms[sw],source.flash,source_snapshot,portal=portal,allow_rr_held=allow_rr_held)
    b,tg,sects,_,_,_=live_read(dw,roms[dw],destination.flash,destination_snapshot,portal=portal,allow_rr_held=allow_rr_held)
    if state.trainer is not None:
        verify_live(state.trainer,sw,source.flash,a.ram,a.sb2)
        verify_live(state.trainer,dw,destination.flash,b.ram,b.sb2)
    def mounted(world,sha):return sha==GUARDED[world] or (world==RR and (sha==RR_ROWLET_ONLY_ROM or (allow_rr_held and sha==RR_HELD_RESIDENT_ROM)))
    if allow_rr_held:require(state.trainer is not None and (a if sw==RR else b).mounted_rom==RR_HELD_RESIDENT_ROM,'held joint requires exact native effect candidate')
    require(mounted(sw,a.mounted_rom) and mounted(dw,b.mounted_rom),'wrong exact bound PC/bag cartridge')
    for w,snap,live in ((sw,source,a),(dw,destination,b)):
        if w==RR:require_boxed_departure(roms[w],snap.flash,live=live.ram)
    pc=stage(state.pc,source,destination,bindings,generation,roms)
    p=paired_plan(pc,roms,Aliases(a.sb1,source_pc),Aliases(b.sb1,destination_pc),a.ram,b.ram)
    src_adapter,dst_adapter=region(sw),region(dw)
    candidate_bag=src_adapter.stage_depart(roms[sw],source.flash,state.bag,generation,dst_adapter.PROFILE)
    only,bag=bag_plan(dw,roms[dw],destination.flash,candidate_bag,destination_snapshot,expected_sha=digest(destination.flash),expected_save_generation=tg,portal=portal,allow_rr_held=allow_rr_held)
    final=dst_adapter.rewrite(roms[dw],pc.destination_after,candidate_bag,expected_sha=digest(pc.destination_after),expected_save_generation=tg)
    # The only changed non-PC bytes must come from the independently validated
    # bag-only rewrite, plus the active Ghost section1 CRC (both plans share it).
    allowed={i for i,(x,y) in enumerate(zip(destination.flash,only)) if x!=y}
    if dw==GG:allowed.update((sects[1]+0xff6,sects[1]+0xff7))
    require(dst_adapter.slots(roms[dw],only)[3]==dst_adapter.slots(roms[dw],final)[3],'joint bag semantic mismatch')
    require(src_adapter.slots(roms[sw],source.flash)[3]==src_adapter.slots(roms[sw],pc.source_after)[3],'source PC altered bag contents')
    merged=combine(p,roms,bindings,destination_delta=ExternalDelta(final,frozenset(allowed),tuple(Change(*x) for x in bag.changes)))
    if state.trainer is not None:
        verify_same(state.trainer,trainer_snapshot(sw,merged.pair.source_after),trainer_snapshot(dw,merged.pair.destination_after))
    joint=Joint(merged.pair.ledger,candidate_bag,state.trainer).validate(bindings)
    return JointPlan(merged,joint,a.sha,b.sha)


def commit_joint(plan,source,destination,publish):
    require(plan.transfer.pair.ledger==plan.candidate.pc,'joint publication candidate differs from PC candidate')
    commit(plan.transfer,source,destination,lambda pc:publish(plan.candidate))
    return plan.candidate


def export_joint_candidate(directory,plan,bindings):
    """Write one private candidate bundle with both native packets and one ledger.

    The host verifies this staged manifest and performs one durable joint
    publication; this function never changes or overwrites an active ledger.
    """
    import json,os
    from pathlib import Path
    pair=plan.transfer.pair;require(pair.ledger==plan.candidate.pc,'joint candidate PC mismatch');plan.candidate.validate(bindings)
    p=Path(directory);p.mkdir(mode=0o700,exist_ok=False)
    source_packet,dest_packet=plan.native_packets()
    values={'source.sav':pair.source_after,'destination.sav':pair.destination_after,'source.plan':source_packet,'destination.plan':dest_packet,
            'joint-ledger.json':(json.dumps(encode(plan.candidate,bindings),sort_keys=True,separators=(',',':'))+'\n').encode()}
    manifest={'schema':'xgba-joint-pc-bag-candidate-v1','source':pair.source_before.profile.world,'target':pair.destination_before.profile.world,'generation':plan.candidate.pc.generation,'files':{k:digest(v) for k,v in values.items()}}
    values['manifest.json']=(json.dumps(manifest,sort_keys=True,separators=(',',':'))+'\n').encode()
    for name,content in values.items():
        with os.fdopen(os.open(p/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f:f.write(content);f.flush();os.fsync(f.fileno())
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return manifest
