"""R149 exact current primary H&S→RR route; no diagnostic Flash promotion."""
from xgba_common_rr_spiritle_mount import *
from xgba_tardis_pair_bag_live import live_read,plan as pair_bag_plan
from xgba_tardis_hns_bag import stage_depart as hns_depart
from xgba_rr_shared_pc_named import named_stage,named_commit
from xgba_shared_pc_live import Change
from xgba_resident_pc_portal import portal_aliases

R148='4d46100cd2e97b430210bb95ae24446be495efd2aaec1f814f1a292c887d254e'
PORTAL_FLASH='8c71c0770b6365a7aac21789dfc1fdab4256df941e165e4a241e81d9a8ef4fc6'
PORTAL_SAVE='f8ce47b5b193bad1fb93bbadf81431f490da9923aa00e8060e6eab2c3592ef3b'
PORTAL_STABLE='f12fc467938c0bdcc67befc8f84297c92658563ed5025b190fa06440653087b2'
PORTAL_OWNER='86210ab90c79e94ba0d5f06729c7f2e76813732bd5bedf3df997d107c5096cdb'
ARRIVAL_OWNER='bb2863277aa637db6b25710838de0bf631747a543ded9edc49203d1b14eb5be3'
RR_STAGE='45f4e48cd4b84e8b4e4218cc1686a5ddf5322eec5d8bfede65502a9f24a91245'
R149_FINAL='fd687974d4e05b49d6417713f8e4a6c78d1c9dfa9833c79f4e9d06769133209a'
RR_ARRIVAL='80481051994952ede4f5a508761f2f2c7bf2e52a050649b5152f3215d994cc2c'
RR_FINAL_FLASH='c392394f30821494b96859711138baebd75bdb9ad8d77efd3a89f41a8b5edd28'
RR_FINAL_SAVE='5f98c9d49f2fcc7aca12c990f6e87fe2c11ec237daf8ed0fee859a72fed3af0d'
RR_FINAL_STABLE='5d4dd8f7b5ab77036fd1db761af9fabb3fe4a3751113552ea7724121958c162e'
RR_COLD='d549ed0d35efdf3ac32831e38247225c4332dd5f4624ae2703cd4a80d26349dd'

class PrimaryRrSpiritleReturnOwner(ReviewedRrSpiritleOwner):
    def _schema(self):return 'xgba-three-same-player-v20-primary-rr-spiritle'
    def verify_bag_snapshot(self,world,raw,*,portal=False):
        if world!=RR:return super().verify_bag_snapshot(world,raw,portal=portal)
        require(digest(self.carts[RR].selector)==RR_SPIRITLE_MOUNT and digest(self.base_rr.selector)==RR_MOUNT,
                'exact reviewed RR ABI scope required')
        f,witness=self._bag_witness(RR,raw)
        return live_read(RR,self.carts[RR].original,f,witness,allow_pc_selector=True,portal=portal,
                         allow_selector_portal=portal,allow_common_rr=True)
    def ordinary_hns_portal(self,old,before,saved,stable):
        require(type(old)==ReviewedRrSpiritleOwner and old.path==self.path and old.carts==self.carts
                and old.bindings==self.bindings and old.trainer==self.trainer,'exact gen54 registry required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R148 and s.active==HNS and s.generation==54 and bag.shared==BALL_REWARD
                    and digest(before)==NAME_COLD and flash(before)==fl[HNS]
                    and digest(saved)==PORTAL_SAVE and digest(stable)==PORTAL_STABLE and flash(saved)==flash(stable)
                    and digest(flash(saved))==PORTAL_FLASH,'exact actual ordinary H&S portal Save required')
            c=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[HNS],raw))
            require(a.party==b.party==self.name_party and a.storage==b.storage and b.generation==a.generation+1
                    and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(23,14,0,0)
                    and all(bag_capture(c.original,x.flash)==(BALL_REWARD,LOCAL) for x in (a,b)),
                    'native ordinary portal changed party, PC or bag')
            for snap,n in ((before,a),(saved,b),(stable,b)):
                sb1,sb2,pc,_=self.scoped_hns_aliases(n.flash,snap)
                verify_live(self.trainer,HNS,n.flash,snap[:RAM],sb2)
                require(not plan(n,n,hns_aliases(sb1,pc),snap[:RAM]).changes,'actual H&S portal native alias mismatch')
            out=make(HNS,55,s.boxes,s.entries,self.bindings,tuple(replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=55) if x.world==HNS else x for x in s.caches))
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=55))
    def prepare_rr_return(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(sha==PORTAL_OWNER and s.active==HNS and s.generation==55 and digest(fl[HNS])==PORTAL_FLASH
                and bag.shared==BALL_REWARD and raw['gg-frozen']==raw['gg-before']
                and raw['rr-frozen']==raw['rr-boarded'] and all(flash(raw[k])==fl[w] for k,w in
                (('hns-request',HNS),('rr-frozen',RR),('gg-frozen',GG))),'native actual frozen peers differ')
        h,r,g=(self.carts[w] for w in (HNS,RR,GG));hs,rs,gs=(raw[k] for k in ('hns-request','rr-frozen','gg-frozen'))
        require(verify_oam(self.base_hns.selector,*oam['hns-request'])>=0,'native H&S short source anchor differs')
        sb1,sb2,pc,_=self.scoped_hns_aliases(fl[HNS],hs,prepared_boarded=True,selected_route=6)
        verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],sb2)
        hn=read(self.profiles[HNS].native,h.original,fl[HNS])
        require(not plan(hn,hn,hns_aliases(sb1,pc),hs[:RAM]).changes,'native H&S source aliases differ')
        verify_live(self.trainer,GG,fl[GG],gs[:RAM],struct.unpack_from('<I',gs,RAM+0x500c)[0]);self.verify_bag_snapshot(GG,gs)
        verify_live(self.trainer,RR,fl[RR],rs[:RAM],struct.unpack_from('<I',rs,RAM+0x500c)[0])
        aliases=portal_aliases(self,RR,FrozenSnapshot(rs,r.selector),boarded=True)
        self.verify_bag_snapshot(RR,rs,portal=True)
        p=self.profiles[RR].native;before=read(p,r.original,fl[RR])
        provisional=make(RR,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=named_stage(provisional,p,s.cache(RR).page,self.bindings,r.original,before)
        after=read(p,r.original,prepared.staged)
        out=named_commit(provisional,p,prepared,self.bindings,r.original,before,after)
        next_bag=hns_depart(h.original,fl[HNS],bag,s.generation,region(RR).PROFILE)
        _,witness=self._bag_witness(RR,rs)
        bag_only,bp=pair_bag_plan(RR,r.original,before.flash,next_bag,witness,expected_sha=digest(before.flash),
            expected_save_generation=before.generation,allow_pc_selector=True,portal=True,allow_selector_portal=True,
            compact_shared=True,allow_common_rr=True)
        final=region(RR).rewrite(r.original,after.flash,next_bag,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True)
        n=read(p,r.original,final)
        require(digest(final)==RR_ISOLATED_FLASH and n.party==after.party and n.storage==after.storage==before.storage
                and n.generation==after.generation and region(RR).capture(r.original,final)==region(RR).capture(r.original,bag_only)==(BALL_REWARD,dict(bag.buckets)[RR])
                and out.entries==s.entries,'actual primary RR projection differs from reviewed isolated view')
        d=compose(plan(before,after,aliases,rs[:RAM]),tuple(Change(*c) for c in bp.changes))
        ew=apply_bytes(d,rs[:RAM]);candidate=ew+rs[RAM:RAM+IWRAM]+final+rs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==rs[:RAM],'actual RR reversible projection failed')
        self.verify_bag_snapshot(RR,candidate,portal=True)
        verify_live(self.trainer,RR,final,candidate[:RAM],struct.unpack_from('<I',candidate,RAM+0x500c)[0])
        out=make(RR,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==RR else x for x in out.caches))
        new={**fl,RR:final};self._validate(out,new);self._validate_bag(out,new,next_bag)
        return sha,out,new,next_bag,candidate
    def publish_rr_return(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_rr_return(raw,oam)
        require(staged==candidate and digest(staged)==RR_STAGE,'actual RR native staged readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale actual RR return owner')
            return self._write_locked(out,new,bag)
    def ordinary_rr_save(self,arrival,saved,stable):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(sha==ARRIVAL_OWNER and s.active==RR and s.generation==56 and bag.shared==BALL_REWARD
                    and digest(arrival)==RR_ARRIVAL and flash(arrival)==fl[RR]
                    and digest(saved)==RR_FINAL_SAVE and digest(stable)==RR_FINAL_STABLE and flash(saved)==flash(stable)
                    and digest(flash(saved))==RR_FINAL_FLASH,'exact actual RR ordinary Save required')
            r=self.carts[RR];p=self.profiles[RR].native;raw=flash(saved)
            a,b=(read(p,r.original,x) for x in (fl[RR],raw))
            require(a.party==b.party and b.storage==a.storage and b.generation==a.generation+1
                    and tuple(digest(x) for x in b.party)==(digest(self.bindings[0].revision(QUILAVA_61).view(RR).parties[0]),RR_CHIKO_CURRENT,RR_SPIRITLE_CARD)
                    and all(same_owner(self.trainer,x) for x in b.party) and not same_owner(self.trainer,b.boxed[0][1])
                    and struct.unpack_from('<hhBB',raw,b.sections[1])==(20,14,3,0)
                    and all(region(RR).capture(r.original,n.flash)==(BALL_REWARD,dict(bag.buckets)[RR]) for n in (a,b)),
                    'actual RR ordinary Save changed unrelated custody')
            for snap,n in ((arrival,a),(saved,b),(stable,b)):
                verify_live(self.trainer,RR,n.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
                self.verify_bag_snapshot(RR,snap)
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                require(not plan(n,n,Aliases(sb,pc),snap[:RAM]).changes,'actual RR native alias differs')
            out=make(RR,57,s.boxes,s.entries,self.bindings,tuple(replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=57) if x.world==RR else x for x in s.caches))
            return self._write_locked(out,{**fl,RR:raw},replace(bag,generation=57))
    def verify_cold_rr(self,cold):
        s,fl,sha,bag=self.recover_joint()
        require(sha==R149_FINAL and s.active==RR and s.generation==57 and bag.shared==BALL_REWARD and digest(cold)==RR_COLD
                and flash(cold)==fl[RR] and digest(fl[RR])==RR_FINAL_FLASH,'exact primary RR cold owner differs')
        r=self.carts[RR];n=read(self.profiles[RR].native,r.original,fl[RR])
        verify_live(self.trainer,RR,fl[RR],cold[:RAM],struct.unpack_from('<I',cold,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,cold)
        sb,pc=struct.unpack_from('<I',cold,RAM+0x5008)[0],struct.unpack_from('<I',cold,RAM+0x5010)[0]
        require(not plan(n,n,Aliases(sb,pc),cold[:RAM]).changes and n.generation==16
                and tuple(digest(x) for x in n.party)==(digest(self.bindings[0].revision(QUILAVA_61).view(RR).parties[0]),RR_CHIKO_CURRENT,RR_SPIRITLE_CARD)
                and all(same_owner(self.trainer,x) for x in n.party) and not same_owner(self.trainer,n.boxed[0][1]),'primary RR cold custody differs')
        return dict(owner=sha,flash=digest(fl[RR]),snapshot=digest(cold),native_generation=n.generation)
