"""R163 current RR 58-byte boxed Spiritle → H&S 80-byte native box."""
from xgba_primary_rr_spiritle_boxed import *
from xgba_tardis_hns_bag import rewrite as hns_bag_rewrite

GEN76='44bfec55716404234eae2964b3b0a1c1fd081f493f7fa7210803895fec8896a2'
RR_PORTAL_FLASH='ddb463e38512527f116013481acd16d4a5808a042e90d77276e0e1772b59ca6c'
RR_PORTAL_RECEIPTS=('3f654f9281806492b3528e6798a0682511a80d9b411395bd161c15b1489ac033','776880755490dc401024d2e2f274a1faa79cca996142b8db61ca4ff11cfebbb6','ea8f1fd4a18828cc692fbb118752fc819d440c8c09918d96dcb0bb27280f24b7')

class PrimaryRrHnsBoxedSpiritle(PrimaryRrSpiritleBoxed):
    @classmethod
    def from_portal(cls,o,stable):
        require(type(o)==PrimaryRrSpiritleBoxed and digest(stable)==RR_PORTAL_RECEIPTS[-1] and digest(flash(stable))==RR_PORTAL_FLASH,'exact actual RR portal Save required')
        r=o.carts[RR];n=read(o.profiles[RR].native,r.original,flash(stable));qb=o.bindings[0];old=qb.revision(o.quilava_revision);cur=next(v for v in qb.revisions if qb.rank(v.number)==69)
        require(qb.rank(old.number)==68 and n.party[0]==cur.canonical==with_friendship_rr(old.canonical,69) and all(v.world!=HNS for v in cur.views),'actual native RR portal walking friendship differs')
        q=with_friendship_ghost(old.view(HNS).parties[0],69);qb=replace(qb,revisions=tuple(replace(v,views=(*v.views,View(HNS,(q,),None))) if v.number==cur.number else v for v in qb.revisions))
        # Current canonical HP/PP remain unchanged while boxed. H&S native
        # 80-byte encrypted representation retains current PP unlike RR.
        sp=o.spiritile;rev=sp.revision(6);card=rev.view(HNS).parties[0];box=card[:80]
        require(rev.view(RR).boxed==encode_reviewed_rr_spiritle_box(rev.view(RR).parties[0]) and rev.view(HNS).boxed is None and u16(card,86)==u16(card,88)==19 and u16(card,30)==0 and unpack_record(card)[2]['A'][8]==31 and unpack_record(card)[2]['G'][9]==73,'exact current H&S boxed card semantics required')
        rev=replace(rev,views=tuple(replace(v,boxed=box) if v.world==HNS else v for v in rev.views));sp=replace(sp,revisions=tuple(rev if v.number==6 else v for v in sp.revisions))
        result=cls.__new__(cls);result.__dict__.update(o.__dict__);result.identity=dict(o.identity);result.quilava_revision=cur.number;result.spiritile=sp;result.bindings=(qb,*o.bindings[1:-1],sp);verify_binding_ots(result.bindings);result.identity['binding_sha']=binding_pin(result.bindings);result.identity['primary_rr_hns_boxed_spiritle_origin']=GEN76
        return result
    def _schema(self):return 'xgba-three-same-player-v32-primary-rr-hns-boxed-spiritle'
    def _review_source(self,o,partial,saved,stable):
        require(type(o)==PrimaryRrSpiritleBoxed and o.path==self.path and o.carts==self.carts and o.trainer==self.trainer and tuple(digest(x) for x in (partial,saved,stable))==RR_PORTAL_RECEIPTS and flash(saved)==flash(stable) and digest(flash(stable))==RR_PORTAL_FLASH,'exact prior boxed RR source and actual portal Save required')
        s,fl,sha,bag=o._read_joint();require((sha,s.active,s.generation,bag.shared)==(GEN76,RR,76,ONE_POTION),'exact immutable boxed gen76 required')
        r=self.carts[RR];p=self.profiles[RR].native;raw=flash(stable);a,b=(read(p,r.original,v) for v in (fl[RR],raw))
        try:read(p,r.original,flash(partial))
        except ValueError as e:require('Newer corrupt or incomplete save bank' in str(e),'unexpected incomplete RR bank error')
        else:raise ValueError('partial native RR bank accepted')
        require(a.generation==20 and b.generation==21 and a.storage==b.storage and b.party==(self.bindings[0].revision(self.quilava_revision).view(RR).parties[0],a.party[1]) and all(rr_money(v)==3000 and region(RR).capture(r.original,v.flash)==(ONE_POTION,dict(bag.buckets)[RR]) for v in (a,b)) and struct.unpack_from('<hhBB',raw,b.sections[1])==(20,14,3,0),'actual RR boxed portal custody differs')
        for snap in (saved,stable):
            sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0];verify_live(self.trainer,RR,raw,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,snap);require(not plan(b,b,Aliases(sb,pc,storage_size=p.storage_size),snap[:RAM]).changes and rr_live_money(snap)==3000,'actual boxed RR portal aliases differ')
        require_boxed_departure(r.original,raw,stable[:RAM]);out=reconcile_native(s,p,self.bindings,r.original,b,s.generation)
        require(out.generation==77 and tuple((e.identity,e.position,e.revision) for e in out.entries)==tuple((e.identity,e.position,self.quilava_revision if e.identity==QUILAVA else e.revision) for e in s.entries),'actual RR portal changed other canonical custody')
        return out,{**fl,RR:raw},replace(bag,generation=77)
    def prepare_isolated_hns(self,o,partial,saved,stable):
        with o._lock():
            s,fl,bag=self._review_source(o,partial,saved,stable)
            h=self.carts[HNS];p=self.profiles[HNS].native;before=read(p,h.original,fl[HNS]);provisional=make(HNS,s.generation,s.boxes,s.entries,self.bindings,s.caches);prepared=stage_native(provisional,p,0,self.bindings,h.original,before);after=read(p,h.original,prepared.staged);out=commit_page(provisional,p,prepared,self.bindings,h.original,before,after)
            next_bag=region(RR).stage_depart(self.carts[RR].original,fl[RR],bag,s.generation,HNS_BAG)
            raw=hns_bag_rewrite(h.original,after.flash,next_bag,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True);b=read(p,h.original,raw);box=self.spiritile.revision(6).view(HNS).boxed
            require(b.party==(self.bindings[0].revision(self.quilava_revision).view(HNS).parties[0],self.starter.revision(11).canonical) and b.boxed==((0,box),*before.boxed) and before.storage[4:84]==bytes(80) and b.storage==before.storage[:4]+box+before.storage[84:] and bag_capture(h.original,raw)==(ONE_POTION,LOCAL) and hns_money(b)==2600 and out.entries==s.entries and not prepared.window.escrow and o._read_joint()[2]==GEN76,'isolated current H&S boxed projection changed unrelated custody')
            return b
    def ordinary_rr_portal(self,o,partial,saved,stable,cold):
        iso=self.prepare_isolated_hns(o,partial,saved,stable)
        require(digest(cold)=='0bb2a7f4d3f771d166c4b98b701b39e6ef22a4262d0e2a49b14d056bb0ed1af4' and flash(cold)==iso.flash and digest(iso.flash)=='4ab1d0d292da633ffd8b300ac24dbab6fcd4e43917070fc777bbf430659d4d92','exact actual isolated H&S boxed native review required')
        sb,s2,pc,_=self.scoped_hns_aliases(iso.flash,cold);verify_live(self.trainer,HNS,iso.flash,cold[:RAM],s2);require(not plan(iso,iso,hns_aliases(sb,pc),cold[:RAM]).changes and hns_money(iso)==live_money(cold)==2600 and digest(iso.boxed[0][1])=='9d11b4c3516009a851142488c85fa12d39f5543ceca480fb44b24bfadc24d300','actual isolated native H&S packed card/party/PC aliases differ')
        with o._lock():
            s,fl,bag=self._review_source(o,partial,saved,stable);return self._write_locked(s,fl,bag)
    def prepare_hns_boxed(self,raw,oam):
        s,fl,sha,bag=self.recover_joint();require(tuple(digest(raw[k]) for k in ('rr-request','gg-frozen','hns-frozen'))==('6430d40e090541b2c1301c3d8d9ddc38ad3933a9b2cbf4b197307d746ad95133','36746174208d92be87194da53e9bb78237d380f74a77ebb756a7910c4617740c','2ca0599ada750965066b2c3cb9942488bcf3198ff99cff095a9f7c01171a8091'),'exact actual native frozen request receipts required');require((sha,s.active,s.generation,bag.shared)==('7225c7b90736ecce4243be2e9070f77499a2d191f02348edcb91011c163ebcb8',RR,77,ONE_POTION) and raw['hns-frozen']==raw['hns-boarded'] and raw['gg-frozen']==raw['gg-before'] and all(flash(raw[k])==fl[w] for k,w in (('rr-request',RR),('gg-frozen',GG),('hns-frozen',HNS))),'exact primary boxed native frozen peers required')
        r,h,g=(self.carts[w] for w in (RR,HNS,GG));rs,hs,gs=(raw[k] for k in ('rr-request','hns-frozen','gg-frozen'))
        from xgba_paged_pc_live_rr import FIELD_CB
        from xgba_tardis_pair_bag_live import portal_coords
        rf=FrozenSnapshot(rs,r.selector);require(rf.ram(0x030030f0,8)==FIELD_CB and rf.ram(0x020370b8,4)==struct.pack('<HH',7,14),'actual native RR H&S route scratch differs')
        sb,pc=struct.unpack('<II',rf.ram(0x03005008,4)+rf.ram(0x03005010,4));rn=read(self.profiles[RR].native,r.original,fl[RR]);portal_coords(RR,struct.unpack('<hhBB',rf.ram(sb,6)),struct.unpack_from('<hhBB',fl[RR],rn.sections[1]));verify_live(self.trainer,RR,fl[RR],rs[:RAM],struct.unpack_from('<I',rs,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,rs,portal=True)
        require(not plan(rn,rn,Aliases(sb,pc,storage_size=rn.profile.storage_size),rs[:RAM]).changes and rr_money(rn)==rr_live_money(rs)==3000 and rn.boxed[0][1]==self.spiritile.revision(6).view(RR).boxed,'actual native RR packed custody differs')
        gn=read(self.profiles[GG].native,g.original,fl[GG]);verify_live(self.trainer,GG,fl[GG],gs[:RAM],struct.unpack_from('<I',gs,RAM+0x500c)[0]);self.verify_bag_snapshot(GG,gs);sb,pc=struct.unpack_from('<I',gs,RAM+0x5008)[0],struct.unpack_from('<I',gs,RAM+0x5010)[0];require(not plan(gn,gn,Aliases(sb,pc),gs[:RAM]).changes,'dormant Ghost native aliases differ')
        require(verify_oam(self.base_hns.selector,*oam)>=0,'exact native H&S short target anchor differs');hb,h2,hpc,_=self.scoped_hns_aliases(fl[HNS],hs,prepared_boarded=True);verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],h2)
        p=self.profiles[HNS].native;before=read(p,h.original,fl[HNS]);provisional=make(HNS,s.generation,s.boxes,s.entries,self.bindings,s.caches);prepared=stage_native(provisional,p,0,self.bindings,h.original,before);after=read(p,h.original,prepared.staged);out=commit_page(provisional,p,prepared,self.bindings,h.original,before,after)
        next_bag=region(RR).stage_depart(r.original,fl[RR],bag,s.generation,HNS_BAG);bag_only,bd=live_plan(h.original,self.base_hns.selector,before.flash,hs,next_bag,prepared_boarded=True);final=hns_bag_rewrite(h.original,after.flash,next_bag,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True);n=read(p,h.original,final)
        box=self.spiritile.revision(6).view(HNS).boxed;require(digest(final)=='4ab1d0d292da633ffd8b300ac24dbab6fcd4e43917070fc777bbf430659d4d92' and n.party==after.party and n.boxed==((0,box),*before.boxed) and n.storage==after.storage and n.storage==before.storage[:4]+box+before.storage[84:] and bag_capture(h.original,final)==bag_capture(h.original,bag_only)==(ONE_POTION,LOCAL) and hns_money(n)==2600 and next_bag.buckets==bag.buckets and out.entries==s.entries and not prepared.window.escrow,'actual primary H&S box projection changed custody')
        d=compose(plan(before,after,hns_aliases(hb,hpc),hs[:RAM]),bd);ew=apply_bytes(d,hs[:RAM]);candidate=ew+hs[RAM:RAM+IWRAM]+final+hs[-240*160*3:];require(apply_bytes(d,ew,reverse=True)==hs[:RAM],'actual H&S reversible box projection differs');self.scoped_hns_aliases(final,candidate,prepared_boarded=True);verify_live(self.trainer,HNS,final,candidate[:RAM],h2);require(live_money(candidate)==2600,'actual H&S regional cash differs')
        out=make(HNS,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==HNS else x for x in out.caches));new={**fl,HNS:final};self._validate(out,new);self._validate_bag(out,new,next_bag);return sha,out,new,next_bag,candidate
    def publish_hns_boxed(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_hns_boxed(raw,oam);require(staged==candidate and digest(staged)=='951295e031e13d1da31ca58e18aa36c32d6f7387172a897605dd741e9f2cf191','actual native H&S two-party boxed readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale primary boxed H&S owner');return self._write_locked(out,new,bag)
