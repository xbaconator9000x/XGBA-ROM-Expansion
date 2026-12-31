"""R173 narrow actual native Potion held custody, H&S -> RR only.

A Potion is a known ordinary single-use bag item with no automatic held
battle effect. This witness does not grant any new held battle effect or TM
semantics. While held, its origin receipt is separate from the raw Ghost-origin
Spiritle canonical card; Ghost travel and all unreviewed routes are refused.
"""
from xgba_primary_hns_crossworld_spiritle_withdrawal import *
from xgba_tardis_joint_held import equip_ghost
from xgba_tardis_hns_bag import validate_rom as verify_hns_item
import xgba_tardis_rr_bag as rb
import xgba_tardis_hns_bag as hb
from regional_bag import reconcile as bag_reconcile
from xgba_rr_shared_pc_named import named_stage,named_commit

GEN79='ce8ac6405a25ad6a9f893f5b4513f2918427f0fcb997db67ea52a56d6bd2e71f'
SOURCE_FLASH='bdf7ebd98a22cd90163b324b66f19281db527a6b141b819ca6c25cac78cb2a06'
SOURCE_RECEIPTS=('54a618ea4570483f000bbd15249381d9e0014034324e5feafa5cd4f647dbf0af','02771f1db7905bcfe8b44f7c5549bddd448192aaac35ad8001990b51608c5bd2','2074a7ffbfc4e18a18db0e7f56efcdd98cc662cab9e503d65d5ff7c5388f8871','1bc940d283d625fb1d8b962c2b0797890fa3b2e108021f2bf9e583c6e8f5b598','b4936796f81be63590a0c23613393ffb3bd7e39a27420689e0fa5f6cbd24bc85','ee82599db1d6fb974a1f44b322209ec2a15819a258b3782c7d5db340ff98a889')
HNS_HELD=28;RR_HELD=13

def item_receipt(h,r):
    verify_hns_item(h);rb.validate_rom(r)
    hrow=h[hb.ITEM_BASE+44*HNS_HELD:hb.ITEM_BASE+44*(HNS_HELD+1)]
    rrow=r[rb.BASE+44*RR_HELD:rb.BASE+44*(RR_HELD+1)]
    require(hrow[28]==rrow[18]==0 and digest(hrow)==hb.REVIEWS[HNS_HELD][2] and digest(rrow)==rb.REVIEWS[RR_HELD][2],'exact Potion no-held-effect rows required')
    return dict(mon=SPIRITILE_UID,item='item:POTION',policy='single-use',qty=1,origin=HNS,native_slots={HNS:HNS_HELD,RR:RR_HELD},rows={HNS:digest(hrow),RR:digest(rrow)},native_hold_effect=0,origin_owner=GEN79)

def rr_equip(card,item):
    require(len(card)==100 and u16(card,34)==0,'native RR already held item')
    a=bytearray(card);put16(a,34,item);return bytes(a)

def live_hns_items(raw,rom,bank):
    s2,s1=struct.unpack_from('<II',raw,RAM+0x41d4)
    _,_,_,arrays=hb.slots(rom,bank);key=u16(raw,s2-BASE+hb.KEY)
    result={}
    for name,(off,count,_) in hb.FIELDS.items():
        result[name]=tuple((i,q^key) for i,q in struct.iter_unpack('<HH',raw[s1-BASE+off:s1-BASE+off+count*4]))
    return result,arrays

class PrimaryHeldPotion(PrimaryHnsCrossworldSpiritleWithdrawal):
    def _schema(self):return 'xgba-three-same-player-v34-primary-held-potion'
    def _validate(self,s,fl):
        super()._validate(s,fl)
        require(s.active in (HNS,RR) and self.identity['held_custody']==item_receipt(self.carts[HNS].original,self.carts[RR].original),'held origin custody/route differs')
        n=read(self.profiles[s.active].native,self.carts[s.active].original,fl[s.active]);c=n.party[2]
        require(uid(c)==SPIRITILE_UID and (u16(unpack_record(c)[2]['G'],2) if s.active==HNS else u16(c,34))==({HNS:HNS_HELD,RR:RR_HELD}[s.active]),'held native identity or count differs')
    def _validate_bag(self,s,fl,bag):
        super()._validate_bag(s,fl,bag)
        require(bag.shared==BALLS_NINE,'held Potion must not also exist in shared bag')
    def travel(self,*a,**k):raise ValueError('unreviewed held route; explicit native diagnostic only')
    def travel_joint(self,*a,**k):raise ValueError('unreviewed held route; explicit native diagnostic only')
    def travel_portal(self,*a,**k):raise ValueError('unreviewed held route; explicit native diagnostic only')
    @classmethod
    def from_native(cls,o,receipts):
        require(type(o)==PrimaryHnsCrossworldSpiritleWithdrawal and tuple(digest(x) for x in receipts)==SOURCE_RECEIPTS,'exact actual Give/walk/Save receipts required')
        cold,give,field,portal,partial,stable=receipts
        s,fl,sha,bag=o.recover_joint();require((sha,s.active,s.generation,bag.shared)==(GEN79,HNS,79,ONE_POTION),'exact original authority required')
        h,r=o.carts[HNS],o.carts[RR];p=o.profiles[HNS].native
        a,b=read(p,h.original,fl[HNS]),read(p,h.original,flash(stable));require(digest(b.flash)==SOURCE_FLASH and b.generation==27 and a.generation==26 and b.storage==a.storage and struct.unpack_from('<hhBB',b.flash,b.sections[1]+4)==(23,14,0,0),'actual ordinary portal save differs')
        require(all(flash(x)==a.flash for x in (cold,give,field,portal)) and bag_capture(h.original,b.flash)==(BALLS_NINE,LOCAL) and hns_money(a)==hns_money(b)==2600,'actual held Give source Flash or bag/cash differs')
        try:read(p,h.original,flash(partial))
        except ValueError as e:require('Newer corrupt or incomplete save bank' in str(e),'unexpected partial bank error')
        else:raise ValueError('partial native Save accepted')
        v=equip_ghost(a.party[2],HNS_HELD);require(give[0x34764:0x34764+300]==b''.join((*a.party[:2],v)) and field[0x34764:0x34764+300]==b''.join((*a.party[:2],v)) and portal[0x34764:0x34764+300]==b''.join(b.party),'actual held Give and walking RAM party differs')
        require(live_hns_items(field,h.original,b.flash)[0]==live_hns_items(field,h.original,b.flash)[1] and live_hns_items(portal,h.original,b.flash)[0]==live_hns_items(portal,h.original,b.flash)[1],'actual native Give did not debit exactly one Potion')
        qb=o.bindings[0];prev=qb.revision(o.quilava_revision);rev=next(v for v in qb.revisions if qb.rank(v.number)==71)
        require(qb.rank(prev.number)==70 and b.party[0]==with_friendship_ghost(prev.view(HNS).parties[0],71) and rev.canonical==with_friendship_rr(prev.canonical,71) and all(v.world!=HNS for v in rev.views),'native Quilava walking delta differs')
        qb=replace(qb,revisions=tuple(replace(v,views=(*v.views,View(HNS,(b.party[0],),None))) if v.number==rev.number else v for v in qb.revisions))
        st=o.starter;prev=st.revision(11);ch=with_friendship_ghost(prev.canonical,80);rr=with_friendship_rr(prev.view(RR).parties[0],80);require(b.party[1]==ch,'native Chikorita walking delta differs');st=replace(st,revisions=(*st.revisions,Revision(12,ch,(View(HNS,(ch,),None),View(RR,(rr,),None)))))
        sp=o.spiritile;prev=sp.revision(6);g=with_friendship_ghost(prev.canonical,74);hh=equip_ghost(with_friendship_ghost(prev.view(HNS).parties[0],74),HNS_HELD);rr=rr_equip(with_friendship_rr(prev.view(RR).parties[0],74),RR_HELD)
        require(b.party[2]==hh and u16(unpack_record(g)[2]['G'],2)==0 and u16(hh,86)==u16(rr,86)==19 and unpack_record(g)[2]['A'][8]==rr[52]==31,'native held potion changed unrelated canonical card')
        # GG origin view is the raw canonical record only. It is *not* an
        # authorized destination while the held entitlement remains live.
        sp=replace(sp,revisions=(*sp.revisions,Revision(7,g,(View(GG,(g,),None),View(HNS,(hh,),None),View(RR,(rr,),None)))))
        result=cls.__new__(cls);result.__dict__.update(o.__dict__);result.identity=dict(o.identity);result.quilava_revision=rev.number;result.starter=st;result.spiritile=sp;result.bindings=(qb,*o.bindings[1:-2],st,sp);verify_binding_ots(result.bindings);result.identity['binding_sha']=binding_pin(result.bindings);result.identity['held_custody']=item_receipt(h.original,r.original)
        sb,s2,pc,_=result.scoped_hns_aliases(b.flash,stable);verify_live(result.trainer,HNS,b.flash,stable[:RAM],s2);require(not plan(b,b,hns_aliases(sb,pc),stable[:RAM]).changes and live_money(stable)==2600,'actual native held Save aliases differ')
        out=reconcile_native(s,p,result.bindings,h.original,b,s.generation);require(out.generation==80 and tuple((e.identity,e.position,e.revision) for e in out.entries)==tuple((e.identity,e.position,rev.number if e.identity==QUILAVA else 12 if e.identity==STARTER_UID else 7 if e.identity==SPIRITILE_UID else e.revision) for e in s.entries),'unrelated canonical Give mutation')
        next_bag=bag_reconcile(bag,hb.PROFILE,hb.native(h.original,b.flash)[2],s.generation);require(next_bag.shared==BALLS_NINE and next_bag.buckets==bag.buckets,'native Give shared debit differs')
        with o._lock():require(o._read_joint()[2]==GEN79,'stale primary clone');owner80=result._write_locked(out,{**fl,HNS:b.flash},next_bag)
        return result,owner80
    def isolated_rr(self):
        s,fl,_,bag=self.recover_joint();require(s.active==HNS and s.generation==80,'held source owner80 required')
        r=self.carts[RR];p=self.profiles[RR].native;before=read(p,r.original,fl[RR]);prov=make(RR,s.generation,s.boxes,s.entries,self.bindings,s.caches);stage=named_stage(prov,p,s.cache(RR).page,self.bindings,r.original,before);after=read(p,r.original,stage.staged);out=named_commit(prov,p,stage,self.bindings,r.original,before,after)
        next_bag=hb.stage_depart(self.carts[HNS].original,fl[HNS],bag,s.generation,rb.PROFILE);raw=rb.rewrite(r.original,after.flash,next_bag,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True);b=read(p,r.original,raw)
        require(b.party==(self.bindings[0].revision(self.quilava_revision).view(RR).parties[0],self.starter.revision(12).view(RR).parties[0],self.spiritile.revision(7).view(RR).parties[0]) and b.boxed==before.boxed[1:] and out.entries==s.entries and not stage.window.escrow and rb.capture(r.original,raw)==(BALLS_NINE,dict(bag.buckets)[RR]) and rr_money(b)==3000,'isolated held Potion target projection differs')
        return b
    def prepare_rr(self,raw,oam,isolated_cold):
        from xgba_tardis_pair_bag_live import plan as pair_bag_plan
        s,fl,sha,bag=self.recover_joint();require((s.active,s.generation,bag.shared)==(HNS,80,BALLS_NINE) and sha=='76f2293622f73894de23359ac024a41ee24329ee2fddb07a60824d6812d44672','exact held source owner80 required')
        h,r,g=(self.carts[w] for w in (HNS,RR,GG));hs,rs,gs=(raw[k] for k in ('hns-request','rr-frozen','gg-frozen'))
        require(tuple(digest(x) for x in (hs,rs,gs))==('14435e2baba1f722089d2f22fd4353d16c477c2aa797137908ee6e842b4af69e','59bbab9466285f3980544dce84feff716d814f211500bc7eeb26bea3fbb3a078','36746174208d92be87194da53e9bb78237d380f74a77ebb756a7910c4617740c') and rs==raw['rr-boarded'] and gs==raw['gg-before'] and all(flash(raw[k])==fl[w] for k,w in (('hns-request',HNS),('rr-frozen',RR),('gg-frozen',GG))),'actual frozen resident peer mismatch')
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
        iso=self.isolated_rr();require(n==iso and digest(final)=='24d2e19c5a9ad7a9287ebc4742f7faa7fe11442843d8d6893526573417d987e4' and digest(isolated_cold)=='3e7479428da116ac000c3876b50fe88ff4c0b91a4b6541da16b5aed15cd1bdd0' and flash(isolated_cold)==final,'actual independent native held RR cold receipt differs')
        isp=struct.unpack_from('<I',isolated_cold,RAM+0x5010)[0]-BASE
        require(isolated_cold[0x24029]==3 and isolated_cold[0x24284:0x24284+300]==b''.join(n.party) and isolated_cold[isp:isp+len(n.storage)]==n.storage,'actual native isolated held aliases differ')
        require(n.party==after.party and n.storage==after.storage and n.boxed==before.boxed[1:] and rb.capture(r.original,final)==rb.capture(r.original,bag_only)==(BALLS_NINE,dict(bag.buckets)[RR]) and rr_money(n)==rr_money(before)==3000 and out.entries==s.entries and next_bag.buckets==bag.buckets,'held RR target changed unrelated custody')
        d=compose(plan(before,after,alias,rs[:RAM]),tuple(Change(*c) for c in bp.changes));ew=apply_bytes(d,rs[:RAM]);candidate=ew+rs[RAM:RAM+IWRAM]+final+rs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==rs[:RAM],'native held destination reversible projection failed');self.verify_bag_snapshot(RR,candidate,portal=True);verify_live(self.trainer,RR,final,candidate[:RAM],struct.unpack_from('<I',candidate,RAM+0x500c)[0]);require(rr_live_money(candidate)==3000,'RR local cash differs')
        out=make(RR,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==RR else x for x in out.caches));new={**fl,RR:final};self._validate(out,new);self._validate_bag(out,new,next_bag)
        return sha,out,new,next_bag,candidate
    def publish_rr(self,raw,oam,isolated_cold,staged):
        old,out,new,bag,candidate=self.prepare_rr(raw,oam,isolated_cold);require(staged==candidate and digest(staged)=='9b2bc22e25451acdc99d209c382bd71b6462b7fae92b34d3c2d3ed1ce3084a67','actual native staged held readback differs')
        with self._lock():require(self._read_joint()[2]==old,'stale held owner');return self._write_locked(out,new,bag)

GEN81='97a1914bb3c8890100646b74edc21c9fb954978ad792a6507c227ea68c60586d'
ARRIVAL='60a0dc88f24a146e40ec236d2c8b42301c9bca5b16d10be0cf291c8353cb2567'
TAKE='556bb08864384e2db5f9d9a5966e578c3b8caee11fabb9b680bd7d7671565121'
BAG_UI='1635c6d86090a701611c5afaf9622cc5c926be1d9a719039726fe7fdfc6eb21d'
PARTIALS=('b7b11008797cbc6e058498253d611768928df9d6b6fd24b960a7d583da96b141','da052917ec1fe3fc8166412b12bafb27242469f7d065d25d89ccac7c786104e3')
STABLE='a8fd405429b71da933c4564a49555b7a75e0b9806d54761b0fdbdd71b9f3f888'
COLD='bffdbab4a382e7a570277569e983b55d29017387b1cb6a205f63c5d9b35985a0'
FINAL_FLASH='acd5cb1673ed4b7efc7a7944987a891a7aeeb27d7b6bdacdc7ff0b7c3784a87a'

class PrimaryReturnedPotion(PrimaryHeldPotion):
    """Exact native Take, closed held receipt, no further route authorization."""
    def _schema(self):return 'xgba-three-same-player-v35-primary-held-potion-returned'
    def _validate(self,s,fl):
        PrimaryHnsCrossworldSpiritleWithdrawal._validate(self,s,fl)
        require(s.active==RR and s.generation==82 and self.identity['held_custody']==dict(receipt=item_receipt(self.carts[HNS].original,self.carts[RR].original),status='returned-to-bag',generation=82),'closed held receipt differs')
        c=read(self.profiles[RR].native,self.carts[RR].original,fl[RR]).party[2];require(uid(c)==SPIRITILE_UID and u16(c,34)==0,'closed native held slot still occupied')
    def _validate_bag(self,s,fl,bag):
        PrimaryHnsCrossworldSpiritleWithdrawal._validate_bag(self,s,fl,bag)
        require(bag.shared==ONE_POTION,'returned Potion not exactly one shared entitlement')
    @classmethod
    def from_take(cls,o,arrival,take,bag_ui,partials,stable,cold,peers):
        require(type(o)==PrimaryHeldPotion and tuple(digest(x) for x in (arrival,take,bag_ui,stable,cold))==(ARRIVAL,TAKE,BAG_UI,STABLE,COLD) and tuple(digest(x) for x in partials)==PARTIALS,'exact native held Take/Save/cold receipts required')
        departure,hs,gg=peers;require(hs==departure and digest(hs)=='1e0593e586f9c161a4a7ca2d62bc21cec3b7cdcb5511f24845f4be4c3ab7bd71' and digest(gg)=='36746174208d92be87194da53e9bb78237d380f74a77ebb756a7910c4617740c','exact frozen native peers required')
        s,fl,sha,bag=o.recover_joint();require((sha,s.active,s.generation,bag.shared)==(GEN81,RR,81,BALLS_NINE) and all(flash(x)==fl[RR] for x in (arrival,take,bag_ui)) and flash(hs)==fl[HNS] and flash(gg)==fl[GG] and flash(stable)==flash(cold) and digest(flash(stable))==FINAL_FLASH,'exact arrival owner or completed native bank differs')
        r=o.carts[RR];p=o.profiles[RR].native;a,b=(read(p,r.original,v) for v in (fl[RR],flash(stable)))
        for raw in partials:
            try:read(p,r.original,flash(raw))
            except ValueError as e:require(str(e) in ('Newer corrupt or incomplete save bank refused','RR native extended save not intact; boxed departure refused'),'unexpected partial bank error')
            else:raise ValueError('partial RR Save accepted')
        require(a.generation==21 and b.generation==22 and a.storage==b.storage and b.party[:2]==a.party[:2] and tuple((i,x,y) for i,(x,y) in enumerate(zip(a.party[2],b.party[2])) if x!=y)==((34,RR_HELD,0),) and rr_money(a)==rr_money(b)==3000 and rb.capture(r.original,a.flash)==(BALLS_NINE,dict(bag.buckets)[RR]) and rb.capture(r.original,b.flash)==(ONE_POTION,dict(bag.buckets)[RR]),'native Take changed unrelated card, bag, PC or money')
        for raw,n in ((arrival,a),(stable,b),(cold,b)):
            sb,pc=struct.unpack_from('<I',raw,RAM+0x5008)[0],struct.unpack_from('<I',raw,RAM+0x5010)[0];verify_live(o.trainer,RR,n.flash,raw[:RAM],struct.unpack_from('<I',raw,RAM+0x500c)[0]);o.verify_bag_snapshot(RR,raw);require(not plan(n,n,Aliases(sb,pc,storage_size=p.storage_size),raw[:RAM]).changes and rr_live_money(raw)==3000,'native returned Potion aliases differ')
        from xgba_tardis_unbound_bag_witness import POCKETS
        _,_,_,arrays=rb.slots(r.original,b.flash)
        for raw in (take,bag_ui):
            require(raw[0x24284:0x24284+300]==b''.join(b.party) and rr_live_money(raw)==3000,'actual pre-Save Take RAM party differs')
            for name,addr,count in POCKETS:require(tuple(struct.iter_unpack('<HH',raw[addr-BASE:addr-BASE+count*4]))==arrays[name],'actual pre-Save Take native bag differs: '+name)
        require_boxed_departure(r.original,b.flash,stable[:RAM])
        sp=o.spiritile;prev=sp.revision(7);h=equip_ghost(prev.view(HNS).parties[0],0);g=prev.canonical;rr=b.party[2]
        require(u16(unpack_record(h)[2]['G'],2)==u16(unpack_record(g)[2]['G'],2)==0 and rr==prev.view(RR).parties[0][:34]+bytes(2)+prev.view(RR).parties[0][36:],'exact closed projected held slot differs')
        sp=replace(sp,revisions=(*sp.revisions,Revision(8,g,(View(GG,(g,),None),View(HNS,(h,),None),View(RR,(rr,),None)))))
        result=cls.__new__(cls);result.__dict__.update(o.__dict__);result.identity=dict(o.identity);result.spiritile=sp;result.bindings=(*o.bindings[:-1],sp);verify_binding_ots(result.bindings);result.identity['binding_sha']=binding_pin(result.bindings);result.identity['held_custody']=dict(receipt=o.identity['held_custody'],status='returned-to-bag',generation=82)
        out=reconcile_native(s,p,result.bindings,r.original,b,s.generation);require(out.generation==82 and tuple((e.identity,e.position,e.revision) for e in out.entries)==tuple((e.identity,e.position,8 if e.identity==SPIRITILE_UID else e.revision) for e in s.entries),'native Take changed unrelated canonical custody')
        next_bag=bag_reconcile(bag,rb.PROFILE,rb.native(r.original,b.flash)[2],s.generation);require(next_bag.shared==ONE_POTION and next_bag.buckets==bag.buckets,'native Take entitled quantity differs')
        with o._lock():require(o._read_joint()[2]==GEN81,'stale held arrival clone');sha=result._write_locked(out,{**fl,RR:b.flash},next_bag)
        return result,sha
