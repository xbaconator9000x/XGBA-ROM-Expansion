"""R138 exact native wild damage and Potion healing of Elm's Chikorita.

The native party card is a chronological revision even when healing restores
the exact original bytes. No destination mapping or general HP inference.
"""
from xgba_same_player_starter import *

R137='c6943994d95fda955690bf80824c83c47390f68e0097ae97fde5d68ba4b7ec4f'
DAMAGE_FLASH='d0b5026f77bdefa8810b08f65bdaa223529293398db9b04a1fafa08a914b49a2'
DAMAGE_CARD='7937918982341aed8abe4828ef52f99d1be23788c05454540442f405a8e2bf2d'
DAMAGE_LIVE='8f06521ad723bceaa7b4a29cf615287ab429bd3933ad331cbf3450cdf4424ba8'
DAMAGE_STABLE='e3b096505b985f88ac8576fe8710858c4fa12dac92fc0d150c8758337f33222c'
HEAL_FLASH='abc86ddc7509471bd5e68b2d3ecda57e2341e399a07c53b30c7fb84a5032ed68'
HEAL_LIVE='cfd72b89057f4983dc7cb44cd127247a5cced9f888ee7fa503db98ee3eaeaf70'
HEAL_STABLE='033b5d43ebb82dee17c96ded3327fa7b0653c2ee8ea8b5864ec2d313151b1a3f'
HEAL_COLD='a7892cf16c2cc6f1e2ed88864b711a86a7f67f398e2ba34c15093ccf0f85b269'

def _hp(card):return struct.unpack_from('<HH',card,86)
def _hp_delta(before,after):
    return tuple((i,x,y) for i,(x,y) in enumerate(zip(before,after)) if x!=y)

class NativeHealOwner(AcquiredStarterOwner):
    def __init__(self,path,base_bindings,carts,trainer,retired_bucket,card,damaged):
        super().__init__(path,base_bindings,carts,trainer,retired_bucket,card)
        require(len(damaged)==100 and uid(damaged)==STARTER_UID and digest(damaged)==DAMAGE_CARD
                and _hp(card)==(19,19) and _hp(damaged)==(16,19)
                and _hp_delta(card,damaged)==((30,0,3),(86,19,16))
                and same_owner(trainer,damaged),'exact native Sentret damage required')
        self.starter=replace(self.starter,revisions=(*self.starter.revisions,
            Revision(1,damaged,(View(HNS,(damaged,),None),)),
            Revision(2,card,(View(HNS,(card,),None),))))
        self.bindings=(*self.bindings[:-1],self.starter)
        verify_binding_ots(self.bindings)
        self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['native_heal_origin']=R137
    def _schema(self):return 'xgba-three-same-player-v10-native-potion-heal'
    def _checked_save(self,s,fl,bag,saved,stable,cold=None):
        damaged=cold is None
        r=flash(saved);c=self.carts[HNS];p=self.profiles[HNS].native
        live,st=(DAMAGE_LIVE,DAMAGE_STABLE) if damaged else (HEAL_LIVE,HEAL_STABLE)
        require(digest(saved)==live and digest(stable)==st and flash(stable)==r
                and digest(r)==(DAMAGE_FLASH if damaged else HEAL_FLASH)
                and (damaged or digest(cold)==HEAL_COLD and flash(cold)==r),'exact native damage/heal receipts required')
        a,b=(read(p,c.original,x) for x in (fl[HNS],r))
        rev_before,rev_after=(0,1) if damaged else (1,2)
        before,after=(self.starter.revision(n).canonical for n in (rev_before,rev_after))
        require(s.active==HNS and s.generation==(34 if damaged else 35) and len(a.party)==len(b.party)==2
                and a.party[1]==before and b.party[1]==after and a.party[0]==b.party[0]
                and b.storage==a.storage and b.generation==a.generation+1
                and b.generation==(10 if damaged else 11)
                and struct.unpack_from('<hhBB',r,b.sections[1]+4)==(58,21,0,11)
                and bag.shared==POTION and bag_capture(c.original,a.flash)==(POTION,LOCAL)
                and bag_capture(c.original,r)==(POTION if damaged else (),LOCAL),
                'native Save altered unrelated party/PC/keys or Potion custody')
        for snap in (saved,stable) if damaged else (saved,stable,cold):
            sb1,sb2,pc,_=live_aliases(c.original,c.selector,r,snap)
            verify_live(self.trainer,HNS,r,snap[:RAM],sb2)
            require(not plan(b,b,hns_aliases(sb1,pc),snap[:RAM]).changes,'native damage/heal aliases differ')
        require(same_owner(self.trainer,b.party[0]) and same_owner(self.trainer,b.party[1])
                and not same_owner(self.trainer,b.boxed[0][1]),'native original trainer lineage differs')
        out=reconcile_native(s,p,self.bindings,c.original,b,s.generation)
        require(tuple((x.identity,x.revision,x.position) for x in out.entries)==
                tuple((x.identity,rev_after if x.identity==STARTER_UID else x.revision,x.position) for x in s.entries),
                'wrong canonical HP progression')
        nxt=bag_reconcile(bag,HNS_BAG,hns_native(c.original,r)[2],s.generation)
        require(nxt.shared==(POTION if damaged else ()) and nxt.buckets==bag.buckets,'regional bag changed unexpectedly')
        return out,{**fl,HNS:r},nxt
    def register_damage(self,old,saved,stable):
        require(type(old)==AcquiredStarterOwner and old.path==self.path and old.carts==self.carts
                and old.trainer==self.trainer and old.bindings[:-1]==self.bindings[:-1]
                and old.starter.revisions==self.starter.revisions[:1],'exact pre-damage starter owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R137,'exact R137 owner required')
            out,fs,nxt=self._checked_save(s,fl,bag,saved,stable)
            return self._write_locked(out,fs,nxt)
    def register_heal(self,saved,stable,cold):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(digest(fl[HNS])==DAMAGE_FLASH,'exact native damaged owner required')
            out,fs,nxt=self._checked_save(s,fl,bag,saved,stable,cold)
            return self._write_locked(out,fs,nxt)
