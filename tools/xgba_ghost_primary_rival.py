"""R143 genuine mandatory Ghost rival, exact battle-derived canonical revision.

Native post-rival heal pads unused PP bytes with 35. These bytes remain in
the exact Ghost-native views; they do not create moves. The H&S-origin
canonical projection preserves zero unused PP bytes, native Ghost origin
Spiritle remains an exact opaque source record with no foreign view.
"""
from xgba_ghost_primary_starter import *
from xgba_tardis_party import put32

R142='2ba554a4502eee528c5744972f416b8bdb362ce19f5036eb759aedf5e6f20e45'
RIVAL_FLASH='61fe85af245a40aea2de681794424b4df9a53478371d470813cc276e29eb07c3'
RIVAL_SAVE='1c91741951142bb366f3148ee2db38248dbf30d9d5a94a8472efa58d82c8cea4'
RIVAL_STABLE='f55df45b46de19d194ea11d4f8dab7a505511953025ee50d358e5338926fdb23'
RIVAL_COLD='7fb119719eea6fef01d5c7512ea9f6e7ffdb3c1d022bd7fa45a79ddecb66fe89'
RIVAL_POST='adf20fbc0a28b621c401d3ceb797e4abdaccec463fb5a53828ce22e061e4730f'
RIVAL_GG_CHIKO='9d9ac09a9bb83c2a7848da29d2a67275e5e56d57deab0b6550b828f4172e5aeb'
RIVAL_HNS_CHIKO='5160c969ea1de5af545f3a0e74f578836ae7d64ca17b49f3d7390a7ffcc571f8'
RIVAL_SPIRITLE='66a340eae6d90b4261f13ed9b6105e40c9a67bfb021f146553e1a4e2d7ac2d93'
BALL_REWARD=(('item:POKE_BALL','single-use',10),)

def reviewed_heal(before,after,old_sha,new_sha,*,chikorita):
    require((digest(before),digest(after))==(old_sha,new_sha)
            and before[:28]==after[:28] and before[30:32]==after[30:32]
            and before[80:86]==after[80:86] and before[88:]==after[88:],
            'exact native rival card receipts required')
    pid,ot,p=unpack_record(before);pp,oo,q=unpack_record(after)
    g=bytearray(p['G']);put32(g,4,168)
    a=bytearray(p['A'])
    if chikorita:a[9]=40
    a[10:12]=b'\x23\x23'
    require((pid,ot)==(pp,oo) and u32(p['G'],4)==135 and q['G']==g and q['A']==a
            and q['E']==p['E']==bytes(12) and q['M']==p['M']
            and u16(after,86)==u16(after,88)==19 and u16(before,86)==(15 if chikorita else 19),
            'native rival XP/automatic heal or unused-slot padding differs')
    return after

def origin_chikorita_after_rival(origin,native_before,native_after):
    reviewed_heal(native_before,native_after,GG_CARD,RIVAL_GG_CHIKO,chikorita=True)
    require(digest(origin)==HNS_CHANGED_CARD and uid(origin)==uid(native_after)==STARTER_UID,
            'exact source Chikorita required')
    pid,ot,p=unpack_record(origin);g=bytearray(p['G']);put32(g,4,168)
    a=bytearray(p['A']);a[9]=40
    header=bytearray(origin[:32]);put16(header,30,0);tail=bytearray(origin[80:]);put16(tail,6,19)
    out=pack_record(header,{**p,'G':bytes(g),'A':bytes(a)},tail)
    require(digest(out)==RIVAL_HNS_CHIKO and validate_mon(out)==(pid,ot) and a[10:12]==bytes(2)
            and p['E']==bytes(12),'canonical H&S projected XP/HP/PP/origin differs')
    return out

class PrimaryGhostRivalOwner(PrimaryGhostStarterOwner):
    def __init__(self,*args,spiritile,gg_chiko_after,spiritle_after):
        super().__init__(*args,spiritile=spiritile)
        chiko=origin_chikorita_after_rival(self.hns_changed,self.gg_card,gg_chiko_after)
        spiritle=reviewed_heal(spiritile,spiritle_after,SPIRITILE_CARD,RIVAL_SPIRITLE,chikorita=False)
        self.gg_rival_chiko=gg_chiko_after;self.gg_rival_spiritle=spiritle
        self.starter=replace(self.starter,revisions=(*self.starter.revisions,Revision(4,chiko,
            (View(HNS,(chiko,),None),View(GG,(gg_chiko_after,),None)))))
        self.spiritile=replace(self.spiritile,revisions=(*self.spiritile.revisions,Revision(1,spiritle,
            (View(GG,(spiritle,),None),))))
        self.bindings=(*self.bindings[:-2],self.starter,self.spiritile);verify_binding_ots(self.bindings)
        self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['primary_ghost_rival_origin']=R142
    def _schema(self):return 'xgba-three-same-player-v15-primary-ghost-rival'
    def register_primary_rival(self,old,before,post,saved,stable,cold):
        require(type(old)==PrimaryGhostStarterOwner and old.path==self.path and old.carts==self.carts
                and old.trainer==self.trainer and self.bindings[:-2]==old.bindings[:-2]
                and self.starter.revisions[:-1]==old.starter.revisions
                and self.spiritile.revisions[:-1]==old.spiritile.revisions,'exact R142 owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R142 and s.active==GG and s.generation==46 and not bag.shared
                    and digest(before)==SPIRITILE_COLD and flash(before)==fl[GG]
                    and digest(post)==RIVAL_POST and flash(post)==fl[GG]
                    and digest(saved)==RIVAL_SAVE and digest(stable)==RIVAL_STABLE and digest(cold)==RIVAL_COLD
                    and flash(saved)==flash(stable)==flash(cold) and digest(flash(saved))==RIVAL_FLASH,
                    'exact primary native rival Save/cold and post-battle readback required')
            c=self.carts[GG];p=self.profiles[GG].native;r=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[GG],r))
            require(len(a.party)==3 and b.party==(a.party[0],self.gg_rival_chiko,self.gg_rival_spiritle)
                    and b.storage==a.storage and b.generation==a.generation+1
                    and struct.unpack_from('<hhBB',r,b.sections[1])==(6,8,4,3)
                    and region(GG).capture(c.original,a.flash)==((),dict(bag.buckets)[GG])
                    and region(GG).capture(c.original,r)==(BALL_REWARD,dict(bag.buckets)[GG])
                    and all(same_owner(self.trainer,x) for x in b.party)
                    and not same_owner(self.trainer,b.boxed[0][1]),'native rival changed unrelated custody')
            # Native lead was Chikorita during this battle. Post-rival script
            # already healed before the field dialogue; native records here
            # must match the later ordinary Save, despite slot order.
            require(tuple(post[0x24284+i*100:0x24284+(i+1)*100] for i in range(3))
                    ==(b.party[1],b.party[0],b.party[2]),'exact post-battle RAM cards differ')
            for snap,n in ((before,a),(saved,b),(stable,b),(cold,b)):
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                verify_live(self.trainer,GG,n.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
                self.verify_bag_snapshot(GG,snap)
                require(not plan(n,n,Aliases(sb,pc),snap[:RAM]).changes,'native rival live aliases differ')
            out=reconcile_native(s,p,self.bindings,c.original,b,s.generation)
            require(tuple((x.identity,x.revision,x.position) for x in out.entries)==tuple(
                (x.identity,4 if x.identity==STARTER_UID else 1 if x.identity==SPIRITILE_UID else x.revision,x.position)
                for x in s.entries),'canonical rival progression differs')
            nxt=bag_reconcile(bag,region(GG).PROFILE,region(GG).native(c.original,r)[2],s.generation)
            require(nxt.shared==BALL_REWARD and nxt.buckets==bag.buckets,'native Poké Ball reward custody differs')
            return self._write_locked(out,{**fl,GG:r},nxt)
