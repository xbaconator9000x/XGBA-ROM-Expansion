"""R151 actual native RR→H&S return after primary imported Spiritle battle."""
from xgba_spiritle_rr_battle import *

R150_OWNER='955d3dda2b655fab75f6031426ec17949003aa153828fe9958f8fc77cfad1eb0'
R151_PORTAL_FLASH='f65bd6da7686b6a6f9e82ab20c54d642eaf64cacb7619072282d3118d09f9259'
R151_PORTAL_SAVE='17c027e461af12d91d23c68db56896c4d69b98709d504d95e994e823400b05d0'
R151_PORTAL_STABLE='84c081333b1d0d9a791a08de0b54632b18cfca8c009485d03c3de0a8d5360ae5'
R151_CHIKO_RR='4fbdf6c18bc4c28f981be2f5a998b1d7edebb60ac506231e74bbee8f28f95c94'
R151_PORTAL_OWNER='5f9c3a7fc9bd600b72afc4a61aa37d6be4d808d2f12e4a12fe68410e278bebeb'
R151_HNS_STAGE='60df86b310037869212a9e97639ed86a2d2d26c79a600b0728eb2286b6c512b5'
R151_ARRIVAL_OWNER='847b172b3b6dec1dc588672cffebb9db416b716a8d42866255af08179e8e0334'
R151_HNS_ARRIVAL='bad6b5fe6dbbe365eaeacba3005d1ebb5672705d583888ef10f2dd4cdc2d371a'
R151_HNS_FINAL_FLASH='870f78af85688a07ce1ad996e39a1a9f1ac992d1dd1b4d1e627d392a0a6f183d'
R151_HNS_SAVE='162e22b12751d1e5d566121fca07bbf92320a0daaf4dc2a23d119f1229da1545'
R151_HNS_STABLE='b60b2b395a7d493a57c211bfd4a9bf5aeeace6fec2598c304c894a549cb16551'
R151_HNS_COLD='4f63d20c5df66950d18184c1016aefd6ea7cc95a18819a97a4298b18a36bae77'
R151_FINAL_OWNER='0631712825a3d6531b3457f3c4321b7a087aedbab700c8e17d00719f35383ca7'

class PrimarySpiritleHnsReturnAfterBattle(PrimaryRrSpiritleBattleOwner):
    def __init__(self,*args,rr_portal_party,**kwargs):
        super().__init__(*args,**kwargs)
        q,c,z=rr_portal_party;v=self.starter.revision(6)
        require(tuple(digest(x) for x in (q,c,z))==(R150_QUILAVA,R151_CHIKO_RR,R150_SPIRITLE)
                and c==with_friendship_rr(v.view(RR).parties[0],74) and v.view(RR).parties[0][41]==73,
                'actual RR portal walking friendship differs')
        h=with_friendship_ghost(v.canonical,74);gg=with_friendship_ghost(v.view(GG).parties[0],74)
        self.starter=replace(self.starter,revisions=(*self.starter.revisions,Revision(7,h,(View(HNS,(h,),None),View(GG,(gg,),None),View(RR,(c,),None)))))
        self.bindings=(*self.bindings[:-2],self.starter,self.spiritile);verify_binding_ots(self.bindings)
        self.identity['binding_sha']=binding_pin(self.bindings);self.identity['native_rr_hns_return_origin']=R150_OWNER
        self.rr_portal_party=tuple(rr_portal_party)
    def _schema(self):return 'xgba-three-same-player-v22-primary-rr-hns-return-after-battle'
    def ordinary_rr_portal(self,old,before,saved,stable):
        require(type(old)==PrimaryRrSpiritleBattleOwner and old.path==self.path and old.carts==self.carts
                and old.trainer==self.trainer and old.bindings[:-2]==self.bindings[:-2]
                and old.starter.revisions==self.starter.revisions[:-1] and old.spiritile==self.spiritile,
                'exact previous primary R150 owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R150_OWNER and s.active==RR and s.generation==58 and bag.shared==BALL_REWARD
                    and digest(before)==R150_COLD and flash(before)==fl[RR]
                    and digest(saved)==R151_PORTAL_SAVE and digest(stable)==R151_PORTAL_STABLE
                    and flash(saved)==flash(stable) and digest(flash(saved))==R151_PORTAL_FLASH,
                    'exact native RR ordinary portal Save required')
            r=self.carts[RR];p=self.profiles[RR].native;raw=flash(saved)
            a,b=(read(p,r.original,f) for f in (fl[RR],raw))
            require(a.party==self.rr_party_after and b.party==self.rr_portal_party and a.storage==b.storage
                    and b.generation==a.generation+1 and struct.unpack_from('<hhBB',raw,b.sections[1])==(20,14,3,0)
                    and all(region(RR).capture(r.original,n.flash)==(BALL_REWARD,dict(bag.buckets)[RR]) for n in (a,b)),
                    'actual RR native ordinary portal custody differs')
            for snap,n in ((before,a),(saved,b),(stable,b)):
                verify_live(self.trainer,RR,n.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,snap)
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                require(not plan(n,n,Aliases(sb,pc),snap[:RAM]).changes,'actual RR ordinary portal live alias differs')
            out=reconcile_native(s,p,self.bindings,r.original,b,s.generation)
            require(tuple((e.identity,e.revision,e.position) for e in out.entries)==tuple(
                (e.identity,7 if e.identity==STARTER_UID else e.revision,e.position) for e in s.entries),'canonical native portal friendship differs')
            return self._write_locked(out,{**fl,RR:raw},replace(bag,generation=out.generation))
    def prepare_hns_return_after_battle(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(sha==R151_PORTAL_OWNER and s.active==RR and s.generation==59 and digest(fl[RR])==R151_PORTAL_FLASH
                and bag.shared==BALL_REWARD and raw['hns-frozen']==raw['hns-boarded'] and raw['gg-frozen']==raw['gg-before']
                and all(flash(raw[k])==fl[w] for k,w in (('rr-request',RR),('hns-frozen',HNS),('gg-frozen',GG))),
                'actual native frozen peers differ')
        r,h,g=(self.carts[w] for w in (RR,HNS,GG));rs,hs,gs=(raw[k] for k in ('rr-request','hns-frozen','gg-frozen'))
        from xgba_paged_pc_live_rr import FIELD_CB
        from xgba_tardis_pair_bag_live import portal_coords
        rf=FrozenSnapshot(rs,r.selector)
        require(rf.ram(0x030030f0,8)==FIELD_CB and rf.ram(0x020370b8,4)==struct.pack('<HH',7,14),
                'native RR→H&S selected scratch differs')
        sb,pc=struct.unpack('<II',rf.ram(0x03005008,4)+rf.ram(0x03005010,4))
        rn=read(self.profiles[RR].native,r.original,fl[RR]);portal_coords(RR,struct.unpack('<hhBB',rf.ram(sb,6)),struct.unpack_from('<hhBB',fl[RR],rn.sections[1]))
        verify_live(self.trainer,RR,fl[RR],rs[:RAM],struct.unpack_from('<I',rs,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,rs,portal=True)
        require(not plan(rn,rn,Aliases(sb,pc),rs[:RAM]).changes,'RR current party aliases differ')
        verify_live(self.trainer,GG,fl[GG],gs[:RAM],struct.unpack_from('<I',gs,RAM+0x500c)[0]);self.verify_bag_snapshot(GG,gs)
        require(verify_oam(self.base_hns.selector,*oam['hns-boarded'])>=0,'exact H&S short target anchor differs')
        hb,h2,hpc,_=self.scoped_hns_aliases(fl[HNS],hs,prepared_boarded=True);verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],h2)
        p=self.profiles[HNS].native;before=read(p,h.original,fl[HNS])
        provisional=make(HNS,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=stage_native(provisional,p,0,self.bindings,h.original,before)
        after=read(p,h.original,prepared.staged);out=commit_page(provisional,p,prepared,self.bindings,h.original,before,after)
        next_bag=region(RR).stage_depart(r.original,fl[RR],bag,s.generation,HNS_BAG)
        bag_only,bd=live_plan(h.original,self.base_hns.selector,before.flash,hs,next_bag,prepared_boarded=True)
        final=hns_bag_rewrite(h.original,after.flash,next_bag,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True)
        n=read(p,h.original,final)
        wanted=(self.bindings[0].revision(self.quilava_revision).view(HNS).parties[0],self.starter.revision(7).canonical,self.spiritile.revision(4).view(HNS).parties[0])
        require(n.party==wanted and n.storage==before.storage==after.storage and bag_capture(h.original,final)==bag_capture(h.original,bag_only)==(BALL_REWARD,LOCAL)
                and out.entries==s.entries,'actual H&S current projected PP/friendship/PC/bag differs')
        d=compose(plan(before,after,hns_aliases(hb,hpc),hs[:RAM]),bd)
        ew=apply_bytes(d,hs[:RAM]);candidate=ew+hs[RAM:RAM+IWRAM]+final+hs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==hs[:RAM],'H&S native return rollback differs')
        self.scoped_hns_aliases(final,candidate,prepared_boarded=True);verify_live(self.trainer,HNS,final,candidate[:RAM],h2)
        out=make(HNS,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==HNS else x for x in out.caches))
        new={**fl,HNS:final};self._validate(out,new);self._validate_bag(out,new,next_bag)
        return sha,out,new,next_bag,candidate
    def publish_hns_return_after_battle(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_hns_return_after_battle(raw,oam)
        require(staged==candidate and digest(staged)==R151_HNS_STAGE,'actual native H&S combined readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale actual H&S return owner')
            return self._write_locked(out,new,bag)
    def ordinary_hns_save_after_battle(self,arrival,saved,stable):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(sha==R151_ARRIVAL_OWNER and s.active==HNS and s.generation==60 and bag.shared==BALL_REWARD
                    and digest(arrival)==R151_HNS_ARRIVAL and flash(arrival)==fl[HNS]
                    and digest(saved)==R151_HNS_SAVE and digest(stable)==R151_HNS_STABLE and flash(saved)==flash(stable)
                    and digest(flash(saved))==R151_HNS_FINAL_FLASH,'exact actual H&S native ordinary Save required')
            h=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved)
            a,b=(read(p,h.original,v) for v in (fl[HNS],raw))
            wanted=(self.bindings[0].revision(self.quilava_revision).view(HNS).parties[0],self.starter.revision(7).canonical,self.spiritile.revision(4).view(HNS).parties[0])
            require(a.party==b.party==wanted and a.storage==b.storage and b.generation==a.generation+1
                    and all(same_owner(self.trainer,v) for v in b.party) and not same_owner(self.trainer,b.boxed[0][1])
                    and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(23,14,0,0)
                    and all(bag_capture(h.original,n.flash)==(BALL_REWARD,LOCAL) for n in (a,b)),
                    'actual H&S return ordinary Save changed unrelated custody')
            for snap,n in ((arrival,a),(saved,b),(stable,b)):
                sb1,sb2,pc,_=self.scoped_hns_aliases(n.flash,snap)
                verify_live(self.trainer,HNS,n.flash,snap[:RAM],sb2)
                require(not plan(n,n,hns_aliases(sb1,pc),snap[:RAM]).changes,'actual H&S normal Save aliases differ')
            out=make(HNS,61,s.boxes,s.entries,self.bindings,tuple(replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=61) if x.world==HNS else x for x in s.caches))
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=61))
    def verify_hns_cold_after_battle(self,cold):
        s,fl,sha,bag=self.recover_joint()
        require(sha==R151_FINAL_OWNER and s.active==HNS and s.generation==61 and bag.shared==BALL_REWARD and digest(cold)==R151_HNS_COLD
                and flash(cold)==fl[HNS] and digest(fl[HNS])==R151_HNS_FINAL_FLASH,'exact H&S actual cold owner differs')
        h=self.carts[HNS];n=read(self.profiles[HNS].native,h.original,fl[HNS])
        sb1,sb2,pc,_=self.scoped_hns_aliases(fl[HNS],cold)
        verify_live(self.trainer,HNS,fl[HNS],cold[:RAM],sb2)
        require(not plan(n,n,hns_aliases(sb1,pc),cold[:RAM]).changes and n.generation==18
                and n.party==(self.bindings[0].revision(self.quilava_revision).view(HNS).parties[0],self.starter.revision(7).canonical,self.spiritile.revision(4).view(HNS).parties[0])
                and all(same_owner(self.trainer,x) for x in n.party) and not same_owner(self.trainer,n.boxed[0][1])
                and bag_capture(h.original,fl[HNS])==(BALL_REWARD,LOCAL),'actual returned H&S cold card/PC/bag differs')
        return dict(owner=sha,flash=digest(fl[HNS]),snapshot=digest(cold),native_generation=n.generation)
