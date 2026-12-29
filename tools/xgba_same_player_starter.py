"""Exact R137 ordinary Johto starter admission; no progression patch."""
from xgba_same_player_potion_discard import *
R136="665d8064b39ef1764e03a607d23ea0f616bcbc32e7d02d246e5f5da59114a8b5"
class StarterOwner(DiscardOwner):
    def prepare_hns_starter(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==RR and s.generation==32 and sha==R136 and not bag.shared
                and raw['hns-frozen']==raw['hns-boarded'] and raw['gg-frozen']==raw['gg-boarded']
                and all(flash(raw[k])==fl[w] for k,w in (('rr-request',RR),('hns-frozen',HNS),('gg-frozen',GG))),
                'actual native mutated frozen peers differ')
        r,h,g=(self.carts[w] for w in (RR,HNS,GG));rs=raw['rr-request'];hs=raw['hns-frozen'];gs=raw['gg-frozen']
        from xgba_paged_pc_live_rr import FIELD_CB
        from xgba_tardis_pair_bag_live import portal_coords
        rf=FrozenSnapshot(rs,r.selector)
        require(rf.ram(0x030030f0,8)==FIELD_CB and rf.ram(0x020370b8,4)==struct.pack('<HH',7,14),'native RR→H&S selected scratch differs')
        sb,pc=struct.unpack('<II',rf.ram(0x03005008,4)+rf.ram(0x03005010,4))
        rn=read(self.profiles[RR].native,r.original,fl[RR])
        portal_coords(RR,struct.unpack('<hhBB',rf.ram(sb,6)),struct.unpack_from('<hhBB',fl[RR],rn.sections[1]))
        verify_live(self.trainer,RR,fl[RR],rs[:RAM],struct.unpack_from('<I',rs,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,rs,portal=True)
        require(not plan(rn,rn,Aliases(sb,pc),rs[:RAM]).changes,'mutated RR live card aliases differ')
        verify_live(self.trainer,GG,fl[GG],gs[:RAM],struct.unpack_from('<I',gs,RAM+0x500c)[0]);self.verify_bag_snapshot(GG,gs,portal=True)
        require(verify_oam(h.selector,*oam['hns-boarded'])>=0,'native short H&S OAM differs')
        hb,h2,hpc,_=live_aliases(h.original,h.selector,fl[HNS],hs,prepared_boarded=True)
        verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],h2)
        p=self.profiles[HNS].native;before=read(p,h.original,fl[HNS])
        provisional=make(HNS,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=stage_native(provisional,p,0,self.bindings,h.original,before)
        after=read(p,h.original,prepared.staged);out=commit_page(provisional,p,prepared,self.bindings,h.original,before,after)
        bag_next=region(RR).stage_depart(r.original,fl[RR],bag,s.generation,HNS_BAG)
        bag_only,bd=live_plan(h.original,h.selector,before.flash,hs,bag_next,prepared_boarded=True)
        final=hns_bag_rewrite(h.original,after.flash,bag_next,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True)
        n=read(p,h.original,final)
        require(n.party==after.party and n.storage==after.storage and n.generation==after.generation
                and bag_capture(h.original,bag_only)==bag_capture(h.original,final)==((),LOCAL)
                and out.entries==s.entries,'combined native H&S friendship/Potion projection differs')
        d=compose(plan(before,after,hns_aliases(hb,hpc),hs[:RAM]),bd)
        ew=apply_bytes(d,hs[:RAM]);candidate=ew+hs[RAM:RAM+IWRAM]+final+hs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==hs[:RAM],'native combined H&S rollback differs')
        live_aliases(h.original,h.selector,final,candidate,prepared_boarded=True);verify_live(self.trainer,HNS,final,candidate[:RAM],h2)
        out=make(HNS,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==HNS else x for x in out.caches))
        new={**fl,HNS:final};self._validate(out,new);self._validate_bag(out,new,bag_next)
        return sha,out,new,bag_next,candidate
    def publish_hns_starter(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_hns_starter(raw,oam)
        require(staged==candidate,'actual combined Potion/Quilava readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale native mutation owner')
            return self._write_locked(out,new,bag)

# This migration admits a single native observed, same-trainer Chikorita.
# No RR/Ghost view exists; subsequent travel refuses until independently reviewed.
from xgba_shared_pc_ledger import Binding,Revision,Owned,Position
from xgba_paged_pc import entry,Logical
from xgba_tardis_party import u16

ARRIVAL='15fb7eb239ec62dc752b2fcb6d68b6e4629cfc90fef33b40c908288ddc4e9346'
STARTER_FLASH='81c8945fa0abd195ea50a462686b3d56c4e1715f802423184855a95b7a421a4d'
STARTER_COLD='870ebfa8bf7087e375222fa616b8d5004284f7dcaabd7b6470c1bc436d9cb7fa'
STARTER_UID='8a01b760aeb583ce'
STARTER_CARD='856c6a2cb895ac89135b658bc31f55ce861521da60636b61d80851a64ed2c436'

class AcquiredStarterOwner(StarterOwner):
    def __init__(self,path,base_bindings,carts,trainer,retired_bucket,card):
        super().__init__(path,base_bindings,carts,trainer,retired_bucket)
        require(uid(card)==STARTER_UID and digest(card)==STARTER_CARD and same_owner(trainer,card)
                and u16(unpack_record(card)[2]['G'],0)&0x7ff==152 and card[84]==5,
                'exact native Elm Chikorita card required')
        self.starter=Binding(STARTER_UID,HNS,'heart-soul.2.0.6.species.0098',(Revision(0,card,(View(HNS,(card,),None),)),))
        self.bindings=(*self.bindings,self.starter)
        verify_binding_ots(self.bindings)
        self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['native_starter_origin']=ARRIVAL
    def _schema(self):return 'xgba-three-same-player-v9-native-elm-starter'
    def register_starter(self,old,saved,stable,cold):
        require(type(old)==StarterOwner and old.path==self.path and old.carts==self.carts
                and old.trainer==self.trainer and self.bindings[:-1]==old.bindings,'exact pre-starter owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==ARRIVAL and s.active==HNS and s.generation==33 and not bag.shared
                    and flash(saved)==flash(stable)==flash(cold)
                    and digest(flash(saved))==STARTER_FLASH and digest(cold)==STARTER_COLD,
                    'exact genuine ordinary Elm starter Save/cold required')
            c=self.carts[HNS];p=self.profiles[HNS].native;r=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[HNS],r))
            require(len(a.party)==1 and b.party==(*a.party,self.starter.revision(0).canonical)
                    and b.storage==a.storage and b.generation==a.generation+1
                    and struct.unpack_from('<hhBB',r,b.sections[1]+4)==(10,10,0,0)
                    and bag_capture(c.original,fl[HNS])==((),LOCAL) and bag_capture(c.original,r)==(POTION,LOCAL),
                    'native starter acquisition changed existing party, PC, keys or unexpected items')
            require(same_owner(self.trainer,b.party[0]) and not same_owner(self.trainer,b.boxed[0][1]),'prior provenance differs')
            for snap in (saved,stable,cold):
                sb1,sb2,pc,_=live_aliases(c.original,c.selector,r,snap)
                verify_live(self.trainer,HNS,r,snap[:RAM],sb2)
                require(not plan(b,b,hns_aliases(sb1,pc),snap[:RAM]).changes,'native starter live aliases differ')
            observed=observe(b,self.bindings,s.cache(HNS).observed)
            require(tuple(x for x in observed if x.identity!=STARTER_UID)==s.cache(HNS).observed
                    and Owned(STARTER_UID,0,Position('party',1)) in observed,'starter identity or prior placement differs')
            entries=(*s.entries,entry(self.starter,0,Logical('party',1)))
            out=make(HNS,s.generation+1,s.boxes,entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(r),epoch=s.generation+1,observed=observed)
                if x.world==HNS else x for x in s.caches))
            nxt=bag_reconcile(bag,HNS_BAG,hns_native(c.original,r)[2],s.generation)
            require(nxt.shared==POTION and nxt.buckets==bag.buckets,'native lab aide unexpectedly changed regional custody')
            return self._write_locked(out,{**fl,HNS:r},nxt)
