"""R131 scoped trainer provenance for independently seeded RR -> H&S.

The existing R130 owner is a heterogeneous test fixture, not a sealed
same-player campaign. A reviewed empty H&S first visit may be provisioned
from its actual RR player's full native identity. Progressed Ghost remains
incompatible; never relabel its original OT or its player save. This module
creates a private candidate only, not an active canonical owner.
"""
from xgba_trainer_identity import capture, first_visit, verify_same, same_owner, verify_binding_ots, verify_live
from xgba_resident_hns_dormant import HNS
from xgba_shared_pc_rr_ghost import RR,GG
from xgba_three_resident_prepared import SAVE,SCHEMA
from xgba_shared_pc_ledger import digest,require,read
from xgba_tardis_hns_bag import capture as bag_capture

OWNER='a7a81882d11eafcd6a311a51009a814c0457a9d0b1024541b6ffb28d68d2147b'
def provision(owner,bindings):
    s,fl,sha,bag=owner.recover_joint()
    require(sha==OWNER and s.active==RR and s.generation==16 and owner._schema()==SCHEMA
            and digest(fl[HNS])==SAVE,'exact prepared dormant R130 required')
    r,g,h=(capture(w,owner.carts[w].original,fl[w]) for w in (RR,GG,HNS))
    require(r.player!=g.player and r.player!=h.player,'unexpected independent fixture trainer identity')
    verify_binding_ots(bindings)
    own=tuple(e.identity for e in s.entries if same_owner(r.player,e.canonical))
    foreign=tuple(e.identity for e in s.entries if not same_owner(r.player,e.canonical))
    require(own==('16c5ee1caeb583ce',) and foreign==('e9b1efe2169d8aa7',),'exact genuine own and foreign provenance differs')
    # Real ordinary pre-starter save, no prior Pokémon owners; only active
    # section-zero name/gender/full TID/SID and its checksum may change.
    seeded=first_visit(r.player,RR,owner.carts[RR].original,fl[RR],HNS,owner.carts[HNS].original,fl[HNS])
    h2=capture(HNS,owner.carts[HNS].original,seeded)
    verify_same(r.player,h2)
    require(h2.generation==h.generation and h2.party==h.party and h2.boxes==h.boxes
            and h2.storage==h.storage and bag_capture(owner.carts[HNS].original,seeded)==bag_capture(owner.carts[HNS].original,fl[HNS]),
            'first visit changed regional or Pokémon custody')
    require(owner.recover_joint()==(s,fl,sha,bag),'provisioning changed existing owner')
    return seeded,{'sealed_trainer':r.player.doc(),'own':own,'foreign':foreign,
                   'incompatible_progressed_world':GG,'seed_sha':digest(seeded),'owner_unchanged':True}

# Explicit one-trip private owner, not the normal three-world coordinator.
from xgba_three_resident_prepared import PreparedDormantOwner,LOCAL,flash,SNAP_PINS,verify_oam
from xgba_resident_pc_coordinator import binding_pin,check_snapshot
from xgba_rr_shared_pc_named import NAME_OFFSET,NAME_BYTES,box_name
from xgba_shared_pc_ledger import observe
from xgba_paged_pc import make,stage_native,commit_page,project,Cache
from xgba_shared_pc_hns_fr import hns_aliases
from xgba_shared_pc_live import plan,compose,apply_bytes
from xgba_tardis_hns_bag import live_aliases,live_plan,PROFILE,RAM,IWRAM,FLASH
from xgba_tardis_pair_bag_live import region
from regional_bag import project as bag_project
from xgba_tardis_machine_bag import _ledger,_ledger_rows
from dataclasses import replace
import struct

SEED='a3d94255df2639cc75e52dc006c4182883d0c5fd9bf8b825b25154ff87bfe1ba'
SCOPED='xgba-resident-three-mirror-v5-rr-hns-sealed-one-trip'
GG_FLASH='976b5c17d8a46417c2062282fa1c725996283c41ed7a5c2568fbbc5be2c8f8bf'

class ScopedOwner(PreparedDormantOwner):
    def __init__(self,path,bindings,carts,trainer):
        require(binding_pin(bindings)=='da9ab6569f7432ebe09bced0f2e9890a9149c3b452b0c1de03fb431413cf6127'
                and trainer.name==bytes.fromhex('bbd5') and trainer.gender==0 and trainer.ot_id==0xce83b5ae,
                'exact scoped native registry and original RR trainer required')
        super().__init__(path,bindings,carts)
        self.trainer=trainer
        self.identity['sealed_player']=trainer.doc()
        self.identity['isolated_world']=GG
        self.identity['hns_dormant_seed']=SEED
        verify_binding_ots(bindings)
    def _schema(self):return SCOPED
    def view(self,world):raise ValueError('scoped diagnostic has no general selector API')
    def _stage(self,*args,**kw):raise ValueError('scoped diagnostic has no general route API')
    def _validate(self,s,fl):
        require(set(fl)==set(self.carts)=={c.world for c in s.caches} and s.active in (RR,HNS)
                and digest(fl[GG])==GG_FLASH,'isolated progressed Ghost mirror differs')
        for w,p in self.profiles.items():
            c=self.carts[w];raw=fl[w];cached=s.cache(w)
            require(digest(raw)==cached.flash_sha and cached.capacity==p.native.slots,'native mirror differs')
            n=read(p.native,c.original,raw)
            if w in (RR,HNS):verify_same(self.trainer,capture(w,c.original,raw))
            require(n.generation==cached.native_generation and observe(n,self.bindings,cached.observed)==cached.observed,'native mirror ownership differs')
            if w!=HNS:require(n.storage[NAME_OFFSET:NAME_OFFSET+NAME_BYTES]==box_name(cached.page),'paired native box name differs')
            if w==HNS and s.active==RR:self._validate_dormant_hns(n,raw,s)
        active=s.cache(s.active)
        require(active.epoch==s.generation and active.observed==project(s,self.profiles[s.active].native,active.page,self.bindings).native,'active scoped projection differs')
        if s.active==RR:
            c=self.carts[RR];check_snapshot(s,self.bindings,self.profiles[RR],c.original,c.selector,fl[RR])
    def _validate_dormant_hns(self,n,raw,s):
        require(digest(raw)==SEED and not n.party and not n.boxed,'first-visit H&S mirror differs')
    def _validate_bag(self,s,fl,bag):
        require(bag.active==s.active and bag.generation==s.generation and bag.shared==_ledger_rows(_ledger(bag.shared))
                and tuple(w for w,_ in bag.buckets)==tuple(sorted(self.carts)),'scoped bag geometry differs')
        for w,c in self.carts.items():
            a=PROFILE if w==HNS else region(w).PROFILE
            projection,local=bag_project(bag,a)
            visible,observed=(bag_capture if w==HNS else region(w).capture)(c.original,fl[w])
            require(observed==local and (w!=s.active or visible==tuple(x for x in projection.ledger if x not in projection.escrow)),'scoped native bag custody differs')
    def register(self,old,seed):
        require(type(old)==PreparedDormantOwner and old.path==self.path and all(old.carts[w]==self.carts[w] for w in self.carts),'same private prepared owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==OWNER and digest(seed)==SEED and s.active==RR and s.generation==16,'exact R130 and first visit required')
            out=make(RR,s.generation,s.boxes,s.entries,self.bindings,tuple(replace(x,flash_sha=SEED) if x.world==HNS else x for x in s.caches))
            return self._write_locked(out,{**fl,HNS:seed},bag)
    def prepare(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==RR and s.generation==16 and digest(fl[HNS])==SEED and
                digest(raw['rr-request'])==SNAP_PINS['rr-request'] and
                raw['gg-frozen']==raw['gg-before'] and digest(raw['gg-frozen'])==SNAP_PINS['gg-before'] and
                raw['hns-frozen']==raw['hns-boarded'] and all(flash(raw[k])==fl[w] for k,w in
                (('rr-request',RR),('gg-frozen',GG),('hns-frozen',HNS))),'scoped actual frozen peers differ')
        c=self.carts[HNS];snap=raw['hns-frozen']
        require(verify_oam(c.selector,*oam['hns-cold'])==4 and verify_oam(c.selector,*oam['hns-boarded'])==1,'prepared short anchor differs')
        sb,sb2,pc,_=live_aliases(c.original,c.selector,fl[HNS],snap,prepared_boarded=True)
        verify_live(self.trainer,HNS,fl[HNS],snap[:RAM],sb2)
        r=self.carts[RR];rs=raw['rr-request']
        verify_live(self.trainer,RR,fl[RR],rs[:RAM],struct.unpack_from('<I',rs,RAM+0x500c)[0])
        p=self.profiles[HNS].native;before=read(p,c.original,fl[HNS])
        provisional=make(HNS,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=stage_native(provisional,p,0,self.bindings,c.original,before)
        after=read(p,c.original,prepared.staged)
        out=commit_page(provisional,p,prepared,self.bindings,c.original,before,after)
        bag_next=region(RR).stage_depart(r.original,fl[RR],bag,s.generation,PROFILE)
        bag_after,bd=live_plan(c.original,c.selector,before.flash,snap,bag_next,prepared_boarded=True)
        require(bag_after==before.flash and not bd and bag_capture(c.original,after.flash)==((),LOCAL),'unexpected bag projection')
        d=compose(plan(before,after,hns_aliases(sb,pc),snap[:RAM]),bd);ew=apply_bytes(d,snap[:RAM])
        candidate=ew+snap[RAM:RAM+IWRAM]+after.flash+snap[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==snap[:RAM],'prepared rollback differs')
        live_aliases(c.original,c.selector,after.flash,candidate,prepared_boarded=True)
        verify_live(self.trainer,HNS,after.flash,candidate[:RAM],sb2)
        require(out.entries==s.entries and same_owner(self.trainer,after.party[0]) and not same_owner(self.trainer,after.boxed[0][1]),'native provenance differs')
        new={**fl,HNS:after.flash};self._validate(out,new);self._validate_bag(out,new,bag_next)
        return sha,out,new,bag_next,candidate
    def publish(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare(raw,oam)
        require(staged==candidate,'native destination readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale scoped owner')
            return self._write_locked(out,new,bag)
    def ordinary_save(self,saved,stable):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(s.active==HNS and s.generation==17 and flash(saved)==flash(stable),'stable scoped native Save required')
            c=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[HNS],raw))
            require(b.generation==a.generation+1 and observe(b,self.bindings,s.cache(HNS).observed)==s.cache(HNS).observed
                    and b.party==a.party and b.storage==a.storage
                    and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(23,14,0,0),'native Save card, PC or approach differs')
            for snap in (saved,stable):
                sb1,sb2,pc,_=live_aliases(c.original,c.selector,raw,snap)
                verify_live(self.trainer,HNS,raw,snap[:RAM],sb2)
            out=make(HNS,s.generation+1,s.boxes,s.entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=s.generation+1) if x.world==HNS else x for x in s.caches))
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=out.generation))

def verify_cold(owner,cold):
    """Independent native Continue of the ordinary post-transfer Save."""
    s,fl,sha,bag=owner.recover_joint()
    require(s.active==HNS and s.generation==18 and flash(cold)==fl[HNS],'cold active sealed owner differs')
    c=owner.carts[HNS];p=owner.profiles[HNS].native;raw=fl[HNS]
    n=read(p,c.original,raw)
    sb1,sb2,pc,_=live_aliases(c.original,c.selector,raw,cold)
    verify_live(owner.trainer,HNS,raw,cold[:RAM],sb2)
    require(not plan(n,n,hns_aliases(sb1,pc),cold[:RAM]).changes and n.generation==5 and
            len(n.party)==1 and len(n.boxed)==1 and same_owner(owner.trainer,n.party[0])
            and not same_owner(owner.trainer,n.boxed[0][1]) and n.boxed[0][0]==1
            and bag_capture(c.original,raw)==((),LOCAL),'cold same-player native aliases/provenance differs')
    require(struct.unpack_from('<hhBB',raw,n.sections[1]+4)==(23,14,0,0),'cold native saved field differs')
    return {'owner':sha,'flash':digest(raw),'snapshot':digest(cold),'native_generation':n.generation}
