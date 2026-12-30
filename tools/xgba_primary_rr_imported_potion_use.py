"""R161 actual native Radical Red use of one H&S-acquired Potion."""
from xgba_primary_hns_rr_potion_transfer import *
from xgba_tardis_unbound_bag_witness import POCKETS
from xgba_rr_boxed_save_guard import require_boxed_departure

ARRIVAL_OWNER='019713c35e754bbdfb1fcee096e8fb11aa66f405edabc8c86f81d071955d0bfd'
USE_FLASH='dbd6f5fd8856cb53d4c00d934058ba30770e63067d614dea4303d70644899374'
ARRIVAL='6a5e8a6f9fb3467651b2bcea6ae1d4e47eb78db1c52f7f7cc4caea858de6899a'
UI='c1fb0bee15cd76f777622d73ccd8ee04ae52dced8dba22bca33f782235ecfd60'
FIELD='4b6cfde5b8ece75a19a0210d77175d443d88b3fb597de8032eefdd514688096c'
PARTIALS=('1595e26ba67b36b3056ce07f252983722bbf6c6f9f5b26f4ec8e7801c3dfbd4d','d9566015773db86592552e532e5f967fd5a4532a010cbffa8d6f54ff9496ab79','f6f2a94deda954a40532989c0726997940c5ef85c367d4de3614bc64a8106b52')
SAVED='2cdc83834cc87c2b1a080481f0c9deaf29fee9686777f81635fa2f986071faa8'
STABLE='a47623d32ff096702b50d6f449505cb54eb91de67067dc3d2ea2fc4435ad6216'
ONE_POTION=(*BALLS_NINE,('item:POTION','single-use',1))

class PrimaryRrImportedPotionUse(PrimaryHnsRrPotionTransfer):
    @classmethod
    def from_use(cls,o,stable):
        require(type(o)==PrimaryHnsRrPotionTransfer and digest(stable)==STABLE and digest(flash(stable))==USE_FLASH,'exact actual native potion use receipt required')
        r=o.carts[RR];n=read(o.profiles[RR].native,r.original,flash(stable));st=o.starter;old=st.revision(10);rr=n.party[1]
        require(tuple((i,a,b) for i,(a,b) in enumerate(zip(old.view(RR).parties[0],rr)) if a!=b)==((86,16,19),),'actual native RR Potion must change only Chikorita HP')
        h=bytearray(old.canonical);require(u16(h,30)==3 and u16(h,86)==16 and u16(h,88)==19,'exact H&S canonical damaged card required');h[30]=0;h[86]=19;h=bytes(h)
        st=replace(st,revisions=(*st.revisions,Revision(11,h,(View(HNS,(h,),None),View(RR,(rr,),None)))))
        result=cls.__new__(cls);result.__dict__.update(o.__dict__);result.identity=dict(o.identity);result.starter=st;result.bindings=(*o.bindings[:-2],st,o.spiritile);verify_binding_ots(result.bindings);result.identity['binding_sha']=binding_pin(result.bindings);result.identity['primary_native_rr_imported_potion_use_origin']=ARRIVAL_OWNER
        return result
    def _schema(self):return 'xgba-three-same-player-v30-primary-rr-imported-potion-use'
    def ordinary_rr_use(self,o,arrival,ui,field,partials,saved,stable):
        require(type(o)==PrimaryHnsRrPotionTransfer and o.path==self.path and o.carts==self.carts and o.trainer==self.trainer,'exact native RR arrival owner required')
        require(tuple(digest(x) for x in (arrival,ui,field,saved,stable))==(ARRIVAL,UI,FIELD,SAVED,STABLE) and tuple(digest(x) for x in partials)==PARTIALS,'exact actual native Potion use/Save receipts required')
        with o._lock():
            s,fl,sha,bag=o._read_joint();require((sha,s.active,s.generation,bag.shared)==(ARRIVAL_OWNER,RR,74,TWO_POTIONS) and flash(arrival)==flash(ui)==flash(field)==fl[RR] and flash(saved)==flash(stable) and digest(flash(stable))==USE_FLASH,'exact complete primary RR native bank required')
            r=self.carts[RR];p=self.profiles[RR].native;raw=flash(stable);a,b=(read(p,r.original,v) for v in (fl[RR],raw))
            for partial in partials:
                try:read(p,r.original,flash(partial))
                except ValueError as e:require(str(e) in ('Newer corrupt or incomplete save bank refused','RR native extended save not intact; boxed departure refused'),'unexpected incomplete native bank error')
                else:raise ValueError('partial native RR bank accepted')
            require(a.generation==18 and b.generation==19 and a.storage==b.storage and b.party==(a.party[0],self.starter.revision(11).view(RR).parties[0],a.party[2]) and rr_money(a)==rr_money(b)==3000 and region(RR).capture(r.original,a.flash)==(TWO_POTIONS,dict(bag.buckets)[RR]) and region(RR).capture(r.original,b.flash)==(ONE_POTION,dict(bag.buckets)[RR]) and struct.unpack_from('<hhBB',raw,b.sections[1])==(20,14,3,0),'actual native Potion use changed unrelated custody')
            for snap,n in ((arrival,a),(saved,b),(stable,b)):
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0];verify_live(self.trainer,RR,n.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,snap);require(not plan(n,n,Aliases(sb,pc,storage_size=p.storage_size),snap[:RAM]).changes and rr_live_money(snap)==3000,'actual native RR potion Save aliases differ')
            require_boxed_departure(r.original,raw,stable[:RAM])
            # Real native item-use UI and post-use field still retain old
            # Flash. Validate exact live party, cash and pocket arrays against
            # observed later ordinary complete Save (not reconstructed Flash).
            require(ui[0x24284:0x24284+300]==b''.join(b.party) and field[0x24284:0x24284+300]==b''.join(b.party) and rr_live_money(field)==3000,'actual native unsaved HP or cash differs')
            _,_,_,arrays=region(RR).slots(r.original,raw)
            for name,addr,count in POCKETS:
                require(tuple(struct.iter_unpack('<HH',field[addr-BASE:addr-BASE+count*4]))==arrays[name],'native unsaved imported Potion pocket differs: '+name)
            out=reconcile_native(s,p,self.bindings,r.original,b,s.generation);require(out.generation==75 and tuple((e.identity,e.position,e.revision) for e in out.entries)==tuple((e.identity,e.position,11 if e.identity==STARTER_UID else e.revision) for e in s.entries),'native Potion use changed another canonical entry')
            next_bag=bag_reconcile(bag,region(RR).PROFILE,region(RR).native(r.original,raw)[2],s.generation);require(next_bag.shared==ONE_POTION and next_bag.buckets==bag.buckets,'actual native Potion consumption changed regional custody')
            return self._write_locked(out,{**fl,RR:raw},next_bag)
    def verify_cold_rr(self,cold):
        s,fl,sha,bag=self.recover_joint();require((sha,s.active,s.generation,bag.shared)==('27d305bc7db834fb353eb7940b3edb21e105addd3e6c5db4a7b8254a1742b3b8',RR,75,ONE_POTION) and digest(cold)=='cc7bb8bc520f019e57a433f9afb3355b9b6b34c02437c76a086584f27b87b7cb' and flash(cold)==fl[RR],'exact actual final native RR cold owner required')
        r=self.carts[RR];n=read(self.profiles[RR].native,r.original,fl[RR]);sb,pc=struct.unpack_from('<I',cold,RAM+0x5008)[0],struct.unpack_from('<I',cold,RAM+0x5010)[0];verify_live(self.trainer,RR,fl[RR],cold[:RAM],struct.unpack_from('<I',cold,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,cold);require_boxed_departure(r.original,fl[RR],cold=cold[:RAM])
        require(not plan(n,n,Aliases(sb,pc,storage_size=n.profile.storage_size),cold[:RAM]).changes and n.generation==19 and n.party[1]==self.starter.revision(11).view(RR).parties[0] and u16(n.party[1],86)==u16(n.party[1],88)==19 and rr_money(n)==rr_live_money(cold)==3000 and region(RR).capture(r.original,n.flash)==(ONE_POTION,dict(bag.buckets)[RR]),'actual recovered RR HP/item/cash aliases differ')
        h=self.carts[HNS];hn=read(self.profiles[HNS].native,h.original,fl[HNS]);require(digest(fl[HNS])==PORTAL_FLASH and hns_money(hn)==2600 and bag_capture(h.original,fl[HNS])==(TWO_POTIONS,LOCAL) and digest(fl[GG])=='7cb590238181969eeb7034d3a5b120fac62d7ba39e99bd82c6dbaf13b462819d','dormant H&S cash/keys or Ghost save changed')
        return dict(owner=sha,flash=digest(n.flash),snapshot=digest(cold),native_generation=n.generation)
