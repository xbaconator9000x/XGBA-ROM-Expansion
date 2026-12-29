"""R136 ordinary native H&S Potion discard, exact same-player RR return.

No story or HP patch is used. The native pre-starter Route 29 guard blocks
wild damage in this campaign; the player instead uses the real Bag Toss.
"""
from xgba_same_player_potion_mutation import *
from xgba_tardis_hns_bag import native as hns_native

R135='dd640fd9d3c0fce2db220f35f7a53447c600f08fcfebc99e625bbf11de2bf201'
DISCARD_FLASH='affc99b8f037f42ef7a945dbebfdaf2392400872da7f683e222fc58e898e0dbb'
DISCARD_COLD='a3cd6b1dbcaed4460bc4b4829dd2b3026be7afc5f776921fb67d9b177b7bfbe3'

class DiscardOwner(PotionOwner):
    """Same R135 registry/schema, one reviewed native bag-only transaction."""
    def register_discard(self,saved,stable_save,cold):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(sha==R135 and s.active==HNS and s.generation==29 and bag.shared==POTION
                    and flash(saved)==flash(stable_save)==flash(cold)
                    and digest(flash(saved))==DISCARD_FLASH and digest(cold)==DISCARD_COLD,
                    'exact actual ordinary H&S Potion discard receipt required')
            c=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[HNS],raw))
            require(b.generation==a.generation+1 and b.party==a.party and b.storage==a.storage
                    and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(23,14,0,0)
                    and bag_capture(c.original,fl[HNS])==(POTION,LOCAL) and bag_capture(c.original,raw)==((),LOCAL),
                    'native discard changed party, PC, position or local keys')
            for snap in (saved,stable_save,cold):
                sb1,sb2,pc,_=live_aliases(c.original,c.selector,raw,snap);verify_live(self.trainer,HNS,raw,snap[:RAM],sb2)
                require(not plan(b,b,hns_aliases(sb1,pc),snap[:RAM]).changes,'ordinary discard native aliases differ')
            bag_next=bag_reconcile(bag,HNS_BAG,hns_native(c.original,raw)[2],s.generation)
            require(not bag_next.shared and bag_next.buckets==bag.buckets,'discard changed regional custody')
            out=make(HNS,s.generation+1,s.boxes,s.entries,self.bindings,tuple(
                    replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=s.generation+1) if x.world==HNS else x for x in s.caches))
            return self._write_locked(out,{**fl,HNS:raw},bag_next)
    def prepare_rr_discard(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==HNS and s.generation==30 and not bag.shared and digest(fl[HNS])==DISCARD_FLASH
                and raw['gg-frozen']==raw['gg-boarded'] and raw['rr-frozen']==raw['rr-boarded']
                and all(flash(raw[k])==fl[w] for k,w in (('hns-request',HNS),('rr-frozen',RR),('gg-frozen',GG))),
                'native discard frozen source or peers differ')
        h,r,g=(self.carts[w] for w in (HNS,RR,GG));hs=raw['hns-request'];rs=raw['rr-frozen'];gs=raw['gg-frozen']
        require(verify_oam(h.selector,*oam['hns-request'])>=0,'native short H&S source OAM differs')
        sb1,sb2,pc,_=live_aliases(h.original,h.selector,fl[HNS],hs,prepared_boarded=True,selected_route=6)
        verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],sb2)
        hn=read(self.profiles[HNS].native,h.original,fl[HNS])
        require(not plan(hn,hn,hns_aliases(sb1,pc),hs[:RAM]).changes,'native discard H&S aliases differ')
        for w,snap in ((RR,rs),(GG,gs)):
            verify_live(self.trainer,w,fl[w],snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
            self.verify_bag_snapshot(w,snap,portal=True)
            c=self.carts[w];n=read(self.profiles[w].native,c.original,fl[w])
            alias=portal_aliases(self,w,FrozenSnapshot(snap,c.selector),boarded=True)
            require(not plan(n,n,alias,snap[:RAM]).changes,'native dormant PC aliases differ')
        aliases=portal_aliases(self,RR,FrozenSnapshot(rs,r.selector),boarded=True)
        p=self.profiles[RR].native;before=read(p,r.original,fl[RR])
        require(region(RR).capture(r.original,fl[RR])==(POTION,dict(bag.buckets)[RR]),'expected stale dormant RR Potion stack differs')
        provisional=make(RR,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=rr.named_stage(provisional,p,s.cache(RR).page,self.bindings,r.original,before)
        after=read(p,r.original,prepared.staged)
        out=rr.named_commit(provisional,p,prepared,self.bindings,r.original,before,after)
        bag_next=hns_depart(h.original,fl[HNS],bag,s.generation,region(RR).PROFILE)
        _,witness=self._bag_witness(RR,rs)
        bag_only,bp=pair_bag_plan(RR,r.original,before.flash,bag_next,witness,
                                  expected_sha=digest(before.flash),expected_save_generation=before.generation,
                                  allow_pc_selector=True,portal=True,allow_selector_portal=True,compact_shared=True)
        final=region(RR).rewrite(r.original,after.flash,bag_next,expected_sha=digest(after.flash),
                                 expected_save_generation=after.generation,compact_shared=True)
        n=read(p,r.original,final)
        require(region(RR).capture(r.original,final)==region(RR).capture(r.original,bag_only)==((),dict(bag.buckets)[RR])
                and n.party==before.party==after.party and n.storage==before.storage==after.storage
                and out.entries==s.entries,'native RR return discard or unchanged party/PC differs')
        d=compose(plan(before,after,aliases,rs[:RAM]),tuple(Change(*c) for c in bp.changes))
        ew=apply_bytes(d,rs[:RAM]);candidate=ew+rs[RAM:RAM+IWRAM]+final+rs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==rs[:RAM],'native RR discard rollback differs')
        self.verify_bag_snapshot(RR,candidate,portal=True)
        verify_live(self.trainer,RR,final,candidate[:RAM],struct.unpack_from('<I',candidate,RAM+0x500c)[0])
        out=make(RR,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==RR else x for x in out.caches))
        new={**fl,RR:final};self._validate(out,new);self._validate_bag(out,new,bag_next)
        return sha,out,new,bag_next,candidate
    def publish_rr_discard(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_rr_discard(raw,oam)
        require(staged==candidate,'native RR discard readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale native discard owner')
            return self._write_locked(out,new,bag)
    def ordinary_rr_discard_save(self,saved,stable):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(s.active==RR and s.generation==31 and not bag.shared and flash(saved)==flash(stable),'stable actual RR discard Save required')
            c=self.carts[RR];p=self.profiles[RR].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[RR],raw))
            require(b.generation==a.generation+1 and b.party==a.party and b.storage==a.storage
                    and struct.unpack_from('<hhBB',raw,b.sections[1])==(20,14,3,0)
                    and region(RR).capture(c.original,raw)==((),dict(bag.buckets)[RR]),'native RR discard Save changed custody')
            for snap in (saved,stable):
                verify_live(self.trainer,RR,raw,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,snap)
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                require(not plan(b,b,Aliases(sb,pc),snap[:RAM]).changes,'ordinary native RR discard aliases differ')
            out=make(RR,s.generation+1,s.boxes,s.entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=s.generation+1) if x.world==RR else x for x in s.caches))
            return self._write_locked(out,{**fl,RR:raw},replace(bag,generation=out.generation))
    def verify_cold_rr_discard(self,cold):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==RR and s.generation==32 and not bag.shared and flash(cold)==fl[RR],'cold RR discard owner differs')
        c=self.carts[RR];n=read(self.profiles[RR].native,c.original,fl[RR])
        sb,pc=struct.unpack_from('<I',cold,RAM+0x5008)[0],struct.unpack_from('<I',cold,RAM+0x5010)[0]
        verify_live(self.trainer,RR,fl[RR],cold[:RAM],struct.unpack_from('<I',cold,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,cold)
        require(not plan(n,n,Aliases(sb,pc),cold[:RAM]).changes and same_owner(self.trainer,n.party[0])
                and not same_owner(self.trainer,n.boxed[0][1]) and n.party[0][41]==60 and region(RR).capture(c.original,fl[RR])==((),dict(bag.buckets)[RR]),
                'cold RR discard bag or ownership differs')
        return {'owner':sha,'flash':digest(fl[RR]),'snapshot':digest(cold),'native_generation':n.generation}
