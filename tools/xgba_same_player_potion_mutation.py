"""R135 genuine RR native Potion acquisition and friendship-only continuity.

Starting from preserved R134 circuit owner, register one actual native
ordinary Save, extend exactly the new verified RR friendship revision
into H&S, then compose shared item and canonical Pokémon projections.
"""
from xgba_same_player_three_owner import *
from xgba_hns_owner_bindings import QUILAVA,ROWLET
from xgba_shared_pc_rr_ghost import with_friendship_ghost
from xgba_shared_pc_ledger import View
from xgba_tardis_party import unpack_record
from xgba_tardis_hns_bag import rewrite as hns_bag_rewrite
from regional_bag import reconcile as bag_reconcile

R134='a67e822c77924b1d6bc537ef2e76981ddbd50b73fa390e83a526bb87cca5b1a7'
MUT_FLASH='c917e9c5e636914e633f32ff21240825a2fac59a5fbbe4c2277e4c7372c4411e'
MUT_COLD='0ac56add818ec762b9c3d6d0f94530630a1c838b2d3b7f876138f94e3754fd55'
POTION=(('item:POTION','single-use',1),)
MUT_SCHEMA='xgba-three-same-player-v8-native-potion-friendship'
FRIEND_REV=196

def extend_friendship(bindings):
    require(binding_pin(bindings)=='da9ab6569f7432ebe09bced0f2e9890a9149c3b452b0c1de03fb431413cf6127','exact R134 reviewed registry required')
    out=[]
    for b in bindings:
        if b.identity!=QUILAVA:out.append(b);continue
        old=b.revision(0);rev=b.revision(FRIEND_REV)
        require(b.rank(0)==59 and b.rank(FRIEND_REV)==60 and rev.canonical==old.canonical[:41]+bytes([60])+old.canonical[42:]
                and digest(rev.canonical)=='80fcf7e4a1ca81cbe6d9a5820cc5e60d26f0cee4eabdb1428b4f0bf944e71ce7',
                'actual RR friendship-only identity differs')
        card=old.view(HNS).parties[0]
        require(digest(card)=='079439c3492c4359c1ec3691c48efafd3ffbaa4bbf4d928aa6781e44476e5094','exact native H&S base Quilava required')
        new=with_friendship_ghost(card,60)
        pid,ot,p=unpack_record(card);npid,not_,q=unpack_record(new)
        require(pid==npid and ot==not_ and uid(card)==uid(new) and card[:28]==new[:28] and card[80:]==new[80:]
                and p['G'][9]==59 and q['G'][9]==60 and p['G'][:9]+p['G'][10:]==q['G'][:9]+q['G'][10:]
                and all(p[k]==q[k] for k in 'AEM'),'H&S friendship projection changed another native field')
        out.append(replace(b,revisions=tuple(replace(x,views=(*x.views,View(HNS,(new,),None))) if x.number==FRIEND_REV else x for x in b.revisions)))
    require(len(out)==2 and {x.identity for x in out}=={QUILAVA,ROWLET},'exact canonical roster required')
    verify_binding_ots(tuple(out));return tuple(out)

class PotionOwner(ThreeOwner):
    def __init__(self,path,base_bindings,carts,trainer,retired_bucket):
        super().__init__(path,base_bindings,carts,trainer,retired_bucket)
        self.bindings=extend_friendship(base_bindings)
        self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['native_mutation_origin']=R134
    def _schema(self):return MUT_SCHEMA
    def register_native_potion(self,old,saved,stable_save,cold):
        require(type(old)==ThreeOwner and old.path==self.path and old.carts==self.carts and old.trainer==self.trainer
                and extend_friendship(old.bindings)==self.bindings,'same exact R134 canonical owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R134 and s.active==RR and s.generation==26 and flash(saved)==flash(stable_save)==flash(cold)
                    and digest(flash(saved))==MUT_FLASH and digest(cold)==MUT_COLD,'exact real ordinary RR mutation receipt required')
            c=self.carts[RR];p=self.profiles[RR].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[RR],raw))
            require(b.generation==a.generation+1 and len(a.party)==len(b.party)==1 and
                    b.party[0]==a.party[0][:41]+bytes([60])+a.party[0][42:] and b.storage==a.storage
                    and struct.unpack_from('<hhBB',raw,b.sections[1])==(20,14,3,0),'actual native mutation beyond reviewed friendship differs')
            for snap in (saved,stable_save,cold):
                verify_live(self.trainer,RR,raw,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,snap)
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                require(not plan(b,b,Aliases(sb,pc),snap[:RAM]).changes,'actual mutation native aliases differ')
            require(region(RR).capture(c.original,fl[RR])==((),()) and region(RR).capture(c.original,raw)==(POTION,()),'actual native Potion acquisition differs')
            out=reconcile_native(s,p,self.bindings,c.original,b,s.generation)
            require(tuple((x.identity,x.revision,x.position) for x in out.entries)==tuple((x.identity,FRIEND_REV if x.identity==QUILAVA else x.revision,x.position) for x in s.entries),'mutation changed unintended canonical entry')
            bnext=bag_reconcile(bag,region(RR).PROFILE,region(RR).native(c.original,raw)[2],s.generation)
            require(bnext.shared==POTION and bnext.buckets==bag.buckets,'Potion mutation changed regional custody')
            return self._write_locked(out,{**fl,RR:raw},bnext)
    def prepare_hns_potion(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==RR and s.generation==27 and digest(fl[RR])==MUT_FLASH and bag.shared==POTION
                and raw['hns-frozen']==raw['hns-boarded'] and raw['gg-frozen']==raw['gg-boarded']
                and all(flash(raw[k])==fl[w] for k,w in (('rr-request',RR),('hns-frozen',HNS),('gg-frozen',GG))),
                'actual native mutated frozen peers differ')
        r,h,g=(self.carts[w] for w in (RR,HNS,GG));rs=raw['rr-request'];hs=raw['hns-frozen'];gs=raw['gg-frozen']
        from xgba_paged_pc_live_rr import FIELD_CB
        from xgba_tardis_pair_bag_live import portal_coords
        rf=FrozenSnapshot(rs,r.selector)
        require(rf.ram(0x030030f0,8)==FIELD_CB and rf.ram(0x020370b8,4)==struct.pack('<HH',7,14),'native RR→H&S selected scratch differs')
        sb,pc=struct.unpack('<II',rf.ram(0x03005008,4)+rf.ram(0x03005010,4))
        rn=read(self.profiles[RR].native,r.original,fl[RR])
        portal_coords(RR,struct.unpack('<hhBB',rf.ram(sb,6)),struct.unpack_from('<hhBB',fl[RR],rn.sections[1]))
        verify_live(self.trainer,RR,fl[RR],rs[:RAM],struct.unpack_from('<I',rs,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,rs,portal=True)
        require(not plan(rn,rn,Aliases(sb,pc),rs[:RAM]).changes,'mutated RR live card aliases differ')
        verify_live(self.trainer,GG,fl[GG],gs[:RAM],struct.unpack_from('<I',gs,RAM+0x500c)[0]);self.verify_bag_snapshot(GG,gs,portal=True)
        require(verify_oam(h.selector,*oam['hns-boarded'])>=0,'native short H&S OAM differs')
        hb,h2,hpc,_=live_aliases(h.original,h.selector,fl[HNS],hs,prepared_boarded=True)
        verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],h2)
        p=self.profiles[HNS].native;before=read(p,h.original,fl[HNS])
        provisional=make(HNS,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=stage_native(provisional,p,0,self.bindings,h.original,before)
        after=read(p,h.original,prepared.staged);out=commit_page(provisional,p,prepared,self.bindings,h.original,before,after)
        bag_next=region(RR).stage_depart(r.original,fl[RR],bag,s.generation,HNS_BAG)
        bag_only,bd=live_plan(h.original,h.selector,before.flash,hs,bag_next,prepared_boarded=True)
        final=hns_bag_rewrite(h.original,after.flash,bag_next,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True)
        n=read(p,h.original,final)
        require(n.party==after.party and n.storage==after.storage and n.generation==after.generation
                and bag_capture(h.original,bag_only)==bag_capture(h.original,final)==(POTION,LOCAL)
                and out.entries==s.entries,'combined native H&S friendship/Potion projection differs')
        d=compose(plan(before,after,hns_aliases(hb,hpc),hs[:RAM]),bd)
        ew=apply_bytes(d,hs[:RAM]);candidate=ew+hs[RAM:RAM+IWRAM]+final+hs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==hs[:RAM],'native combined H&S rollback differs')
        live_aliases(h.original,h.selector,final,candidate,prepared_boarded=True);verify_live(self.trainer,HNS,final,candidate[:RAM],h2)
        out=make(HNS,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==HNS else x for x in out.caches))
        new={**fl,HNS:final};self._validate(out,new);self._validate_bag(out,new,bag_next)
        return sha,out,new,bag_next,candidate
    def publish_hns_potion(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_hns_potion(raw,oam)
        require(staged==candidate,'actual combined Potion/Quilava readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale native mutation owner')
            return self._write_locked(out,new,bag)
    def ordinary_hns_potion_save(self,saved,stable_save):
        with self._lock():
            s,fl,sha,bag=self._read_joint();require(s.active==HNS and s.generation==28 and flash(saved)==flash(stable_save),'actual H&S Potion Save required')
            c=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[HNS],raw))
            require(b.generation==a.generation+1 and b.party==a.party and b.storage==a.storage and bag_capture(c.original,raw)==(POTION,LOCAL)
                    and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(23,14,0,0),'native H&S Potion Save differs')
            for snap in (saved,stable_save):
                sb1,sb2,pc,_=live_aliases(c.original,c.selector,raw,snap);verify_live(self.trainer,HNS,raw,snap[:RAM],sb2)
                require(not plan(b,b,hns_aliases(sb1,pc),snap[:RAM]).changes,'native H&S Potion Save aliases differ')
            out=make(HNS,s.generation+1,s.boxes,s.entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=s.generation+1) if x.world==HNS else x for x in s.caches))
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=out.generation))
    def verify_cold_hns_potion(self,cold):
        s,fl,sha,bag=self.recover_joint();require(s.active==HNS and s.generation==29 and flash(cold)==fl[HNS],'cold active mutated H&S owner differs')
        c=self.carts[HNS];n=read(self.profiles[HNS].native,c.original,fl[HNS])
        sb1,sb2,pc,_=live_aliases(c.original,c.selector,fl[HNS],cold);verify_live(self.trainer,HNS,fl[HNS],cold[:RAM],sb2)
        require(not plan(n,n,hns_aliases(sb1,pc),cold[:RAM]).changes and n.generation==7 and same_owner(self.trainer,n.party[0])
                and not same_owner(self.trainer,n.boxed[0][1]) and unpack_record(n.party[0])[2]['G'][9]==60
                and bag_capture(c.original,fl[HNS])==(POTION,LOCAL),'cold H&S Potion/friendship or provenance differs')
        return {'owner':sha,'flash':digest(fl[HNS]),'snapshot':digest(cold),'native_generation':n.generation}
