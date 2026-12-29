"""R150 actual current RR Spiritle Startle damage and natural walking friendship."""
from xgba_spiritle_rr_native_return import *

R150_BEFORE=RR_COLD
R150_BATTLE_BEFORE='d891da5eaba23bc4792dabb34a4902dd61f19ceecf1c9a6bbad8e9952f18c3a5'
R150_BATTLE_AFTER='d0ca823a3b4c4780d9b534d509f6fedc5b8de3f1978e9666c7ae647ffce48160'
R150_BATTLE_MID='794e497a05888c0e7070b2b6cff99bf90bb3f80bd8e1ffa635e7f09f4771710c'
R150_FLASH='c1da7e3350fd1c6cee20c9d34e5b8c1651721ef9f19272c39958d8dfc6e5622e'
R150_SAVE='efee2ff7425c0be6ef5913f41a9e8967b3b034d96acb80a8bf73c60d7e14c4db'
R150_STABLE='11eeabd5650e799bf4f362d6104dda2c91708d9c99212e5b0a2a2e4cccb78d04'
R150_COLD='6a19cf3a8107b985ddf5dcb7c69b6882f951fba05175889c91de2b3455f7a4c5'
R150_QUILAVA='044da4c1a01bbd15048ebfd23e1dd073578e68c54de84113cb2576a1b862a256'
R150_CHIKO='48b0ff5d8c66804550b017a423ad9ea51ec4054aa27b46e818edcd27f5b3181b'
R150_SPIRITLE='2541504843b3ab9d9c396cdfff14d14b7f2d01ef96b9e0bbe56264599f886d4d'

def native_rr_startle(before,mid,after):
    require(tuple(digest(x) for x in (before,mid,after))==(R150_BATTLE_BEFORE,R150_BATTLE_MID,R150_BATTLE_AFTER)
            and all(digest(flash(x))==RR_FINAL_FLASH for x in (before,mid,after)),'exact primary native battle receipts required')
    for raw,pp,enemy_hp,foe_pp in ((before,32,21,29),(mid,31,21,29),(after,31,14,28)):
        a,b=(raw[0x23be4+88*i:0x23be4+88*(i+1)] for i in (0,1))
        require(u16(a,0)==255 and struct.unpack_from('<4H',a,12)==(821,39,0,0)
                and a[32]==114 and a[33:35]==bytes((11,7)) and a[36:40]==bytes((pp,30,0,0))
                and u16(a,40)==14 and a[42]==5 and u16(a,44)==19
                and u16(b,0)==986 and b[33:35]==bytes((7,4)) and b[36]==foe_pp
                and u16(b,40)==enemy_hp and u16(b,44)==21 and b[42]==5,
                'native Spiritle move/effect/HP/PP differs')
    return dict(species=255,move=821,ability=114,pp=(32,31),hp=(14,14),sandygast_hp=(21,14))

def rr_spiritle_battle_view(record):
    """Canonical encrypted source and H&S view preserve all non-observed fields."""
    pid,ot,p=unpack_record(record);g=bytearray(p['G']);a=bytearray(p['A'])
    require(g[9]==71 and a[8]==32 and u32(g,4)==168 and p['E']==bytes(12)
            and u16(record,86)==14 and u16(record,88)==19,'prior canonical/target Spiritle differs')
    g[9]=72;a[8]=31
    return pack_record(record[:32],{**p,'G':bytes(g),'A':bytes(a)},record[80:])

class PrimaryRrSpiritleBattleOwner(PrimaryRrSpiritleReturnOwner):
    def __init__(self,*args,rr_party_after,**kwargs):
        super().__init__(*args,**kwargs)
        require(len(rr_party_after)==3 and tuple(digest(x) for x in rr_party_after)==(R150_QUILAVA,R150_CHIKO,R150_SPIRITLE),'exact primary native post-battle party required')
        q,c,z=rr_party_after;quilava=self.bindings[0];qprev=quilava.revision(QUILAVA_61)
        qrev=next((r for r in quilava.revisions if quilava.rank(r.number)==63),None)
        require(qrev is not None and quilava.rank(QUILAVA_61)==61 and qrev.canonical==q
                and q==with_friendship_rr(qprev.canonical,63),'canonical Quilava walking rank differs')
        qhs=with_friendship_ghost(qprev.view(HNS).parties[0],63)
        require(all(v.world!=HNS for v in qrev.views),'unexpected prior H&S friendship view')
        quilava=replace(quilava,revisions=tuple(replace(v,views=(*v.views,View(HNS,(qhs,),None))) if v.number==qrev.number else v for v in quilava.revisions))
        self.quilava_revision=qrev.number
        v=self.starter.revision(5);rr0=v.view(RR).parties[0]
        require(c==with_friendship_rr(rr0,73) and rr0[41]==71,'Chikorita native walking friendship differs')
        ch=with_friendship_ghost(v.canonical,73);cg=with_friendship_ghost(v.view(GG).parties[0],73)
        self.starter=replace(self.starter,revisions=(*self.starter.revisions,Revision(6,ch,(View(HNS,(ch,),None),View(GG,(cg,),None),View(RR,(c,),None)))))
        v=self.spiritile.revision(3);rr0=v.view(RR).parties[0]
        require(tuple((i,a,b) for i,(a,b) in enumerate(zip(rr0,z)) if a!=b)==((41,71,72),(52,32,31)),
                'Spiritle native PP/friendship mutation differs')
        zc=rr_spiritle_battle_view(v.canonical);zh=rr_spiritle_battle_view(v.view(HNS).parties[0])
        self.spiritile=replace(self.spiritile,revisions=(*self.spiritile.revisions,Revision(4,zc,(View(GG,(zc,),None),View(HNS,(zh,),None),View(RR,(z,),None)))))
        self.bindings=(quilava,*self.bindings[1:-2],self.starter,self.spiritile)
        verify_binding_ots(self.bindings);self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['native_rr_spiritle_battle_origin']=R149_FINAL
        self.rr_party_after=tuple(rr_party_after)
    def _schema(self):return 'xgba-three-same-player-v21-primary-rr-spiritle-battle'
    def register_rr_battle(self,old,before,battle_before,battle_mid,battle_after,saved,stable,cold):
        require(type(old)==PrimaryRrSpiritleReturnOwner and old.path==self.path and old.carts==self.carts
                and old.trainer==self.trainer and self.starter.revisions[:-1]==old.starter.revisions
                and self.spiritile.revisions[:-1]==old.spiritile.revisions and self.bindings[1:-2]==old.bindings[1:-2]
                and all(a==b for a,b in zip(self.bindings[0].revisions,old.bindings[0].revisions) if a.number!=self.quilava_revision),
                'exact primary prior RR owner required')
        native_rr_startle(battle_before,battle_mid,battle_after)
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R149_FINAL and s.active==RR and s.generation==57 and bag.shared==BALL_REWARD
                    and digest(before)==R150_BEFORE and flash(before)==fl[RR]
                    and digest(saved)==R150_SAVE and digest(stable)==R150_STABLE and digest(cold)==R150_COLD
                    and flash(saved)==flash(stable)==flash(cold) and digest(flash(saved))==R150_FLASH,
                    'exact actual native RR battle Save/cold required')
            r=self.carts[RR];p=self.profiles[RR].native;raw=flash(saved)
            a,b=(read(p,r.original,f) for f in (fl[RR],raw))
            require(b.party==self.rr_party_after and b.storage==a.storage and b.generation==a.generation+1
                    and struct.unpack_from('<hhBB',raw,b.sections[1])==(35,10,3,41)
                    and all(region(RR).capture(r.original,n.flash)==(BALL_REWARD,dict(bag.buckets)[RR]) for n in (a,b))
                    and all(same_owner(self.trainer,x) for x in b.party) and not same_owner(self.trainer,b.boxed[0][1]),
                    'actual RR wild battle changed unrelated custody')
            for snap,n in ((before,a),(saved,b),(stable,b),(cold,b)):
                verify_live(self.trainer,RR,n.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
                self.verify_bag_snapshot(RR,snap)
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                require(not plan(n,n,Aliases(sb,pc),snap[:RAM]).changes,'actual RR wild native aliases differ')
            out=reconcile_native(s,p,self.bindings,r.original,b,s.generation)
            want={QUILAVA:self.quilava_revision,STARTER_UID:6,SPIRITILE_UID:4}
            require(tuple((x.identity,x.revision,x.position) for x in out.entries)==tuple((x.identity,want.get(x.identity,x.revision),x.position) for x in s.entries),
                    'actual canonical RR native mutations differ')
            return self._write_locked(out,{**fl,RR:raw},replace(bag,generation=out.generation))
