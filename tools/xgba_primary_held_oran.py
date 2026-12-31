"""R174 actual harvested H&S Oran Berry, explicit RR native held effect lane."""
from xgba_primary_hns_crossworld_spiritle_withdrawal import *
from xgba_primary_held_potion import rr_equip,live_hns_items
from xgba_tardis_joint_held import equip_ghost
from xgba_native_held_effects import review_hns_oran_berry
from xgba_shared_item_catalogue import normalized_name,text
from xgba_rr_shared_pc_named import named_stage,named_commit
from regional_bag import reconcile as bag_reconcile
import xgba_tardis_hns_bag as hb
import xgba_tardis_rr_bag as rb

GEN79='ce8ac6405a25ad6a9f893f5b4513f2918427f0fcb997db67ea52a56d6bd2e71f'
HNS_HELD=520;RR_HELD=139
LOCAL_ORAN=(('berries',520,4),*LOCAL)
SOURCE_FLASH='5396e69ca045f6f4254bf46fb454e431c1165c7de340acfc1b7cb5b5ad90bab5'
SOURCE_RECEIPTS=('54a618ea4570483f000bbd15249381d9e0014034324e5feafa5cd4f647dbf0af','fd06f157e2f6b4e9c2e6c39cfeccea67ac6814bdceae799a96e934505979ac28','0583f3d18ac9da7df422605c573c0e976e69dd95d658cdce6191b395719a2dd4','ba846d32bd05fe976b38d7317ae82fcf9fa19fb932a358445dd5cc91e7876864','c2c3153a804144abbc641d36166bb3e1193261b882a54a20249bfad763bdd9b5','220b43c9f434be72a93de4e9ee4e521df7de2cb6806a0a22ffa91393b2ef5633','8db09991a79e1e32770ae22eb204f2b7c4a5a69437b95d2f39bd46cdeda415a1','83abf3a087c1c2b82b0dc66a475981180254ef852b6d20c72ebc8e074bec8103')

def item_receipt(h,r):
    hh=review_hns_oran_berry(h);rb.validate_rom(r);rrow=r[rb.BASE+44*RR_HELD:rb.BASE+44*(RR_HELD+1)];desc=text(r,u32(rrow,20),512)
    require(digest(rrow)=='dd87a7c91e774c4f5390e99862b7b24556de34d47068ddb34d9c1988c914ef17' and digest(desc)=='02d88389b747665a20eda30425b931bdec5dc0e8e5869c294db572cab1d56140' and normalized_name(rrow[:14])=='ORANBERRY' and u16(rrow,14)==139 and tuple(rrow[18:20])==(1,10) and rrow[26]==5 and (hh['native_hold_effect'],hh['native_hold_parameter'])==(1,10),'exact reviewed Oran origin/destination rows differ')
    return dict(mon=STARTER_UID,item='held:ORAN_BERRY',policy='consume-on-native-heal',qty=1,harvested=5,regional_remaining=4,origin=HNS,native_slots={HNS:HNS_HELD,RR:RR_HELD},rows={HNS:hh['record_sha256'],RR:digest(rrow)},native_hold_effect=1,heal=10,origin_owner=GEN79)

def berries(raw):
    s2,s1=struct.unpack_from('<II',raw,RAM+0x41d4);off,n,_=hb.FIELDS['berries'];key=u16(raw,s2-BASE+hb.KEY)
    return tuple((i,q^key) for i,q in struct.iter_unpack('<HH',raw[s1-BASE+off:s1-BASE+off+n*4]) if i)

class PrimaryHeldOran(PrimaryHnsCrossworldSpiritleWithdrawal):
    def _schema(self):return 'xgba-three-same-player-v34-diagnostic-native-held-oran'
    def _validate(self,s,fl):
        super()._validate(s,fl)
        require(s.active in (HNS,RR) and self.identity['oran_custody']==item_receipt(self.carts[HNS].original,self.carts[RR].original),'held Oran source/route differs')
        n=read(self.profiles[s.active].native,self.carts[s.active].original,fl[s.active]);c=n.party[1]
        require(uid(c)==STARTER_UID and (u16(unpack_record(c)[2]['G'],2) if s.active==HNS else u16(c,34))==({HNS:HNS_HELD,RR:RR_HELD}[s.active]),'held Oran native identity differs')
    def _validate_bag(self,s,fl,bag):
        super()._validate_bag(s,fl,bag);require(bag.shared==ONE_POTION and dict(bag.buckets)[HNS]==LOCAL_ORAN and not dict(bag.buckets)[RR],'Oran held/remaining regional custody differs')
    def travel(self,*a,**k):raise ValueError('unreviewed Oran route')
    def travel_joint(self,*a,**k):raise ValueError('unreviewed Oran route')
    def travel_portal(self,*a,**k):raise ValueError('unreviewed Oran route')
    @classmethod
    def from_native(cls,o,receipts):
        require(type(o)==PrimaryHnsCrossworldSpiritleWithdrawal and tuple(digest(x) for x in receipts)==SOURCE_RECEIPTS,'exact native harvest/Give/Save receipts required')
        cold,tree,harvest,bag_ui,give,portal,partial,stable=receipts;s,fl,sha,bag=o.recover_joint();require((sha,s.active,s.generation,bag.shared)==(GEN79,HNS,79,ONE_POTION),'exact authority required')
        h,r=o.carts[HNS],o.carts[RR];p=o.profiles[HNS].native;a,b=read(p,h.original,fl[HNS]),read(p,h.original,flash(stable));require(digest(b.flash)==SOURCE_FLASH and b.generation==27 and a.generation==26 and b.storage==a.storage and struct.unpack_from('<hhBB',b.flash,b.sections[1]+4)==(23,14,0,0),'actual native source Save differs')
        require(all(flash(x)==a.flash for x in (cold,tree,harvest,bag_ui,give,portal)) and bag_capture(h.original,b.flash)==(ONE_POTION,LOCAL_ORAN) and hns_money(a)==hns_money(b)==2600,'actual harvest/give bag or cash differs')
        require(berries(tree)==() and berries(harvest)==berries(bag_ui)==((HNS_HELD,5),) and berries(give)==berries(portal)==((HNS_HELD,4),),'actual native harvest and Give quantity differs')
        try:read(p,h.original,flash(partial))
        except ValueError as e:require('Newer corrupt or incomplete save bank' in str(e),'unexpected partial source bank')
        else:raise ValueError('partial source native Save accepted')
        tc=tree[0x34764+100:0x34764+200];require(tc==with_friendship_ghost(a.party[1],79) and harvest[0x34764:0x34764+300]==tree[0x34764:0x34764+300] and give[0x34764+100:0x34764+200]==equip_ghost(tc,HNS_HELD)==b.party[1] and portal[0x34764:0x34764+300]==b''.join(b.party),'actual harvest/Give native card differs')
        qb=o.bindings[0];rev=qb.revision(o.quilava_revision);require(b.party[0]==a.party[0]==rev.view(HNS).parties[0] and qb.rank(rev.number)==70,'unrelated Quilava changed')
        st=o.starter;prev=st.revision(11);hh=equip_ghost(with_friendship_ghost(prev.canonical,79),HNS_HELD);rr=rr_equip(with_friendship_rr(prev.view(RR).parties[0],79),RR_HELD);require(b.party[1]==hh,'native Oran card differs');st=replace(st,revisions=(*st.revisions,Revision(12,hh,(View(HNS,(hh,),None),View(RR,(rr,),None)))))
        sp=o.spiritile;prev=sp.revision(6);g=with_friendship_ghost(prev.canonical,74);hh=with_friendship_ghost(prev.view(HNS).parties[0],74);rr=with_friendship_rr(prev.view(RR).parties[0],74);require(b.party[2]==hh and u16(hh,86)==19 and unpack_record(g)[2]['A'][8]==rr[52]==31,'unrelated Spiritle walking changed');sp=replace(sp,revisions=(*sp.revisions,Revision(7,g,(View(GG,(g,),None),View(HNS,(hh,),None),View(RR,(rr,),None)))))
        result=cls.__new__(cls);result.__dict__.update(o.__dict__);result.identity=dict(o.identity);result.starter=st;result.spiritile=sp;result.bindings=(*o.bindings[:-2],st,sp);verify_binding_ots(result.bindings);result.identity['binding_sha']=binding_pin(result.bindings);result.identity['oran_custody']=item_receipt(h.original,r.original)
        sb,s2,pc,_=result.scoped_hns_aliases(b.flash,stable);verify_live(result.trainer,HNS,b.flash,stable[:RAM],s2);require(not plan(b,b,hns_aliases(sb,pc),stable[:RAM]).changes and live_money(stable)==2600,'actual Oran source Save aliases differ')
        out=reconcile_native(s,p,result.bindings,h.original,b,s.generation);require(out.generation==80 and tuple((e.identity,e.position,e.revision) for e in out.entries)==tuple((e.identity,e.position,12 if e.identity==STARTER_UID else 7 if e.identity==SPIRITILE_UID else e.revision) for e in s.entries),'unrelated source canonical mutation')
        next_bag=bag_reconcile(bag,hb.PROFILE,hb.native(h.original,b.flash)[2],s.generation);require(next_bag.shared==ONE_POTION and dict(next_bag.buckets)[HNS]==LOCAL_ORAN and all(dict(next_bag.buckets)[w]==dict(bag.buckets)[w] for w in (RR,GG)),'regional unused berries differ')
        with o._lock():require(o._read_joint()[2]==GEN79,'stale source clone');sha=result._write_locked(out,{**fl,HNS:b.flash},next_bag)
        return result,sha
    def isolated_rr(self):
        s,fl,_,bag=self.recover_joint();require(s.active==HNS and s.generation==80,'held Oran source owner80 required')
        r=self.carts[RR];p=self.profiles[RR].native;before=read(p,r.original,fl[RR]);prov=make(RR,s.generation,s.boxes,s.entries,self.bindings,s.caches);stage=named_stage(prov,p,s.cache(RR).page,self.bindings,r.original,before);after=read(p,r.original,stage.staged);out=named_commit(prov,p,stage,self.bindings,r.original,before,after)
        next_bag=hb.stage_depart(self.carts[HNS].original,fl[HNS],bag,s.generation,rb.PROFILE);raw=rb.rewrite(r.original,after.flash,next_bag,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True);b=read(p,r.original,raw)
        require(b.party==(self.bindings[0].revision(self.quilava_revision).view(RR).parties[0],self.starter.revision(12).view(RR).parties[0],self.spiritile.revision(7).view(RR).parties[0]) and b.boxed==before.boxed[1:] and out.entries==s.entries and not stage.window.escrow and rb.capture(r.original,raw)==(ONE_POTION,dict(bag.buckets)[RR]) and rr_money(b)==3000,'isolated held Oran target differs')
        return b
    def prepare_rr(self,raw,oam,isolated_cold):
        from xgba_tardis_pair_bag_live import plan as pair_bag_plan
        s,fl,sha,bag=self.recover_joint();require((s.active,s.generation,bag.shared)==(HNS,80,ONE_POTION) and sha=='155e91b26257eddf972153787bf08060f6075208ec47afcd8cb2b493738b98c6','exact held source owner80 required')
        h,r,g=(self.carts[w] for w in (HNS,RR,GG));hs,rs,gs=(raw[k] for k in ('hns-request','rr-frozen','gg-frozen'))
        require(tuple(digest(x) for x in (hs,rs,gs))==('0a5c047ec54dfd1cc80e037092808aadca29f80163889a987f84e1354196eba4','59bbab9466285f3980544dce84feff716d814f211500bc7eeb26bea3fbb3a078','36746174208d92be87194da53e9bb78237d380f74a77ebb756a7910c4617740c') and rs==raw['rr-boarded'] and gs==raw['gg-before'] and all(flash(raw[k])==fl[w] for k,w in (('hns-request',HNS),('rr-frozen',RR),('gg-frozen',GG))),'actual frozen resident peer mismatch')
        require(verify_oam(self.base_hns.selector,*oam)>=0,'actual native H&S portal OAM mismatch')
        sb1,sb2,hpc,_=self.scoped_hns_aliases(fl[HNS],hs,prepared_boarded=True,selected_route=6);verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],sb2)
        hn=read(self.profiles[HNS].native,h.original,fl[HNS]);require(not plan(hn,hn,hns_aliases(sb1,hpc),hs[:RAM]).changes and hns_money(hn)==live_money(hs)==2600,'H&S held source aliases/cash differ')
        gn=read(self.profiles[GG].native,g.original,fl[GG]);verify_live(self.trainer,GG,fl[GG],gs[:RAM],struct.unpack_from('<I',gs,RAM+0x500c)[0]);self.verify_bag_snapshot(GG,gs)
        sb,pc=struct.unpack_from('<I',gs,RAM+0x5008)[0],struct.unpack_from('<I',gs,RAM+0x5010)[0];require(not plan(gn,gn,Aliases(sb,pc),gs[:RAM]).changes,'dormant Ghost aliases differ')
        verify_live(self.trainer,RR,fl[RR],rs[:RAM],struct.unpack_from('<I',rs,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,rs,portal=True);alias=portal_aliases(self,RR,FrozenSnapshot(rs,r.selector),boarded=True)
        p=self.profiles[RR].native;before=read(p,r.original,fl[RR]);provisional=make(RR,s.generation,s.boxes,s.entries,self.bindings,s.caches);prepared=named_stage(provisional,p,s.cache(RR).page,self.bindings,r.original,before);after=read(p,r.original,prepared.staged);out=named_commit(provisional,p,prepared,self.bindings,r.original,before,after)
        next_bag=hb.stage_depart(h.original,fl[HNS],bag,s.generation,rb.PROFILE);_,witness=self._bag_witness(RR,rs)
        bag_only,bp=pair_bag_plan(RR,r.original,before.flash,next_bag,witness,expected_sha=digest(before.flash),expected_save_generation=before.generation,allow_pc_selector=True,portal=True,allow_selector_portal=True,compact_shared=True,allow_common_rr=True)
        final=rb.rewrite(r.original,after.flash,next_bag,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True);n=read(p,r.original,final)
        iso=self.isolated_rr();require(n==iso and digest(final)=='d8c166d5c987af698642419580a0f51a365a8b5800fa04044f3daa7155844e5a' and digest(isolated_cold)=='6d942b25760786214ec45394921ca09212f6b2ed8b81d70d118c809bbd112087' and flash(isolated_cold)==final,'actual independent native held RR cold receipt differs')
        isp=struct.unpack_from('<I',isolated_cold,RAM+0x5010)[0]-BASE
        require(isolated_cold[0x24029]==3 and isolated_cold[0x24284:0x24284+300]==b''.join(n.party) and isolated_cold[isp:isp+len(n.storage)]==n.storage,'actual native isolated held aliases differ')
        require(n.party==after.party and n.storage==after.storage and n.boxed==before.boxed[1:] and rb.capture(r.original,final)==rb.capture(r.original,bag_only)==(ONE_POTION,dict(bag.buckets)[RR]) and rr_money(n)==rr_money(before)==3000 and out.entries==s.entries and next_bag.buckets==bag.buckets,'held RR target changed unrelated custody')
        d=compose(plan(before,after,alias,rs[:RAM]),tuple(Change(*c) for c in bp.changes));ew=apply_bytes(d,rs[:RAM]);candidate=ew+rs[RAM:RAM+IWRAM]+final+rs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==rs[:RAM],'native held destination reversible projection failed');self.verify_bag_snapshot(RR,candidate,portal=True);verify_live(self.trainer,RR,final,candidate[:RAM],struct.unpack_from('<I',candidate,RAM+0x500c)[0]);require(rr_live_money(candidate)==3000,'RR local cash differs')
        out=make(RR,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==RR else x for x in out.caches));new={**fl,RR:final};self._validate(out,new);self._validate_bag(out,new,next_bag)
        return sha,out,new,next_bag,candidate
    def publish_rr(self,raw,oam,isolated_cold,staged):
        old,out,new,bag,candidate=self.prepare_rr(raw,oam,isolated_cold);require(staged==candidate and digest(staged)=='8939a35e74f24bf8e3443a54a9a53a4e9bb7017db1f4cfd4fe4e5a76c9782c33','actual native staged held readback differs')
        with self._lock():require(self._read_joint()[2]==old,'stale held owner');return self._write_locked(out,new,bag)

GEN81='2b35969b11ab859ce121994d5c4216caa2643083efd58ca304307eade714cfd6'
FINAL_FLASH='833ee5d60ce9645c54c983de40bf2011325749a744b04d1d161b3b8b19f02088'
BATTLE_RECEIPTS=('5ba1d889a6da12dbad25b9fb821378b9d1803b3c204b24048bd9a44e11159097','bc587b19e8b09ab1be694981c22b8fa7ebc0e2a448977968dbe2dcba13e40bf9','c29af1b21321a988ac345706a30d300324f81e163fb5dccbdc39bbdc607a7ee1','f2beea5b0029b2fee1221c269ed09af4e8db707fcc6f49ad213d880562fb4b0a','58e70ccda23905b4e5e0d58f990e65604da1e19bc2c7315a87daa4299fa6ae4c','0a9f3c11102977cadb7363ecf90ba3bf3bf3f95b6abc8c7f3b69f7fabd574ece')
PARTIAL_RECEIPTS=('447f60c4fdbffb05f7c40828dc2b3a495e0665ff52c73f1c5e1556ed6143ec49','dfd7cdd801bbe5119ab649fb9a4a15552d5c67874fcc06e2d5d1a4e4fb2f07dd','c789e4f3b86e59213643c46bdfbdabce188c7867b37f3ac5882b555143917142')

class PrimaryConsumedOran(PrimaryHeldOran):
    """Exact native automatic held healing; no other route authorized."""
    def _schema(self):return 'xgba-three-same-player-v35-native-held-oran-consumed'
    def _validate(self,s,fl):
        PrimaryHnsCrossworldSpiritleWithdrawal._validate(self,s,fl)
        require(s.active==RR and s.generation==82 and self.identity['oran_custody']==dict(receipt=item_receipt(self.carts[HNS].original,self.carts[RR].original),status='consumed-native-heal',generation=82),'closed Oran custody differs')
        c=read(self.profiles[RR].native,self.carts[RR].original,fl[RR]).party[1]
        require(uid(c)==STARTER_UID and u16(c,34)==0 and u16(c,86)==19 and c[53]==30,'closed native heal state differs')
    @classmethod
    def from_battle(cls,o,receipts,partials,peers):
        from xgba_tardis_party import pack_record
        require(type(o)==PrimaryHeldOran and tuple(digest(x) for x in receipts)==BATTLE_RECEIPTS and tuple(digest(x) for x in partials)==PARTIAL_RECEIPTS,'exact native battle/save/cold receipts required')
        arrival,low,heal,consumed,stable,cold=receipts;hs,gg=peers
        s,fl,old,bag=o.recover_joint();require((old,s.active,s.generation,bag.shared)==(GEN81,RR,81,ONE_POTION) and all(flash(x)==fl[RR] for x in (arrival,low,heal,consumed)) and flash(hs)==fl[HNS] and flash(gg)==fl[GG] and flash(stable)==flash(cold) and digest(flash(stable))==FINAL_FLASH,'actual battle owner or frozen peers differ')
        r=o.carts[RR];p=o.profiles[RR].native;a,b=(read(p,r.original,v) for v in (fl[RR],flash(stable)))
        for raw in partials:
            try:read(p,r.original,flash(raw))
            except ValueError as e:require(str(e)=='Newer corrupt or incomplete save bank refused','unexpected partial bank error')
            else:raise ValueError('partial RR Save accepted')
        cards=[x[0x24284+100:0x24284+200] for x in (low,heal,consumed)]
        require(tuple((uid(c),u16(c,86),u16(c,34),c[53]) for c in cards)==((STARTER_UID,9,139,30),(STARTER_UID,19,139,30),(STARTER_UID,19,0,30)),'native automatic heal/consume effect differs')
        require(a.generation==21 and b.generation==22 and a.storage==b.storage and a.party[0]==b.party[0] and a.party[2]==b.party[2] and tuple((i,x,y) for i,(x,y) in enumerate(zip(a.party[1],b.party[1])) if x!=y)==((34,139,0),(41,79,80),(53,40,30)) and all(rr_money(n)==3000 and rb.capture(r.original,n.flash)==(ONE_POTION,dict(bag.buckets)[RR]) for n in (a,b)),'unrelated native battle mutation')
        for raw,n in ((arrival,a),(stable,b),(cold,b)):
            sb,pc=struct.unpack_from('<I',raw,RAM+0x5008)[0],struct.unpack_from('<I',raw,RAM+0x5010)[0];verify_live(o.trainer,RR,n.flash,raw[:RAM],struct.unpack_from('<I',raw,RAM+0x500c)[0]);o.verify_bag_snapshot(RR,raw);require(not plan(n,n,Aliases(sb,pc,storage_size=p.storage_size),raw[:RAM]).changes and rr_live_money(raw)==3000,'native battle save aliases differ')
        require_boxed_departure(r.original,b.flash,stable[:RAM])
        st=o.starter;prev=st.revision(12);h=equip_ghost(with_friendship_ghost(prev.canonical,80),0);_,_,blocks=unpack_record(h);aa=bytearray(blocks['A']);require(aa[9]==40,'canonical Growl PP differs');aa[9]=30;h=pack_record(h[:32],{**blocks,'A':bytes(aa)},h[80:])
        require(u16(h,86)==19 and u16(unpack_record(h)[2]['G'],2)==0 and unpack_record(h)[2]['A'][9]==30,'closed canonical heal differs')
        st=replace(st,revisions=(*st.revisions,Revision(13,h,(View(HNS,(h,),None),View(RR,(b.party[1],),None)))))
        result=cls.__new__(cls);result.__dict__.update(o.__dict__);result.identity=dict(o.identity);result.starter=st;result.bindings=(*o.bindings[:-2],st,o.spiritile);verify_binding_ots(result.bindings);result.identity['binding_sha']=binding_pin(result.bindings);result.identity['oran_custody']=dict(receipt=o.identity['oran_custody'],status='consumed-native-heal',generation=82)
        out=reconcile_native(s,p,result.bindings,r.original,b,s.generation);require(out.generation==82 and tuple((e.identity,e.position,e.revision) for e in out.entries)==tuple((e.identity,e.position,13 if e.identity==STARTER_UID else e.revision) for e in s.entries),'unrelated canonical battle mutation')
        next_bag=bag_reconcile(bag,rb.PROFILE,rb.native(r.original,b.flash)[2],s.generation);require(next_bag.shared==ONE_POTION and next_bag.buckets==bag.buckets,'unrelated bag battle mutation')
        with o._lock():require(o._read_joint()[2]==GEN81,'stale diagnostic clone');sha=result._write_locked(out,{**fl,RR:b.flash},next_bag)
        return result,sha
