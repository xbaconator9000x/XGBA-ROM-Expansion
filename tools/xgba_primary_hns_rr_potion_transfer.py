"""R161 exact native H&S source portal and isolated RR damage/HP codec review."""
from xgba_primary_hns_potion_purchase import *
from xgba_tardis_pair_bag_live import plan as pair_bag_plan
from xgba_tardis_hns_bag import stage_depart as hns_depart

GEN72='59e676ce4361e706d5f22574be820167910d955c7304d5d44d991fb5b0e9ac5b'
PORTAL_RECEIPTS=('a10a311cf0e7d4c9c7e6f2ea24652fcee83dea4464b34bd09fd92d88a43b2034','633dd1fdc3bacfbe750b712dca0b55391a1c29bef239c7e52dbcc2bfbb674878','04c09d90d358fbbdd15c10f9e690d13019d88146a5940d7e4e719fe438a41741')
PORTAL_FLASH='78c748f3931305ba09c2c6e8aead81f808972bb99da7e8d8da82d8ad4d9e4858'

class PrimaryHnsRrPotionTransfer(PrimaryHnsPotionPurchase):
    @classmethod
    def from_portal(cls,o,stable):
        require(type(o)==PrimaryHnsPotionPurchase and digest(stable)==PORTAL_RECEIPTS[-1] and digest(flash(stable))==PORTAL_FLASH,'exact real native return-to-portal Save required')
        h=o.carts[HNS];actual=read(o.profiles[HNS].native,h.original,flash(stable));st=o.starter;prev=st.revision(9)
        c=actual.party[1];require(c==with_friendship_ghost(prev.canonical,78) and unpack_record(prev.canonical)[2]['G'][9]==77,'unreviewed ordinary portal walking change')
        # Exact RR party ABI differs from H&S but has the same current HP
        # field. Preserve all other reviewed native bytes; no boxed conversion.
        rr=bytearray(with_friendship_rr(st.revision(8).view(RR).parties[0],78));require(u16(rr,86)==u16(rr,88)==19,'exact prior RR healthy Chikorita required');rr[86]=16;rr=bytes(rr)
        st=replace(st,revisions=(*st.revisions,Revision(10,c,(View(HNS,(c,),None),View(RR,(rr,),None)))))
        sp=o.spiritile;old=sp.revision(4);cur=sp.revision(6);sr=bytearray(with_friendship_rr(old.view(RR).parties[0],73))
        require(u16(sr,86)==14 and u16(sr,88)==19 and cur.canonical==with_friendship_ghost(observed_ghost_withdrawal_hp(old.canonical,sp.revision(5).canonical),73),'exact healed current Spiritle canonical required');sr[86]=19;sr=bytes(sr)
        sp=replace(sp,revisions=tuple(replace(v,views=(*v.views,View(RR,(sr,),None))) if v.number==6 else v for v in sp.revisions))
        result=cls.__new__(cls);result.__dict__.update(o.__dict__);result.identity=dict(o.identity);result.starter=st;result.spiritile=sp;result.bindings=(*o.bindings[:-2],st,sp);verify_binding_ots(result.bindings);result.identity['binding_sha']=binding_pin(result.bindings);result.identity['primary_hns_rr_potion_origin']=GEN72
        return result
    def _schema(self):return 'xgba-three-same-player-v29-primary-hns-rr-potion-transfer'
    def _review_source(self,o,partial,saved,stable):
        require(type(o)==PrimaryHnsPotionPurchase and o.path==self.path and o.carts==self.carts and o.trainer==self.trainer,'exact prior native purchase owner required')
        require(tuple(digest(x) for x in (partial,saved,stable))==PORTAL_RECEIPTS and flash(saved)==flash(stable) and digest(flash(stable))==PORTAL_FLASH,'exact actual native H&S portal walk Save required')
        s,fl,sha,bag=o._read_joint();require((sha,s.active,s.generation,bag.shared)==(GEN72,HNS,72,TWO_POTIONS),'exact immutable primary gen72 required')
        h=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(stable);a,b=(read(p,h.original,v) for v in (fl[HNS],raw))
        try:read(p,h.original,flash(partial))
        except ValueError as e:require('Newer corrupt or incomplete save bank' in str(e),'unexpected native partial bank error')
        else:raise ValueError('partial H&S bank accepted')
        require(a.generation==24 and b.generation==25 and a.storage==b.storage and a.party[0]==b.party[0] and a.party[2]==b.party[2] and b.party[1]==self.starter.revision(10).canonical and all(hns_money(n)==2600 and bag_capture(h.original,n.flash)==(TWO_POTIONS,LOCAL) for n in (a,b)) and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(23,14,0,0),'actual return-to-portal native state differs')
        for snap in (saved,stable):
            sb,s2,pc,_=self.scoped_hns_aliases(raw,snap);verify_live(self.trainer,HNS,raw,snap[:RAM],s2);require(not plan(b,b,hns_aliases(sb,pc),snap[:RAM]).changes and live_money(snap)==2600,'actual native portal aliases differ')
        out=reconcile_native(s,p,self.bindings,h.original,b,s.generation);require(out.generation==73 and tuple((e.identity,e.position,e.revision) for e in out.entries)==tuple((e.identity,e.position,10 if e.identity==STARTER_UID else e.revision) for e in s.entries),'unrelated canonical portal walk mutation')
        return out,{**fl,HNS:raw},replace(bag,generation=73)
    def prepare_isolated_rr(self,o,partial,saved,stable):
        from xgba_rr_shared_pc_named import named_stage,named_commit
        with o._lock():
            s,fl,bag=self._review_source(o,partial,saved,stable)
            c=self.carts[RR];p=self.profiles[RR].native;before=read(p,c.original,fl[RR]);provisional=make(RR,s.generation,s.boxes,s.entries,self.bindings,s.caches)
            prepared=named_stage(provisional,p,s.cache(RR).page,self.bindings,c.original,before);after=read(p,c.original,prepared.staged);out=named_commit(provisional,p,prepared,self.bindings,c.original,before,after)
            next_bag=hns_depart(self.carts[HNS].original,fl[HNS],bag,s.generation,region(RR).PROFILE)
            raw=region(RR).rewrite(c.original,after.flash,next_bag,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True);b=read(p,c.original,raw)
            require(out.entries==s.entries and b.party==(self.bindings[0].revision(self.quilava_revision).view(RR).parties[0],self.starter.revision(10).view(RR).parties[0],self.spiritile.revision(6).view(RR).parties[0]) and b.storage==before.storage and region(RR).capture(c.original,raw)==(TWO_POTIONS,dict(bag.buckets)[RR]) and o._read_joint()[2]==GEN72,'isolated native RR candidate changed unrelated custody')
            return b
    def ordinary_hns_portal(self,o,partial,saved,stable,cold):
        iso=self.prepare_isolated_rr(o,partial,saved,stable)
        require(digest(cold)=='e7aefebb0a2af441d20338d4be6d59dabd388d93e821c1b5218049593e476891' and flash(cold)==iso.flash and digest(iso.flash)=='d98474fe7765ddd1ab7ad3f7c587d3ee9e801dd70c13d887da6709dae546bdc1','exact actual isolated native RR review required')
        sb,pc=struct.unpack_from('<I',cold,RAM+0x5008)[0],struct.unpack_from('<I',cold,RAM+0x5010)[0];verify_live(self.trainer,RR,iso.flash,cold[:RAM],struct.unpack_from('<I',cold,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,cold)
        require(not plan(iso,iso,Aliases(sb,pc,storage_size=iso.profile.storage_size),cold[:RAM]).changes and u16(iso.party[1],86)==16 and u16(iso.party[2],86)==19,'actual native isolated RR HP/party/PC aliases differ')
        with o._lock():
            s,fl,bag=self._review_source(o,partial,saved,stable)
            return self._write_locked(s,fl,bag)
    def prepare_rr_potion(self,raw,oam):
        from xgba_rr_shared_pc_named import named_stage,named_commit
        s,fl,sha,bag=self.recover_joint()
        require(tuple(digest(raw[k]) for k in ('hns-request','rr-frozen','gg-frozen'))==('925b95e8563a67d55859c8cbd95d5ecfd8aa3094397bd3216c2cef254c58aa91','be12f60a5d22d157d51f90ba931714a9330a4bf0333ef76bc6c149d0b6f24540','36746174208d92be87194da53e9bb78237d380f74a77ebb756a7910c4617740c'),'exact actual native request and frozen receipts required')
        require((sha,s.active,s.generation,bag.shared)==('6fd2725ab7a2231fb4df1ffbda821fd96aa57ee5f91fb4674eff4332beff06b4',HNS,73,TWO_POTIONS) and raw['rr-frozen']==raw['rr-boarded'] and raw['gg-frozen']==raw['gg-before'] and all(flash(raw[k])==fl[w] for k,w in (('hns-request',HNS),('rr-frozen',RR),('gg-frozen',GG))),'exact native primary frozen peers required')
        h,r,g=(self.carts[w] for w in (HNS,RR,GG));hs,rs,gs=(raw[k] for k in ('hns-request','rr-frozen','gg-frozen'))
        require(verify_oam(self.base_hns.selector,*oam)>=0,'actual H&S short portal anchor differs')
        sb1,sb2,hpc,_=self.scoped_hns_aliases(fl[HNS],hs,prepared_boarded=True,selected_route=6);verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],sb2)
        hn=read(self.profiles[HNS].native,h.original,fl[HNS]);require(not plan(hn,hn,hns_aliases(sb1,hpc),hs[:RAM]).changes and hns_money(hn)==live_money(hs)==2600,'H&S actual source custody or cash differs')
        gn=read(self.profiles[GG].native,g.original,fl[GG]);verify_live(self.trainer,GG,fl[GG],gs[:RAM],struct.unpack_from('<I',gs,RAM+0x500c)[0]);self.verify_bag_snapshot(GG,gs)
        sb,pc=struct.unpack_from('<I',gs,RAM+0x5008)[0],struct.unpack_from('<I',gs,RAM+0x5010)[0];require(not plan(gn,gn,Aliases(sb,pc),gs[:RAM]).changes,'dormant Ghost aliases differ')
        verify_live(self.trainer,RR,fl[RR],rs[:RAM],struct.unpack_from('<I',rs,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,rs,portal=True);alias=portal_aliases(self,RR,FrozenSnapshot(rs,r.selector),boarded=True)
        p=self.profiles[RR].native;before=read(p,r.original,fl[RR]);provisional=make(RR,s.generation,s.boxes,s.entries,self.bindings,s.caches);prepared=named_stage(provisional,p,s.cache(RR).page,self.bindings,r.original,before);after=read(p,r.original,prepared.staged);out=named_commit(provisional,p,prepared,self.bindings,r.original,before,after)
        next_bag=hns_depart(h.original,fl[HNS],bag,s.generation,region(RR).PROFILE);_,witness=self._bag_witness(RR,rs)
        bag_only,bp=pair_bag_plan(RR,r.original,before.flash,next_bag,witness,expected_sha=digest(before.flash),expected_save_generation=before.generation,allow_pc_selector=True,portal=True,allow_selector_portal=True,compact_shared=True,allow_common_rr=True)
        final=region(RR).rewrite(r.original,after.flash,next_bag,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True);n=read(p,r.original,final)
        require(digest(final)=='d98474fe7765ddd1ab7ad3f7c587d3ee9e801dd70c13d887da6709dae546bdc1' and n.party==after.party and n.storage==before.storage==after.storage and rr_money(n)==rr_money(before)==3000 and region(RR).capture(r.original,final)==region(RR).capture(r.original,bag_only)==(TWO_POTIONS,dict(bag.buckets)[RR]) and next_bag.buckets==bag.buckets and out.entries==s.entries,'actual native RR destination differs from reviewed isolated candidate')
        d=compose(plan(before,after,alias,rs[:RAM]),tuple(Change(*c) for c in bp.changes));ew=apply_bytes(d,rs[:RAM]);candidate=ew+rs[RAM:RAM+IWRAM]+final+rs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==rs[:RAM],'actual native RR reversible projection failed');self.verify_bag_snapshot(RR,candidate,portal=True);verify_live(self.trainer,RR,final,candidate[:RAM],struct.unpack_from('<I',candidate,RAM+0x500c)[0]);require(rr_live_money(candidate)==3000,'native RR cash must remain regional and unchanged')
        out=make(RR,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==RR else x for x in out.caches));new={**fl,RR:final};self._validate(out,new);self._validate_bag(out,new,next_bag)
        return sha,out,new,next_bag,candidate
    def publish_rr_potion(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_rr_potion(raw,oam);require(staged==candidate and digest(staged)=='9e24cab3665cf13cee427cf420a76dc8f3534ec83188d5bae757e2422dfac5ce','actual native RR staged readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale primary RR owner');return self._write_locked(out,new,bag)

def rr_money(n):return u32(n.flash,n.sections[1]+0x290)^u32(n.flash,n.sections[0]+0xf20)
def rr_live_money(snap):
    sb1,sb2=struct.unpack_from('<II',snap,RAM+0x5008);require(BASE<=sb1<BASE+RAM-0x3d68 and BASE<=sb2<BASE+RAM-0xf24,'unreviewed RR cash aliases');return u32(snap,sb1-BASE+0x290)^u32(snap,sb2-BASE+0xf20)
