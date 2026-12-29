"""R133 same-player three-world owner with fresh native Ghost admission.

The original progressed independent Ghost Flash and regional pocket remain
in the immutable R132 owner. A genuinely fresh reviewed native seed
replaces only that isolated mirror in a new explicit private campaign
schema. No Pokémon is recreated, relabelled, or duplicated.
"""
from xgba_hns_scoped_return import *
from xgba_resident_pc_coordinator import gg
from xgba_shared_pc_ledger import uid
from xgba_rr_shared_pc_named import NEIGHBOUR_SUFFIX
from xgba_paged_pc import stable
from xgba_tardis_hns_bag import PROFILE as HNS_BAG
from xgba_shared_pc_live import Change

R132='dfcd8cc59bd43490b6066aa7c4d8aa9e0e53992eba118185fae597940823c955'
GG_BLANK='660c854ba796a45f7e31ed4abcf776879bdf1de9080910d937274b5406b34e89'
GG_SEED='4ac81f8264b4b6e0575fe91d163a311a560dd9f3e1c7b392b1e43ff9a4ccb6cf'
GG_COLD='1234b849f00680dbc1ce5909717273e52c93472cab1dfc6302e7c24db12cc628'
THREE='xgba-resident-three-mirror-v7-sealed-fresh-ghost'

class ThreeOwner(ReturnOwner):
    def __init__(self,path,bindings,carts,trainer,retired_bucket):
        super().__init__(path,bindings,carts,trainer)
        self.identity.pop('isolated_world')
        self.identity['retired_ghost_owner']=R132
        self.identity['retired_ghost_flash']=GG_FLASH
        self.identity['retired_ghost_bucket']=digest(stable(retired_bucket))
        self.identity['fresh_ghost_seed']=GG_SEED
        self.profiles[GG]=replace(self.profiles[GG],native=replace(gg.PROFILE,allow_empty_seed=True))
    def _schema(self):return THREE
    def _validate(self,s,fl):
        require(set(fl)==set(self.carts)=={c.world for c in s.caches} and s.active in (RR,GG,HNS),'exact three-world owner geometry required')
        for w,p in self.profiles.items():
            c=self.carts[w];raw=fl[w];cached=s.cache(w)
            require(digest(raw)==cached.flash_sha and cached.capacity==p.native.slots,'native mirror differs')
            n=read(p.native,c.original,raw)
            verify_same(self.trainer,capture(w,c.original,raw))
            require(n.generation==cached.native_generation and observe(n,self.bindings,cached.observed)==cached.observed,'native mirror custody differs')
            if w!=HNS:require(n.storage[NAME_OFFSET:NAME_OFFSET+NAME_BYTES]==box_name(cached.page),'native PC page name differs')
            if w==GG and not n.party:
                require(s.active!=GG and digest(raw)==GG_SEED and not n.boxed and not cached.observed,'only exact dormant fresh Ghost may be empty')
        active=s.cache(s.active)
        require(active.epoch==s.generation and active.observed==project(s,self.profiles[s.active].native,active.page,self.bindings).native,'active native projection differs')
        if s.active!=HNS:
            c=self.carts[s.active];check_snapshot(s,self.bindings,self.profiles[s.active],c.original,c.selector,fl[s.active])
    def register_fresh(self,old,blank,seed,cold):
        require(type(old)==ReturnOwner and old.path==self.path and old.bindings==self.bindings and old.trainer==self.trainer
                and old.carts==self.carts,'same exact private R132 owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R132 and s.active==RR and s.generation==20 and digest(fl[GG])==GG_FLASH,
                    'exact R132 owner and independent Ghost required')
            c=self.carts[GG];r=self.carts[RR]
            require(digest(blank)==GG_BLANK and digest(seed)==GG_SEED and digest(cold)==GG_COLD and flash(cold)==seed,
                    'exact actual fresh native seed/cold receipt required')
            expected=first_visit(self.trainer,RR,r.original,fl[RR],GG,c.original,blank)
            require(expected==seed and not capture(GG,c.original,seed).party and not capture(GG,c.original,seed).boxes
                    and region(GG).capture(c.original,seed)==((),()),'fresh native Ghost is not empty')
            verify_live(self.trainer,GG,seed,cold[:RAM],struct.unpack_from('<I',cold,RAM+0x500c)[0])
            require(self.identity['retired_ghost_bucket']==digest(stable(dict(bag.buckets)[GG])),'retired regional custody differs')
            newcache=Cache(GG,0,30,1,GG_SEED,(),s.generation)
            out=make(RR,s.generation,s.boxes,s.entries,self.bindings,tuple(newcache if x.world==GG else x for x in s.caches))
            bag_next=replace(bag,buckets=tuple((w,() if w==GG else rows) for w,rows in bag.buckets))
            return self._write_locked(out,{**fl,GG:seed},bag_next)
    def prepare_ghost(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==RR and s.generation==20 and digest(fl[GG])==GG_SEED and raw['gg-frozen']==raw['gg-boarded']
                and raw['hns-frozen']==raw['hns-boarded'] and all(flash(raw[k])==fl[w] for k,w in
                (('rr-request',RR),('gg-frozen',GG),('hns-frozen',HNS))),'actual three-peer frozen mirrors differ')
        r,g,h=(self.carts[w] for w in (RR,GG,HNS));rs=raw['rr-request'];gs=raw['gg-frozen'];hs=raw['hns-frozen']
        for w,snap in ((RR,rs),(GG,gs)):
            verify_live(self.trainer,w,fl[w],snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
            self.verify_bag_snapshot(w,snap,portal=True)
        ra=portal_aliases(self,RR,FrozenSnapshot(rs,r.selector),boarded=True,selected=3)
        ga=portal_aliases(self,GG,FrozenSnapshot(gs,g.selector),boarded=True)
        rn=read(self.profiles[RR].native,r.original,fl[RR])
        require(not plan(rn,rn,ra,rs[:RAM]).changes,'actual source RR card aliases differ')
        require(verify_oam(h.selector,*oam['hns-boarded'])>=0,'H&S cold short anchor differs')
        hb,h2,hpc,_=live_aliases(h.original,h.selector,fl[HNS],hs,prepared_boarded=True)
        verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],h2)
        hn=read(self.profiles[HNS].native,h.original,fl[HNS])
        require(not plan(hn,hn,hns_aliases(hb,hpc),hs[:RAM]).changes,'dormant H&S card aliases differ')
        p=self.profiles[GG].native;before=read(p,g.original,fl[GG])
        require(not before.party and not before.boxed and before.storage[NAME_OFFSET-9:NAME_OFFSET+18]==bytes(9)+box_name(0)+NEIGHBOUR_SUFFIX,'fresh Ghost native PC metadata differs')
        provisional=make(GG,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=stage_native(provisional,p,0,self.bindings,g.original,before)
        after=read(p,g.original,prepared.staged)
        out=commit_page(provisional,p,prepared,self.bindings,g.original,before,after)
        bag_next=region(RR).stage_depart(r.original,fl[RR],bag,s.generation,region(GG).PROFILE)
        _,witness=self._bag_witness(GG,gs)
        bag_only,bp=pair_bag_plan(GG,g.original,before.flash,bag_next,witness,
                                 expected_sha=digest(before.flash),expected_save_generation=before.generation,
                                 allow_pc_selector=True,portal=True,allow_selector_portal=True,compact_shared=True)
        final=region(GG).rewrite(g.original,after.flash,bag_next,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True)
        n=read(p,g.original,final)
        require(region(GG).capture(g.original,final)==region(GG).capture(g.original,bag_only) and n.party==after.party and n.storage==after.storage
                and out.entries==s.entries and same_owner(self.trainer,n.party[0]) and not same_owner(self.trainer,n.boxed[0][1]),'fresh native Ghost projection differs')
        d=compose(plan(before,after,ga,gs[:RAM]),tuple(Change(*c) for c in bp.changes))
        ew=apply_bytes(d,gs[:RAM]);candidate=ew+gs[RAM:RAM+IWRAM]+final+gs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==gs[:RAM],'Ghost rollback differs')
        self.verify_bag_snapshot(GG,candidate,portal=True)
        verify_live(self.trainer,GG,final,candidate[:RAM],struct.unpack_from('<I',candidate,RAM+0x500c)[0])
        out=make(GG,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==GG else x for x in out.caches))
        new={**fl,GG:final};self._validate(out,new);self._validate_bag(out,new,bag_next)
        return sha,out,new,bag_next,candidate
    def publish_ghost(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_ghost(raw,oam)
        require(staged==candidate,'native fresh Ghost stage readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale three-world owner')
            return self._write_locked(out,new,bag)
    def ordinary_ghost_save(self,saved,stable_save):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(s.active==GG and s.generation==21 and flash(saved)==flash(stable_save),'stable actual Ghost Save required')
            c=self.carts[GG];p=self.profiles[GG].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[GG],raw))
            require(b.generation==a.generation+1 and b.party==a.party and b.storage==a.storage
                    and struct.unpack_from('<hhBB',raw,b.sections[1])==(25,14,3,0),'native Ghost ordinary Save position/ownership differs')
            for snap in (saved,stable_save):
                verify_live(self.trainer,GG,raw,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
                self.verify_bag_snapshot(GG,snap)
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                require(not plan(b,b,Aliases(sb,pc),snap[:RAM]).changes,'ordinary Ghost save aliases differ')
            out=make(GG,s.generation+1,s.boxes,s.entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=s.generation+1) if x.world==GG else x for x in s.caches))
            return self._write_locked(out,{**fl,GG:raw},replace(bag,generation=out.generation))
    def verify_cold_ghost(self,cold):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==GG and s.generation==22 and flash(cold)==fl[GG],'cold active Ghost owner differs')
        c=self.carts[GG];n=read(self.profiles[GG].native,c.original,fl[GG])
        sb,pc=struct.unpack_from('<I',cold,RAM+0x5008)[0],struct.unpack_from('<I',cold,RAM+0x5010)[0]
        verify_live(self.trainer,GG,fl[GG],cold[:RAM],struct.unpack_from('<I',cold,RAM+0x500c)[0])
        self.verify_bag_snapshot(GG,cold)
        require(not plan(n,n,Aliases(sb,pc),cold[:RAM]).changes and n.generation==2 and same_owner(self.trainer,n.party[0])
                and not same_owner(self.trainer,n.boxed[0][1]),'native cold Ghost aliases or provenance differs')
        return {'owner':sha,'flash':digest(fl[GG]),'snapshot':digest(cold),'native_generation':n.generation}

    def prepare_hns_after_ghost(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==GG and s.generation==22 and raw['hns-frozen']==raw['hns-boarded']
                and raw['rr-frozen']==raw['rr-departure'] and all(flash(raw[k])==fl[w] for k,w in
                (('gg-request',GG),('rr-frozen',RR),('hns-frozen',HNS))),'actual three-peer H&S return mirrors differ')
        g,h=self.carts[GG],self.carts[HNS];gs=raw['gg-request'];hs=raw['hns-frozen']
        # Exact native GG → H&S selected scratch: intentionally separate
        # from legacy paired-only portal_aliases() and its production guard.
        from xgba_paged_pc_live_rr import FIELD_CB
        from xgba_tardis_pair_bag_live import portal_coords
        gf=FrozenSnapshot(gs,g.selector)
        require(gf.ram(0x030030f0,8)==FIELD_CB and gf.ram(0x020370b8,4)==struct.pack('<HH',7,14),'native Ghost → H&S source selection differs')
        sb,pc=struct.unpack('<II',gf.ram(0x03005008,4)+gf.ram(0x03005010,4))
        gn=read(self.profiles[GG].native,g.original,fl[GG])
        portal_coords(GG,struct.unpack('<hhBB',gf.ram(sb,6)),struct.unpack_from('<hhBB',fl[GG],gn.sections[1]))
        verify_live(self.trainer,GG,fl[GG],gs[:RAM],struct.unpack_from('<I',gs,RAM+0x500c)[0])
        self.verify_bag_snapshot(GG,gs,portal=True)
        require(not plan(gn,gn,Aliases(sb,pc),gs[:RAM]).changes,'Ghost source live card aliases differ')
        require(verify_oam(h.selector,*oam['hns-boarded'])>=0,'H&S cold short anchor differs')
        hb,h2,hpc,_=live_aliases(h.original,h.selector,fl[HNS],hs,prepared_boarded=True)
        verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],h2)
        p=self.profiles[HNS].native;before=read(p,h.original,fl[HNS])
        provisional=make(HNS,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=stage_native(provisional,p,0,self.bindings,h.original,before)
        after=read(p,h.original,prepared.staged);out=commit_page(provisional,p,prepared,self.bindings,h.original,before,after)
        bag_next=region(GG).stage_depart(g.original,fl[GG],bag,s.generation,HNS_BAG)
        bag_after,bd=live_plan(h.original,h.selector,before.flash,hs,bag_next,prepared_boarded=True)
        require(bag_after==before.flash and not bd and bag_capture(h.original,after.flash)==((),LOCAL),
                'unexpected nonempty H&S shared bag projection')
        d=compose(plan(before,after,hns_aliases(hb,hpc),hs[:RAM]),bd)
        ew=apply_bytes(d,hs[:RAM]);candidate=ew+hs[RAM:RAM+IWRAM]+after.flash+hs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==hs[:RAM] and out.entries==s.entries,'H&S return delta/ownership differs')
        live_aliases(h.original,h.selector,after.flash,candidate,prepared_boarded=True)
        verify_live(self.trainer,HNS,after.flash,candidate[:RAM],h2)
        new={**fl,HNS:after.flash};self._validate(out,new);self._validate_bag(out,new,bag_next)
        return sha,out,new,bag_next,candidate
    def publish_hns_after_ghost(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_hns_after_ghost(raw,oam)
        require(staged==candidate,'native H&S return readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale H&S return owner')
            return self._write_locked(out,new,bag)
    def ordinary_second_hns_save(self,saved,stable_save):
        with self._lock():
            s,fl,sha,bag=self._read_joint();require(s.active==HNS and s.generation==23 and flash(saved)==flash(stable_save),'stable actual H&S Save required')
            c=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[HNS],raw))
            require(b.generation==a.generation+1 and b.party==a.party and b.storage==a.storage and
                    struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(23,14,0,0),'ordinary H&S return save ownership differs')
            for snap in (saved,stable_save):
                sb1,sb2,pc,_=live_aliases(c.original,c.selector,raw,snap)
                verify_live(self.trainer,HNS,raw,snap[:RAM],sb2)
                require(not plan(b,b,hns_aliases(sb1,pc),snap[:RAM]).changes,'H&S return Save aliases differ')
            out=make(HNS,s.generation+1,s.boxes,s.entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=s.generation+1) if x.world==HNS else x for x in s.caches))
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=out.generation))
    def verify_cold_final_hns(self,cold):
        s,fl,sha,bag=self.recover_joint();require(s.active==HNS and s.generation==24 and flash(cold)==fl[HNS],'cold final H&S owner differs')
        c=self.carts[HNS];n=read(self.profiles[HNS].native,c.original,fl[HNS])
        sb1,sb2,pc,_=live_aliases(c.original,c.selector,fl[HNS],cold)
        verify_live(self.trainer,HNS,fl[HNS],cold[:RAM],sb2)
        require(not plan(n,n,hns_aliases(sb1,pc),cold[:RAM]).changes and n.generation==6 and same_owner(self.trainer,n.party[0])
                and not same_owner(self.trainer,n.boxed[0][1]),'cold final H&S aliases/provenance differs')
        return {'owner':sha,'flash':digest(fl[HNS]),'snapshot':digest(cold),'native_generation':n.generation}

    def prepare_rr_after_three(self,raw):
        """Exact R133 gen24, real same-host prior RR→Ghost departure."""
        s,fl,sha,bag=self.recover_joint()
        require(s.active==HNS and s.generation==24 and sha=='31e315b3857d30a039e36343c0a63c8c055362963b2b024febf6efbce38f9d31'
                and raw['rr-frozen']==raw['rr-departure'] and raw['gg-frozen']==raw['gg-departure']
                and digest(raw['rr-frozen'])=='f47117dae42b5071af2a918400806e01e94cad3c1d955f59587dcb926bcf6827'
                and digest(raw['gg-frozen'])=='4072ccd765c173c01582b2f0a21d8e431b4047269a896276983bfa38aeea74d7'
                and digest(raw['hns-request'])=='91cd26b249ce6714239d680245f2e2cde684a58fc77b03c457fc3bab4560391f'
                and all(flash(raw[k])==fl[w] for k,w in (('hns-request',HNS),('rr-frozen',RR),('gg-frozen',GG))),
                'exact R133 same-host earlier RR departure and sealed owner required')
        h,r,g=(self.carts[w] for w in (HNS,RR,GG));hs=raw['hns-request'];rs=raw['rr-frozen']
        sb1,sb2,pc,_=live_aliases(h.original,h.selector,fl[HNS],hs,prepared_boarded=True,selected_route=6)
        verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],sb2)
        hn=read(self.profiles[HNS].native,h.original,fl[HNS])
        require(not plan(hn,hn,hns_aliases(sb1,pc),hs[:RAM]).changes,'H&S source live card aliases differ')
        for w,snap in ((RR,rs),(GG,raw['gg-frozen'])):
            verify_live(self.trainer,w,fl[w],snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
            self.verify_bag_snapshot(w,snap,portal=True)
        # Prior selected peer is Ghost(3), never the current H&S source.
        aliases=portal_aliases(self,RR,FrozenSnapshot(rs,r.selector),boarded=True,selected=3)
        p=self.profiles[RR].native;before=read(p,r.original,fl[RR])
        provisional=make(RR,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=rr.named_stage(provisional,p,s.cache(RR).page,self.bindings,r.original,before)
        after=read(p,r.original,prepared.staged);out=rr.named_commit(provisional,p,prepared,self.bindings,r.original,before,after)
        bag_next=hns_depart(h.original,fl[HNS],bag,s.generation,region(RR).PROFILE)
        _,witness=self._bag_witness(RR,rs)
        bag_only,bp=pair_bag_plan(RR,r.original,before.flash,bag_next,witness,
                                  expected_sha=digest(before.flash),expected_save_generation=before.generation,
                                  allow_pc_selector=True,portal=True,allow_selector_portal=True,compact_shared=True)
        final=region(RR).rewrite(r.original,after.flash,bag_next,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True)
        n=read(p,r.original,final)
        require(region(RR).capture(r.original,final)==region(RR).capture(r.original,bag_only)
                and n.party==after.party and n.storage==after.storage and n.generation==after.generation and out.entries==s.entries,
                'native three-world RR circuit projection differs')
        d=compose(plan(before,after,aliases,rs[:RAM]),tuple(Change(*c) for c in bp.changes));ew=apply_bytes(d,rs[:RAM])
        candidate=ew+rs[RAM:RAM+IWRAM]+final+rs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==rs[:RAM],'RR circuit rollback differs')
        self.verify_bag_snapshot(RR,candidate,portal=True)
        verify_live(self.trainer,RR,final,candidate[:RAM],struct.unpack_from('<I',candidate,RAM+0x500c)[0])
        out=make(RR,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==RR else x for x in out.caches))
        new={**fl,RR:final};self._validate(out,new);self._validate_bag(out,new,bag_next)
        return sha,out,new,bag_next,candidate
    def publish_rr_after_three(self,raw,staged):
        old,out,new,bag,candidate=self.prepare_rr_after_three(raw)
        require(staged==candidate,'actual RR circuit readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale RR circuit owner')
            return self._write_locked(out,new,bag)
    def ordinary_rr_circuit_save(self,saved,stable_save):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(s.active==RR and s.generation==25 and flash(saved)==flash(stable_save),'stable actual RR circuit Save required')
            c=self.carts[RR];p=self.profiles[RR].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[RR],raw))
            require(b.generation==a.generation+1 and b.party==a.party and b.storage==a.storage
                    and struct.unpack_from('<hhBB',raw,b.sections[1])==(20,14,3,0),'actual RR circuit Save position or ownership differs')
            for snap in (saved,stable_save):
                verify_live(self.trainer,RR,raw,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
                self.verify_bag_snapshot(RR,snap)
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                require(not plan(b,b,Aliases(sb,pc),snap[:RAM]).changes,'ordinary RR circuit Save aliases differ')
            out=make(RR,s.generation+1,s.boxes,s.entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=s.generation+1) if x.world==RR else x for x in s.caches))
            return self._write_locked(out,{**fl,RR:raw},replace(bag,generation=out.generation))
    def verify_cold_circuit_rr(self,cold):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==RR and s.generation==26 and flash(cold)==fl[RR],'cold completed circuit RR owner differs')
        c=self.carts[RR];n=read(self.profiles[RR].native,c.original,fl[RR])
        sb,pc=struct.unpack_from('<I',cold,RAM+0x5008)[0],struct.unpack_from('<I',cold,RAM+0x5010)[0]
        verify_live(self.trainer,RR,fl[RR],cold[:RAM],struct.unpack_from('<I',cold,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,cold)
        require(not plan(n,n,Aliases(sb,pc),cold[:RAM]).changes and n.generation==11 and same_owner(self.trainer,n.party[0])
                and not same_owner(self.trainer,n.boxed[0][1]),'native completed circuit cold aliases or provenance differs')
        return {'owner':sha,'flash':digest(fl[RR]),'snapshot':digest(cold),'native_generation':n.generation}
