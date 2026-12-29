"""R132 exact reverse scoped H&S -> RR owner and native return preflight.

No third active world: the independently progressed Ghost mirror is
unchanged and excluded. The R131 owner is copied, never edited in place.
"""
from xgba_hns_first_visit_rr import *
from xgba_resident_pc_coordinator import rr
from xgba_resident_pc_frozen_plan import FrozenSnapshot
from xgba_resident_pc_portal import portal_aliases
from xgba_tardis_pair_bag_live import plan as pair_bag_plan
from xgba_tardis_hns_bag import stage_depart as hns_depart
from xgba_shared_pc_ledger import uid
from xgba_shared_pc_live import Aliases
from xgba_paged_pc import reconcile_native

R131='38ec58d1633b387605de6ffc47b5e1233f6395b9334fd75cacd19b2e87613304'
HNS_SAVE='01fa9cb407cdf89b886835e3d04ca19d72c0e6a306315f8c541f2fec7de5abbf'
RETURN_SCHEMA='xgba-resident-three-mirror-v6-rr-hns-sealed-return'

class ReturnOwner(ScopedOwner):
    def _schema(self):return RETURN_SCHEMA
    def _validate_dormant_hns(self,n,raw,s):
        require(s.generation>=19 and digest(raw)==HNS_SAVE and n.generation==5 and len(n.party)==1 and len(n.boxed)==1
                and same_owner(self.trainer,n.party[0]) and not same_owner(self.trainer,n.boxed[0][1]),'dormant H&S departure custody differs')
    def register_return(self,old):
        require(type(old)==ScopedOwner and old.path==self.path and old.bindings==self.bindings and old.trainer==self.trainer
                and old.carts==self.carts,'same exact scoped R131 owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R131 and s.active==HNS and s.generation==18 and digest(fl[HNS])==HNS_SAVE,'exact final R131 required')
            return self._write_locked(s,fl,bag)
    def prepare_return(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==HNS and s.generation==18 and digest(fl[HNS])==HNS_SAVE and
                raw['gg-frozen']==raw['gg-before'] and raw['rr-frozen']==raw['rr-boarded'] and
                all(flash(raw[k])==fl[w] for k,w in (('hns-request',HNS),('rr-frozen',RR),('gg-frozen',GG))),
                'native reverse frozen peers differ')
        h,r=self.carts[HNS],self.carts[RR];hs=raw['hns-request'];rs=raw['rr-frozen']
        require(verify_oam(h.selector,*oam['hns-request'])>=0,'prepared short native source anchor differs')
        sb1,sb2,pc,_=live_aliases(h.original,h.selector,fl[HNS],hs,prepared_boarded=True,selected_route=6)
        verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],sb2)
        hn=read(self.profiles[HNS].native,h.original,fl[HNS])
        require(not plan(hn,hn,hns_aliases(sb1,pc),hs[:RAM]).changes,'source H&S live card aliases differ')
        verify_live(self.trainer,RR,fl[RR],rs[:RAM],struct.unpack_from('<I',rs,RAM+0x500c)[0])
        # Existing exact RR native selector and cold-board contract.
        aliases=portal_aliases(self,RR,FrozenSnapshot(rs,r.selector),boarded=True)
        self.verify_bag_snapshot(RR,rs,portal=True)
        p=self.profiles[RR].native;before=read(p,r.original,fl[RR])
        provisional=make(RR,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=rr.named_stage(provisional,p,s.cache(RR).page,self.bindings,r.original,before)
        after=read(p,r.original,prepared.staged)
        out=rr.named_commit(provisional,p,prepared,self.bindings,r.original,before,after)
        bag_next=hns_depart(h.original,fl[HNS],bag,s.generation,region(RR).PROFILE)
        _,witness=self._bag_witness(RR,rs)
        bag_only,bp=pair_bag_plan(RR,r.original,before.flash,bag_next,witness,
                                  expected_sha=digest(before.flash),expected_save_generation=before.generation,
                                  allow_pc_selector=True,portal=True,allow_selector_portal=True,compact_shared=True)
        final=region(RR).rewrite(r.original,after.flash,bag_next,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True)
        require(region(RR).capture(r.original,final)==region(RR).capture(r.original,bag_only),'joint RR bag projection differs')
        n=read(p,r.original,final)
        require(n.party==after.party and n.storage==after.storage and n.generation==after.generation and out.entries==s.entries,'native return card/PC differs')
        from xgba_shared_pc_live import Change
        d=compose(plan(before,after,aliases,rs[:RAM]),tuple(Change(*c) for c in bp.changes))
        ew=apply_bytes(d,rs[:RAM]);candidate=ew+rs[RAM:RAM+IWRAM]+final+rs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==rs[:RAM],'RR return rollback differs')
        self.verify_bag_snapshot(RR,candidate,portal=True)
        verify_live(self.trainer,RR,final,candidate[:RAM],struct.unpack_from('<I',candidate,RAM+0x500c)[0])
        out=make(RR,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==RR else x for x in out.caches))
        new={**fl,RR:final};self._validate(out,new);self._validate_bag(out,new,bag_next)
        return sha,out,new,bag_next,candidate
    def publish_return(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_return(raw,oam)
        require(staged==candidate,'actual native return readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale return owner')
            return self._write_locked(out,new,bag)
    def ordinary_rr_save(self,saved,stable):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(s.active==RR and s.generation==19 and flash(saved)==flash(stable),'stable actual RR Save required')
            c=self.carts[RR];p=self.profiles[RR].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[RR],raw))
            require(b.generation==a.generation+1 and b.party==a.party and b.storage==a.storage
                    and struct.unpack_from('<hhBB',raw,b.sections[1])==(20,14,3,0),'ordinary native RR Save position/ownership differs')
            for snap in (saved,stable):
                verify_live(self.trainer,RR,raw,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
                self.verify_bag_snapshot(RR,snap)
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                require(not plan(b,b,Aliases(sb,pc),snap[:RAM]).changes,'ordinary RR save aliases differ')
            out=make(RR,s.generation+1,s.boxes,s.entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=s.generation+1) if x.world==RR else x for x in s.caches))
            return self._write_locked(out,{**fl,RR:raw},replace(bag,generation=out.generation))
    def verify_cold_rr(self,cold):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==RR and s.generation==20 and flash(cold)==fl[RR],'cold returned owner differs')
        c=self.carts[RR];n=read(self.profiles[RR].native,c.original,fl[RR])
        sb,pc=struct.unpack_from('<I',cold,RAM+0x5008)[0],struct.unpack_from('<I',cold,RAM+0x5010)[0]
        verify_live(self.trainer,RR,fl[RR],cold[:RAM],struct.unpack_from('<I',cold,RAM+0x500c)[0])
        self.verify_bag_snapshot(RR,cold)
        require(not plan(n,n,Aliases(sb,pc),cold[:RAM]).changes and n.generation==10,'native cold RR aliases differ')
        return {'owner':sha,'flash':digest(fl[RR]),'snapshot':digest(cold),'native_generation':n.generation}
