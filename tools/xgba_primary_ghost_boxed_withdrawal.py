"""Exact native primary PC withdrawal after uninterrupted R156 transfer.
The native Ghost boxed representation lacks current HP. The canonical HP is
retained until an actual ordinary withdrawal heals the card. Only this narrow
observed mutation is registered; unknown foreign projections remain refused.
"""
from xgba_primary_ghost_boxed_transfer import *

ARRIVAL_OWNER='1179a994ed31fde30907cd786037a9c7a39928fd36a71b7bd907f0f75c82cc17'
ARRIVAL='b359696d850c2808f6eeea002ba9fb0f6f58ed7d05d9a0dd50b0e2b11295d2e2'
ARRIVAL_FLASH='b8004f82e871837e2e18a2c6c8b8a03267fa97684ec589c903569044756da12b'
NATIVE_WITHDRAW='d9e46069324e219e141958d9850c813f9870ae0f365e89742aecf7b7fae32cf3'
NATIVE_FLASH='9947cc17541029a7cb42e010a014e6f1ced257185c65ede8963a07420688bf17'
NATIVE_COMPLETE='a13a59fcc17a90ca3ba76c76764ec33b0b438f6430170e10e49a8b6c76e46ea3'
NATIVE_STABLE='b5ce7805be74f7ccd91c0692e6da8ac037f14c428c64aecb12507d0de14eedf9'
NATIVE_FIELD='213e4cf824b469c532b041115ec7711144d5ace239032d2d498c43d102fac67d'
NATIVE_COLD='d8b393a9efe36259499fda9cb026800c84859f54cc35e2fbfc20efbf2b8771b8'
NATIVE_PARTIAL='84e7ea7ec36e4d15c5f7220676373e5d842783c8a0e779d7d07c25d8abbdcd6c'

class PrimaryGhostBoxedWithdrawal(PrimaryGhostBoxedTransfer):
    @classmethod
    def from_native(cls,old,actual):
        require(type(old)==PrimaryGhostBoxedTransfer,'exact prior primary Ghost owner required')
        result=cls.__new__(cls);result.__dict__.update(old.__dict__);result.identity=dict(old.identity)
        q,c,sp=actual;qb=result.bindings[0];qr=qb.revision(result.quilava_revision)
        qnext=next((r for r in qb.revisions if qb.rank(r.number)==67),None)
        require(qb.rank(qr.number)==66 and qnext is not None and q==qnext.view(GG).parties[0]
                and q==with_friendship_ghost(qr.view(GG).parties[0],67)
                and c==result.starter.revision(8).view(GG).parties[0],'unreviewed native walking mutation')
        result.quilava_revision=qnext.number
        canonical=result.spiritile.revision(4).canonical
        healed=observed_ghost_withdrawal_hp(canonical,sp)
        result.spiritile=replace(result.spiritile,revisions=(*result.spiritile.revisions,Revision(5,healed,(View(GG,(healed,),None),))))
        result.bindings=(*result.bindings[:-1],result.spiritile);verify_binding_ots(result.bindings)
        result.identity['binding_sha']=binding_pin(result.bindings)
        result.identity['primary_ghost_withdrawal_origin']=ARRIVAL_OWNER
        return result
    def _schema(self):return 'xgba-three-same-player-v25-primary-ghost-boxed-withdrawal'
    def ordinary_withdraw(self,old,arrival,withdraw,partial,saved,stable,field,cold):
        require(type(old)==PrimaryGhostBoxedTransfer and old.path==self.path and old.carts==self.carts and old.trainer==self.trainer
                and old.bindings[:-1]==self.bindings[:-1] and self.spiritile.revisions[:-1]==old.spiritile.revisions,
                'exact primary owner and uninterrupted native withdrawal required')
        require(tuple(digest(x) for x in (arrival,withdraw,partial,saved,stable,field,cold))==
                (ARRIVAL,NATIVE_WITHDRAW,NATIVE_PARTIAL,NATIVE_COMPLETE,NATIVE_STABLE,NATIVE_FIELD,NATIVE_COLD),
                'exact actual native withdrawal UI/Save/cold receipts required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require((sha,s.active,s.generation)==(ARRIVAL_OWNER,GG,66)
                    and flash(arrival)==flash(withdraw)==fl[GG] and digest(fl[GG])==ARRIVAL_FLASH
                    and flash(saved)==flash(stable)==flash(field)==flash(cold)
                    and digest(flash(saved))==NATIVE_FLASH,'exact primary native Flash required')
            g=self.carts[GG];p=self.profiles[GG].native;r=flash(saved)
            try:read(p,g.original,flash(partial))
            except ValueError as e:require('Newer corrupt or incomplete save bank' in str(e),'unexpected partial native bank error')
            else:raise ValueError('partial native bank unexpectedly accepted')
            a,b=(read(p,g.original,x) for x in (fl[GG],r))
            prior=next(e for e in s.entries if e.identity==SPIRITILE_UID)
            require(prior.position==Logical('box',0) and prior.revision==4 and u16(prior.canonical,86)==14
                    and a.generation==6 and b.generation==7
                    and b.party==(self.bindings[0].revision(self.quilava_revision).view(GG).parties[0],a.party[1],
                                 self.spiritile.revision(5).canonical)
                    and a.boxed[0]==(0,prior.canonical[:80]) and b.boxed==a.boxed[1:]
                    and a.storage[:4]==b.storage[:4] and a.storage[84:]==b.storage[84:] and b.storage[4:84]==bytes(80)
                    and struct.unpack_from('<hhBB',r,b.sections[1])==(15,11,5,4)
                    and all(region(GG).capture(g.original,n.flash)==(BALL_REWARD,dict(bag.buckets)[GG]) for n in (a,b))
                    and all(same_owner(self.trainer,x) for x in b.party) and not same_owner(self.trainer,b.boxed[0][1]),
                    'native withdrawal changed unrelated custody')
            observed_ghost_withdrawal_hp(prior.canonical,b.party[2])
            require(withdraw[0x24284:0x24284+300]==b''.join(b.party),'native live withdrawal party differs')
            pc=struct.unpack_from('<I',withdraw,RAM+0x5010)[0]-0x02000000
            require(withdraw[pc+4:pc+84]==bytes(80) and withdraw[pc+84:pc+164]==b.boxed[0][1],
                    'native live withdrawal box differs')
            for snap,n in ((arrival,a),(saved,b),(stable,b),(field,b),(cold,b)):
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                verify_live(self.trainer,GG,n.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
                self.verify_bag_snapshot(GG,snap)
                require(not plan(n,n,Aliases(sb,pc),snap[:RAM]).changes,'actual native aliases differ')
            out=reconcile_native(s,p,self.bindings,g.original,b,s.generation)
            want={e.identity:(5 if e.identity==SPIRITILE_UID else self.quilava_revision if e.identity==QUILAVA else e.revision,
                              Logical('party',2) if e.identity==SPIRITILE_UID else e.position) for e in s.entries}
            require({e.identity:(e.revision,e.position) for e in out.entries}==want,'canonical actual withdrawal drift')
            return self._write_locked(out,{**fl,GG:r},replace(bag,generation=out.generation))
