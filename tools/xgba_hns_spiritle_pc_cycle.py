"""R152 actual primary native PC deposit/withdraw with exact shared ownership."""
from xgba_spiritle_rr_hns_return import *
from xgba_shared_pc_live import _slices

DEPOSIT_FLASH='f6723fe6256ada7c9dffd8933e0914fc43cc0028242cd762a71435a3bc6afc56'
DEPOSIT='3a6cf869419cece64aabd664567df04b445bd73f73440554fe4cbfd6b2509c8f'
DEPOSIT_COLD='2dbbc617bb8a0c65ec21b688e6b1350003cf288c06f28aa869bfb67b7893a0b1'
WITHDRAW_FLASH='bae77cd3b063b638c9fcf5030dfd88997843e47e74ff356d2aa0931c472e733a'
WITHDRAW='78581bff97c43589ef9c2e3e734c7f573b777b2b961bfc1d3a5571cc6242c3b7'
WITHDRAW_COLD='2556c9d918394c00fc795168e21bd712365490ae9be264eb8544528c41072d4d'
QUILAVA_65_HNS='3ea722d89489bc23882a01f684aa92851ac065402df83617b5593ecaa8a380a8'
SPIRITLE_BOX_HNS='0cc2642781e461b4a05cbb5a93432daa1db9eef6cae143e77bc8950380560f5c'
DEPOSIT_OWNER='a7e088d9ae9269b2653a10c4c62268feea4a81ce1c2913a3df49791d0b9f1aa1'
WITHDRAW_OWNER='472efafd98f7f0e4a2bcbfc0e9bfe1888102a5c1a54e7117faceeee691a7177f'

class PrimaryHnsSpiritlePcOwner(PrimarySpiritleHnsReturnAfterBattle):
    def __init__(self,*args,deposit_party,spiritle_box,**kwargs):
        super().__init__(*args,**kwargs)
        require(len(deposit_party)==2,'exact deposited native party required')
        q,c=deposit_party; qb=self.bindings[0]; old=qb.revision(self.quilava_revision)
        qr=next((r for r in qb.revisions if qb.rank(r.number)==65),None)
        require(qr is not None and qb.rank(old.number)==63
                and qr.canonical==with_friendship_rr(old.canonical,65)
                and digest(q)==QUILAVA_65_HNS and q==with_friendship_ghost(old.view(HNS).parties[0],65)
                and c==self.starter.revision(7).canonical,'exact native walking friendship required')
        require(all(v.world!=HNS for v in qr.views),'unexpected prior H&S friendship variant')
        qb=replace(qb,revisions=tuple(replace(r,views=(*r.views,View(HNS,(q,),None))) if r.number==qr.number else r for r in qb.revisions))
        self.quilava_revision=qr.number
        sp=self.spiritile.revision(4); h=sp.view(HNS)
        require(digest(spiritle_box)==SPIRITLE_BOX_HNS and spiritle_box==h.parties[0][:80]
                and uid(spiritle_box)==SPIRITILE_UID and h.boxed is None,'exact native H&S boxed Spiritle view required')
        # This is a newly observed position encoding, not a new Pokemon or revision.
        # Only this target box encoding is registered; RR/GG box views stay unavailable.
        self.spiritile=replace(self.spiritile,revisions=tuple(replace(r,views=tuple(replace(v,boxed=spiritle_box) if v.world==HNS else v for v in r.views)) if r.number==4 else r for r in self.spiritile.revisions))
        self.bindings=(qb,*self.bindings[1:-1],self.spiritile)
        self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['native_hns_pc_cycle_origin']=R151_FINAL_OWNER
        self.deposit_party=tuple(deposit_party);self.spiritle_box=spiritle_box
        verify_binding_ots(self.bindings)
    def _schema(self):return 'xgba-three-same-player-v23-primary-hns-spiritle-pc-cycle'
    def _field_receipt(self,snap,n,*,deposit_cold=False):
        sb1,sb2,pc,_=self.scoped_hns_aliases(n.flash,snap)
        verify_live(self.trainer,HNS,n.flash,snap[:RAM],sb2)
        if not deposit_cold:
            require(not plan(n,n,hns_aliases(sb1,pc),snap[:RAM]).changes,'actual PC native aliases differ')
            return
        # Engine cold-clears three unused party header scratch bytes only.
        aliases=hns_aliases(sb1,pc)
        for address,raw in _slices(n,aliases):
            actual=snap[address-0x02000000:address-0x02000000+len(raw)]
            delta=tuple((i,a,b) for i,(a,b) in enumerate(zip(raw,actual)) if a!=b)
            expected=((330,10,0),(430,10,0),(530,10,0)) if address==aliases.native_party else ()
            require(delta==expected,'unreviewed deposit cold alias drift')
    def deposit(self,old,before,saved,cold):
        require(type(old)==PrimarySpiritleHnsReturnAfterBattle and old.path==self.path
                and old.carts==self.carts and old.trainer==self.trainer
                and old.bindings[1:-1]==self.bindings[1:-1],'exact R151 owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require((sha,s.active,s.generation)==(R151_FINAL_OWNER,HNS,61)
                    and digest(before)==R151_HNS_COLD and flash(before)==fl[HNS]
                    and digest(saved)==DEPOSIT and digest(cold)==DEPOSIT_COLD
                    and flash(saved)==flash(cold) and digest(flash(saved))==DEPOSIT_FLASH,
                    'exact actual native PC deposit Save/cold required')
            h=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved)
            a,b=(read(p,h.original,v) for v in (fl[HNS],raw))
            require(a.generation==18 and b.generation==19 and a.party[2][:80]==self.spiritle_box
                    and b.party==self.deposit_party and b.boxed==((0,self.spiritle_box),*a.boxed)
                    and a.storage[:4]==b.storage[:4] and a.storage[84:]==b.storage[84:]
                    and a.storage[4:84]==bytes(80)
                    and tuple(struct.unpack_from('<hhBB',raw,b.sections[1]+4))==(11,2,2,0)
                    and all(bag_capture(h.original,n.flash)==(BALL_REWARD,LOCAL) for n in (a,b))
                    and all(same_owner(self.trainer,x) for x in a.party)
                    and not same_owner(self.trainer,a.boxed[0][1]),'native PC deposit altered unrelated custody')
            self._field_receipt(before,a);self._field_receipt(saved,b);self._field_receipt(cold,b,deposit_cold=True)
            out=reconcile_native(s,p,self.bindings,h.original,b,s.generation)
            want={e.identity:(self.quilava_revision if e.identity==QUILAVA else e.revision,Logical('box',0) if e.identity==SPIRITILE_UID else e.position) for e in s.entries}
            require({e.identity:(e.revision,e.position) for e in out.entries}==want,'canonical boxed identity drift')
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=out.generation))
    def withdraw(self,saved,cold):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(sha==DEPOSIT_OWNER and s.active==HNS and s.generation==62 and digest(fl[HNS])==DEPOSIT_FLASH
                    and digest(saved)==WITHDRAW and digest(cold)==WITHDRAW_COLD
                    and flash(saved)==flash(cold) and digest(flash(saved))==WITHDRAW_FLASH,
                    'exact actual native PC withdrawal Save/cold required')
            h=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved)
            a,b=(read(p,h.original,v) for v in (fl[HNS],raw))
            wanted=(*self.deposit_party,self.spiritile.revision(4).view(HNS).parties[0])
            require(a.generation==19 and b.generation==20 and a.party==self.deposit_party and b.party==wanted
                    and a.boxed[0]==(0,self.spiritle_box) and b.boxed==a.boxed[1:]
                    and a.storage[:4]==b.storage[:4] and a.storage[84:]==b.storage[84:] and b.storage[4:84]==bytes(80)
                    and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(11,2,2,0)
                    and all(bag_capture(h.original,n.flash)==(BALL_REWARD,LOCAL) for n in (a,b)),
                    'native PC withdrawal altered unrelated custody')
            self._field_receipt(saved,b);self._field_receipt(cold,b)
            out=reconcile_native(s,p,self.bindings,h.original,b,s.generation)
            want={e.identity:(e.revision,Logical('party',2) if e.identity==SPIRITILE_UID else e.position) for e in s.entries}
            require({e.identity:(e.revision,e.position) for e in out.entries}==want,'canonical withdrawal identity drift')
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=out.generation))
