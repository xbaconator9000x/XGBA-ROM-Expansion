"""R163 actual H&S native withdrawal of RR-origin compressed-box transfer."""
from xgba_primary_rr_hns_boxed_spiritle_transfer import *

ARRIVAL_OWNER='2b2f22c6f16ad1dcc25644829c0b25b4d5ca4993e714935c1fb1623f1d3ae9e9'
FINAL_FLASH='b8168fc8e7f6f705f653eae4c8d80239f590965de7b9e44b2916044d47363c42'
RECEIPTS=('fe5bb4ae86bb857c9c98f7890932aa9d2b543b318f371451584c2b0a2d5c037d','718976f930a77dccda77985f91562d44b311e1d0d4a2d7c625f7f16d77737279','9c465bd8836b7239d4d7aff3f9817b03700fe49bc255793fad7988582f3024dd','e59f525ec82ae80c3d21bc952583f0551d7c9f90c2fabb994520fcd25e12f493','a2c3be6edd034d983656a62636a67fbbdedfcb1a555922957ff20604e45a1674','768b36ae86158b9aa84064b49c188d41152f5bdee53e9fa18c86a6ad6b61b7a3','fabaa335054c7374e54eb20f74103b089e932f82e87fec9714d5a0cc2c19433e')

class PrimaryHnsCrossworldSpiritleWithdrawal(PrimaryRrHnsBoxedSpiritle):
    @classmethod
    def from_withdrawal(cls,o,stable):
        require(type(o)==PrimaryRrHnsBoxedSpiritle and digest(stable)==RECEIPTS[-1] and digest(flash(stable))==FINAL_FLASH,'exact actual native H&S withdrawal required')
        h=o.carts[HNS];n=read(o.profiles[HNS].native,h.original,flash(stable));qb=o.bindings[0];old=qb.revision(o.quilava_revision);cur=next(v for v in qb.revisions if qb.rank(v.number)==70);q=n.party[0]
        require(qb.rank(old.number)==69 and q==with_friendship_ghost(old.view(HNS).parties[0],70) and cur.canonical==with_friendship_rr(old.canonical,70) and all(v.world!=HNS for v in cur.views),'actual native H&S walking friendship differs')
        qb=replace(qb,revisions=tuple(replace(v,views=(*v.views,View(HNS,(q,),None))) if v.number==cur.number else v for v in qb.revisions));result=cls.__new__(cls);result.__dict__.update(o.__dict__);result.identity=dict(o.identity);result.quilava_revision=cur.number;result.bindings=(qb,*o.bindings[1:]);verify_binding_ots(result.bindings);result.identity['binding_sha']=binding_pin(result.bindings);result.identity['primary_hns_crossworld_spiritle_withdrawal_origin']=ARRIVAL_OWNER
        return result
    def _schema(self):return 'xgba-three-same-player-v33-primary-hns-crossworld-spiritle-withdrawal'
    def ordinary_withdrawal(self,o,arrival,box_ui,withdraw_ui,field,partial,saved,stable):
        require(type(o)==PrimaryRrHnsBoxedSpiritle and o.path==self.path and o.carts==self.carts and o.trainer==self.trainer and tuple(digest(x) for x in (arrival,box_ui,withdraw_ui,field,partial,saved,stable))==RECEIPTS,'exact actual native cross-world PC withdrawal receipts required')
        with o._lock():
            s,fl,sha,bag=o._read_joint();require((sha,s.active,s.generation,bag.shared)==(ARRIVAL_OWNER,HNS,78,ONE_POTION) and flash(arrival)==flash(box_ui)==flash(withdraw_ui)==flash(field)==fl[HNS] and flash(saved)==flash(stable) and digest(flash(saved))==FINAL_FLASH,'exact primary H&S boxed arrival and complete withdrawal Save required')
            h=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved);a,b=(read(p,h.original,v) for v in (fl[HNS],raw))
            try:read(p,h.original,flash(partial))
            except ValueError as e:require('Newer corrupt or incomplete save bank' in str(e),'unexpected H&S partial bank error')
            else:raise ValueError('partial native H&S bank accepted')
            sp=self.spiritile.revision(6);canonical=next(e for e in s.entries if e.identity==SPIRITILE_UID);require(canonical.position==Logical('box',0) and canonical.canonical==sp.canonical and unpack_record(canonical.canonical)[2]['A'][8]==31 and a.generation==25 and b.generation==26 and b.party==(self.bindings[0].revision(self.quilava_revision).view(HNS).parties[0],a.party[1],sp.view(HNS).parties[0]) and a.boxed[0]==(0,sp.view(HNS).boxed) and b.boxed==a.boxed[1:] and b.storage==a.storage[:4]+bytes(80)+a.storage[84:] and u16(b.party[2],86)==19 and unpack_record(b.party[2])[2]['A'][8]==31 and all(hns_money(v)==2600 and bag_capture(h.original,v.flash)==(ONE_POTION,LOCAL) for v in (a,b)) and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(11,2,2,0),'actual cross-world native withdrawal changed unrelated custody or canonical PP')
            for snap,n in ((arrival,a),(saved,b),(stable,b)):
                sb,s2,pc,_=self.scoped_hns_aliases(n.flash,snap);verify_live(self.trainer,HNS,n.flash,snap[:RAM],s2);require(not plan(n,n,hns_aliases(sb,pc),snap[:RAM]).changes and live_money(snap)==2600,'actual native H&S Save aliases differ')
            # Native UI has exact packed card and real withdrawal mutation,
            # before the field count refresh. Do not publish an unsettled UI.
            for snap,storage,party,count in ((box_ui,a.storage,b.party[:2],2),(withdraw_ui,b.storage,b.party,2),(field,b.storage,b.party,3)):
                pc=struct.unpack_from('<I',snap,RAM+0x41dc)[0]-BASE;require(snap[0x342a4]==count and snap[pc:pc+len(storage)]==storage and snap[0x34764:0x34764+len(party)*100]==b''.join(party),'actual native H&S PC UI record/alias differs')
            out=reconcile_native(s,p,self.bindings,h.original,b,s.generation)
            require(out.generation==79 and tuple((e.identity,e.position,e.revision) for e in out.entries)==tuple((e.identity,Logical('party',2) if e.identity==SPIRITILE_UID else e.position,self.quilava_revision if e.identity==QUILAVA else e.revision) for e in s.entries),'actual native H&S withdrawal canonical mutation differs')
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=79))
    def verify_hns_cold(self,cold):
        s,fl,sha,bag=self.recover_joint();require((sha,s.active,s.generation,bag.shared)==('ce8ac6405a25ad6a9f893f5b4513f2918427f0fcb997db67ea52a56d6bd2e71f',HNS,79,ONE_POTION) and digest(cold)=='fdf483b2e3e112a36d1e0db5dd19665842c4f031c5e57366d80bd14cccca566e' and flash(cold)==fl[HNS],'exact native recovered H&S owner required')
        h=self.carts[HNS];n=read(self.profiles[HNS].native,h.original,fl[HNS]);sb,s2,pc,_=self.scoped_hns_aliases(n.flash,cold);verify_live(self.trainer,HNS,n.flash,cold[:RAM],s2)
        # Same reviewed inactive-party scratch normalization as R152.
        # All active cards, SaveBlock party, PC and bag remain exact.
        from xgba_shared_pc_live import _slices
        aliases=hns_aliases(sb,pc)
        for address,raw in _slices(n,aliases):
            actual=cold[address-BASE:address-BASE+len(raw)];delta=tuple((i,a,b) for i,(a,b) in enumerate(zip(raw,actual)) if a!=b)
            expected=((330,10,0),(430,10,0),(530,10,0)) if address==aliases.native_party else ()
            require(delta==expected,'unreviewed actual cold H&S alias drift')
        sp=self.spiritile.revision(6);require(n.generation==26 and n.party[2]==sp.view(HNS).parties[0] and unpack_record(n.party[2])[2]['A'][8]==unpack_record(sp.canonical)[2]['A'][8]==31 and u16(n.party[2],86)==19 and len(n.boxed)==1 and n.boxed[0][0]==1 and hns_money(n)==live_money(cold)==2600 and bag_capture(h.original,n.flash)==(ONE_POTION,LOCAL),'actual recovered H&S party/PC/PP/local cash differs')
        r=self.carts[RR];rn=read(self.profiles[RR].native,r.original,fl[RR]);require(digest(fl[RR])==RR_PORTAL_FLASH and rn.boxed[0][1]==self.spiritile.revision(6).view(RR).boxed and rr_money(rn)==3000 and digest(fl[GG])=='7cb590238181969eeb7034d3a5b120fac62d7ba39e99bd82c6dbaf13b462819d','dormant RR boxed mirror or cash/Ghost bank changed')
        return dict(owner=sha,flash=digest(n.flash),snapshot=digest(cold),native_generation=n.generation)
