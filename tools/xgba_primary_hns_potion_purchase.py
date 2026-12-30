"""R160 real H&S Mart purchase and native damage from actual walking battle."""
from xgba_primary_ghost_hns_nine_ball_return import *
import xgba_tardis_hns_bag as hb
from regional_bag import reconcile as bag_reconcile

GEN71='f66d4b88f3f6ba7025e46d4e637b74fdaed57210ab479da2b00056679df1a64a'
BUY_FLASH='17bde9ae93286649a60460589f660542a324f557cf17e1d785294520b34ff82b'
BUY_RECEIPTS=('89e887107f3e1bb40494e6b2cb99eed2ccfc196aeae078c5ce7f067b095b223d','553cb8746d6f765ec61e6a4d85d33d707f6445fad83b1cf246e183e98d86b6ab','d3918544ecfe638e1d046ea2e0fad7b3652cd88a0d7acd153ca2734aff74592b','7ba44517224b631f487db22c1fc5f453f5788d8e8bd3688e9b605d45bacf87fa','9a4c63f3a0ada54c2e9005bcb488a7554f7c17f90a63940ea0e9612e468d9b99','3fbccaa0f84bba16c6c7de81500d0fb73f7b3d07cadd659891662f9ff3cb6726')
TWO_POTIONS=(*BALLS_NINE,('item:POTION','single-use',2))
# Exact native H&S save v5: money field at 0x494 (not later source layout's
# 0x490), encrypted with the same observed u32 SaveBlock2 key at 0xac.
def hns_money(n):return u32(n.flash,n.sections[1]+0x494)^u32(n.flash,n.sections[0]+0xac)

def live_money(snap):
    sb2,sb1=struct.unpack_from('<II',snap,RAM+0x41d4)
    require(BASE<=sb1<BASE+RAM-0x3d00 and BASE<=sb2<BASE+RAM-0xb0,'unreviewed H&S money aliases')
    return u32(snap,sb1-BASE+0x494)^u32(snap,sb2-BASE+0xac)

class PrimaryHnsPotionPurchase(PrimaryGhostHnsNineBallReturn):
    @classmethod
    def from_native_purchase(cls,o,cold):
        require(type(o)==PrimaryGhostHnsNineBallReturn and digest(cold)==BUY_RECEIPTS[-1] and digest(flash(cold))==BUY_FLASH,'exact real native Mart cold receipt required')
        h=o.carts[HNS];b=read(o.profiles[HNS].native,h.original,flash(cold));q,c,z=b.party
        qb=o.bindings[0];prev=qb.revision(o.quilava_revision);rev=next(v for v in qb.revisions if qb.rank(v.number)==68)
        require(qb.rank(prev.number)==67 and q==with_friendship_ghost(prev.view(HNS).parties[0],68) and rev.canonical==with_friendship_rr(prev.canonical,68) and all(v.world!=HNS for v in rev.views),'actual ordinary Quilava friendship differs')
        qb=replace(qb,revisions=tuple(replace(v,views=(*v.views,View(HNS,(q,),None))) if v.number==rev.number else v for v in qb.revisions))
        st=o.starter;old=st.revision(8);require(tuple((i,a,b) for i,(a,b) in enumerate(zip(old.canonical,c)) if a!=b)==((30,0,3),(86,19,16)) and u16(c,88)==19 and z==o.spiritile.revision(6).view(HNS).parties[0],'actual native Sentret Scratch damage changed another card field')
        st=replace(st,revisions=(*st.revisions,Revision(9,c,(View(HNS,(c,),None),))))
        result=cls.__new__(cls);result.__dict__.update(o.__dict__);result.identity=dict(o.identity)
        result.quilava_revision=rev.number;result.starter=st;result.bindings=(qb,*o.bindings[1:-2],st,o.spiritile);verify_binding_ots(result.bindings);result.identity['binding_sha']=binding_pin(result.bindings);result.identity['primary_native_hns_purchase_origin']=GEN71
        return result
    def _schema(self):return 'xgba-three-same-player-v28-primary-native-hns-potion-purchase'
    def ordinary_purchase(self,o,before,live,partial,saved,stable,cold):
        require(type(o)==PrimaryGhostHnsNineBallReturn and o.path==self.path and o.carts==self.carts and o.trainer==self.trainer,'exact prior owner required')
        require(tuple(digest(x) for x in (before,live,partial,saved,stable,cold))==BUY_RECEIPTS,'exact actual native purchase Save/cold receipts required')
        with o._lock():
            s,fl,sha,bag=o._read_joint();require((sha,s.active,s.generation,bag.shared)==(GEN71,HNS,71,BALLS_NINE) and flash(before)==flash(live)==fl[HNS] and flash(saved)==flash(stable)==flash(cold) and digest(flash(cold))==BUY_FLASH,'exact complete primary native bank required')
            h=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(cold);a,b=(read(p,h.original,v) for v in (fl[HNS],raw))
            try:read(p,h.original,flash(partial))
            except ValueError as e:require('Newer corrupt or incomplete save bank' in str(e),'unexpected native partial bank error')
            else:raise ValueError('partial native bank accepted')
            require(a.generation==23 and b.generation==24 and a.storage==b.storage and b.party==(self.bindings[0].revision(self.quilava_revision).view(HNS).parties[0],self.starter.revision(9).canonical,a.party[2]) and tuple(map(hns_money,(a,b)))==(3000,2600) and bag_capture(h.original,a.flash)==(BALLS_NINE,LOCAL) and bag_capture(h.original,b.flash)==(TWO_POTIONS,LOCAL) and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(4,3,2,1),'actual Mart purchase changed unrelated native custody')
            for snap,n in ((before,a),(saved,b),(stable,b),(cold,b)):
                sb,s2,pc,_=self.scoped_hns_aliases(n.flash,snap);verify_live(self.trainer,HNS,n.flash,snap[:RAM],s2);require(not plan(n,n,hns_aliases(sb,pc),snap[:RAM]).changes and live_money(snap)==hns_money(n),'actual native Save money/party/PC aliases differ')
            # Prior unsaved field receipt is still old Flash; compare exact
            # native RAM inventory and money to eventual saved bank, not to a
            # fabricated Flash header or claimed already-committed owner.
            sb2,sb1,pc=struct.unpack_from('<III',live,RAM+0x41d4);verify_live(self.trainer,HNS,raw,live[:RAM],sb2)
            _,_,_,arrays=hb.slots(h.original,raw);key=u16(live,sb2-BASE+hb.KEY)
            require(live_money(live)==2600 and live[0x34764:0x34764+300]==b''.join(b.party) and live[pc-BASE:pc-BASE+len(b.storage)]==b.storage,'unsaved actual native purchase party/PC/money differs')
            for name,(off,count,_) in hb.FIELDS.items():
                observed=tuple((i,q^key) for i,q in struct.iter_unpack('<HH',live[sb1-BASE+off:sb1-BASE+off+count*4]));require(observed==arrays[name],'unsaved native purchase pocket differs: '+name)
            out=reconcile_native(s,p,self.bindings,h.original,b,s.generation)
            require(out.generation==72 and tuple((e.identity,e.position,e.revision) for e in out.entries)==tuple((e.identity,e.position,self.quilava_revision if e.identity==QUILAVA else 9 if e.identity==STARTER_UID else e.revision) for e in s.entries),'actual native purchase canonical drift')
            next_bag=bag_reconcile(bag,hb.PROFILE,hb.native(h.original,raw)[2],s.generation)
            require(next_bag.shared==TWO_POTIONS and next_bag.buckets==bag.buckets,'actual purchase changed regional buckets')
            return self._write_locked(out,{**fl,HNS:raw},next_bag)
