"""R155 primary H&S ordinary portal walk and exact reviewed Ghost box route."""
from xgba_ghost_spiritle_box_diagnostic import *
from xgba_tardis_pair_bag_live import plan as pair_bag_plan
from xgba_tardis_hns_bag import stage_depart as hns_depart

R155_PORTAL_FLASH='06f9dda07122354bc65518b31ce2f674bf82d1e761a5f0c559f4377d7660e7b8'
R155_PORTAL_SAVE='52f713558b609db740f128ed3cddb8976765f2bdfeadc3a82c55340b58cec539'
R155_PORTAL_STABLE='72034a49f8b70a98721991dd9ef5794fa2ccce8008268eedb0b4520d2bdc6744'

class PrimaryGhostBoxedTransfer(PrimaryBoxedDepartureOwner):
    def __init__(self,*args,reviewed_box,portal_party,**kwargs):
        super().__init__(*args,**kwargs)
        self._install_review(reviewed_box,portal_party)
    @classmethod
    def from_previous(cls,old,reviewed_box,portal_party):
        require(type(old)==PrimaryBoxedDepartureOwner,'exact prior primary owner required')
        result=cls.__new__(cls);result.__dict__.update(old.__dict__)
        result.identity=dict(old.identity)
        result._install_review(reviewed_box,portal_party)
        return result
    def _install_review(self,reviewed_box,portal_party):
        require(reviewed_box.identity==self.spiritile.identity and reviewed_box.revision(4).canonical==self.spiritile.revision(4).canonical
                and reviewed_box.revision(4).view(GG).boxed==self.spiritile.revision(4).canonical[:80]
                and digest(reviewed_box.revision(4).view(GG).boxed)==BOX
                and reviewed_box.revision(4).view(RR).boxed is None,
                'only exact verified Ghost boxed view permitted')
        old=self.spiritile.revision(4);expected=replace(old,views=tuple(replace(v,boxed=old.canonical[:80]) if v.world==GG else v for v in old.views))
        require(reviewed_box==replace(self.spiritile,revisions=tuple(expected if r.number==4 else r for r in self.spiritile.revisions)),
                'reviewed registry may not mutate current HP/identity')
        q,c=portal_party;qb=self.bindings[0];qr=next((r for r in qb.revisions if qb.rank(r.number)==66),None)
        qold=qb.revision(self.quilava_revision)
        require(qr is not None and qb.rank(qold.number)==65 and q==with_friendship_ghost(qold.view(HNS).parties[0],66)
                and qr.canonical==with_friendship_rr(qold.canonical,66) and all(v.world!=HNS for v in qr.views),
                'exact ordinary H&S Quilava walking mutation required')
        qb=replace(qb,revisions=tuple(replace(r,views=(*r.views,View(HNS,(q,),None))) if r.number==qr.number else r for r in qb.revisions))
        self.quilava_revision=qr.number
        prev=self.starter.revision(7)
        require(c==with_friendship_ghost(prev.canonical,77) and unpack_record(prev.canonical)[2]['G'][9]==74,
                'exact native Chikorita walking mutation required')
        gg=with_friendship_ghost(prev.view(GG).parties[0],77);rr=with_friendship_rr(prev.view(RR).parties[0],77)
        self.starter=replace(self.starter,revisions=(*self.starter.revisions,Revision(8,c,(View(HNS,(c,),None),View(GG,(gg,),None),View(RR,(rr,),None)))))
        self.spiritile=reviewed_box;self.bindings=(qb,*self.bindings[1:-2],self.starter,self.spiritile)
        self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['primary_ghost_box_review']=COLD
        self.identity['primary_ghost_boxed_origin']=GEN64
        self.portal_party=tuple(portal_party)
        verify_binding_ots(self.bindings)
    def _schema(self):return 'xgba-three-same-player-v24-primary-ghost-boxed-transfer'
    def ordinary_portal(self,old,before,saved,stable,diagnostic_receipts):
        require(type(old)==PrimaryBoxedDepartureOwner and old.path==self.path and old.carts==self.carts and old.trainer==self.trainer,
                'exact prior gen64 owner required')
        require(tuple(digest(x) for x in diagnostic_receipts)==(INITIAL,WITHDRAW_LIVE,PARTIAL,SAVED,FIELD,COLD),
                'exact independently verified native Ghost review receipts required')
        prior=old.spiritile.revision(4);expected=replace(prior,views=tuple(replace(v,boxed=prior.canonical[:80]) if v.world==GG else v for v in prior.views))
        require(self.spiritile==replace(old.spiritile,revisions=tuple(expected if r.number==4 else r for r in old.spiritile.revisions)),
                'native Ghost review binding differs')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require((sha,s.active,s.generation)==(GEN64,HNS,64) and digest(before)==R153_COLD and flash(before)==fl[HNS]
                    and digest(saved)==R155_PORTAL_SAVE and digest(stable)==R155_PORTAL_STABLE
                    and flash(saved)==flash(stable) and digest(flash(saved))==R155_PORTAL_FLASH,
                    'exact actual ordinary H&S portal Save required')
            h=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved)
            a,b=(read(p,h.original,x) for x in (fl[HNS],raw))
            require(a.generation==21 and b.generation==22 and b.party==self.portal_party
                    and a.storage==b.storage and a.boxed==b.boxed and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(23,14,0,0)
                    and all(bag_capture(h.original,x.flash)==(BALL_REWARD,LOCAL) for x in (a,b)),'actual ordinary portal ownership differs')
            for snap,n in ((before,a),(saved,b),(stable,b)):self._field_receipt(snap,n)
            out=reconcile_native(s,p,self.bindings,h.original,b,s.generation)
            revisions={QUILAVA:self.quilava_revision,STARTER_UID:8}
            require(tuple((e.identity,e.position,e.revision) for e in out.entries)==tuple((e.identity,e.position,revisions.get(e.identity,e.revision)) for e in s.entries),
                    'canonical walking mutation differs')
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=out.generation))
    def prepare_primary_ghost(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==HNS and s.generation==65 and digest(fl[HNS])==R155_PORTAL_FLASH
                and raw['gg-frozen']==raw['gg-boarded'] and raw['rr-frozen']==raw['rr-boarded']
                and all(flash(raw[k])==fl[w] for k,w in (('hns-request',HNS),('rr-frozen',RR),('gg-frozen',GG))),
                'exact primary native frozen peers required')
        h,r,g=(self.carts[w] for w in (HNS,RR,GG));hs,rs,gs=(raw[k] for k in ('hns-request','rr-frozen','gg-frozen'))
        require(verify_oam(self.base_hns.selector,*oam['hns-request'])>=0,'native H&S short source anchor differs')
        hb,h2,hpc,_=self.scoped_hns_aliases(fl[HNS],hs,prepared_boarded=True,selected_route=3,allow_common_ghost=True)
        verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],h2)
        hn=read(self.profiles[HNS].native,h.original,fl[HNS])
        require(not plan(hn,hn,hns_aliases(hb,hpc),hs[:RAM]).changes,'primary H&S source aliases differ')
        for world,snap in ((RR,rs),(GG,gs)):
            verify_live(self.trainer,world,fl[world],snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
            self.verify_bag_snapshot(world,snap,portal=True)
            cart=self.carts[world];n=read(self.profiles[world].native,cart.original,fl[world])
            alias=portal_aliases(self,world,FrozenSnapshot(snap,cart.selector),boarded=True)
            require(not plan(n,n,alias,snap[:RAM]).changes,'dormant native aliases differ')
        alias=portal_aliases(self,GG,FrozenSnapshot(gs,g.selector),boarded=True)
        p=self.profiles[GG].native;before=read(p,g.original,fl[GG])
        provisional=make(GG,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=stage_native(provisional,p,0,self.bindings,g.original,before)
        after=read(p,g.original,prepared.staged);out=commit_page(provisional,p,prepared,self.bindings,g.original,before,after)
        nxt=hns_depart(h.original,fl[HNS],bag,s.generation,region(GG).PROFILE)
        _,witness=self._bag_witness(GG,gs)
        bag_only,bp=pair_bag_plan(GG,g.original,before.flash,nxt,witness,expected_sha=digest(before.flash),expected_save_generation=before.generation,
            allow_pc_selector=True,portal=True,allow_selector_portal=True,compact_shared=True,allow_common_ghost=True)
        final=region(GG).rewrite(g.original,after.flash,nxt,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True)
        n=read(p,g.original,final)
        canonical=next(e for e in s.entries if e.identity==SPIRITILE_UID)
        require(not prepared.window.escrow and canonical.position==Logical('box',0) and u16(canonical.canonical,86)==14
                and n.party==(self.bindings[0].revision(self.quilava_revision).view(GG).parties[0],self.starter.revision(8).view(GG).parties[0])
                and n.boxed==((0,canonical.canonical[:80]),*before.boxed) and n.storage==after.storage
                and region(GG).capture(g.original,final)==region(GG).capture(g.original,bag_only)==(BALL_REWARD,dict(bag.buckets)[GG])
                and out.entries==s.entries,'primary boxed projection changed ownership/HP/PP')
        d=compose(plan(before,after,alias,gs[:RAM]),tuple(Change(*c) for c in bp.changes))
        ew=apply_bytes(d,gs[:RAM]);candidate=ew+gs[RAM:RAM+IWRAM]+final+gs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==gs[:RAM],'native boxed target rollback differs')
        self.verify_bag_snapshot(GG,candidate,portal=True)
        verify_live(self.trainer,GG,final,candidate[:RAM],struct.unpack_from('<I',candidate,RAM+0x500c)[0])
        out=make(GG,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==GG else x for x in out.caches))
        new={**fl,GG:final};self._validate(out,new);self._validate_bag(out,new,nxt)
        return sha,out,new,nxt,candidate
    def publish_primary_ghost(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_primary_ghost(raw,oam)
        require(staged==candidate,'actual native boxed Ghost staged readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale primary boxed Ghost owner')
            return self._write_locked(out,new,bag)

def verify_native_portal(rom,prepared,before,saved,stable):
    """Low-memory read-only verification of actual primary portal Save receipts."""
    from xgba_shared_pc_hns_fr import profiles
    from xgba_tardis_hns_bag import live_aliases
    p=profiles()[HNS]
    require(tuple(digest(x) for x in (before,saved,stable))==(R153_COLD,R155_PORTAL_SAVE,R155_PORTAL_STABLE)
            and digest(flash(before))==R153_FLASH and flash(saved)==flash(stable)
            and digest(flash(saved))==R155_PORTAL_FLASH,'exact native portal receipt required')
    a,b=read(p,rom,flash(before)),read(p,rom,flash(saved))
    require(a.generation==21 and b.generation==22 and len(a.party)==len(b.party)==2
            and b.party==(with_friendship_ghost(a.party[0],66),with_friendship_ghost(a.party[1],77))
            and tuple(unpack_record(x)[2]['G'][9] for x in a.party)==(65,74)
            and a.storage==b.storage and a.boxed==b.boxed
            and struct.unpack_from('<hhBB',b.flash,b.sections[1]+4)==(23,14,0,0)
            and all(bag_capture(rom,n.flash)==(BALL_REWARD,LOCAL) for n in (a,b)),
            'actual primary native walking/PC/bag differs')
    trainer=capture(HNS,rom,a.flash).player
    for snap,n in ((before,a),(saved,b),(stable,b)):
        verify_same(trainer,capture(HNS,rom,n.flash))
        sb1,sb2,pc,_=live_aliases(rom,prepared,n.flash,snap)
        verify_live(trainer,HNS,n.flash,snap[:RAM],sb2)
        require(not plan(n,n,hns_aliases(sb1,pc),snap[:RAM]).changes,'actual native portal full alias mismatch')
    return b
