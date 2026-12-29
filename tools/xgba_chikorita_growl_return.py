"""R140 actual RR sidecar Growl, native PP/HP mutation and H&S return."""
from xgba_chikorita_rr_review import *
from xgba_tardis_party import pack_record,put16

R139='d86f82f4ddebffea728712d411e94cca5fde3e6ba739bf987712a22bd004ea1b'
RR_GROWL_FLASH='0b765500345713c2b940893c45be110d3b5b26963e757b55fc26fe7e37a95c76'
RR_GROWL_SAVE='c64ed28824187a9c8abc38f3943b6bae6f0c62bed9ddd47275fb3cb39096d9f5'
RR_GROWL_STABLE='0ec38696ac15c95dc3cba85afae4d902ee8d4a8e9452adde70c3bd96b924da15'
RR_GROWL_COLD='b3fb5040595595cfe74758e7fe89a08a7c7f08ad4fb612ca16c67c1ae3f0550c'
RR_CHANGED_CARD='a3e3311c10e6438e6b15d3e81c40b2545e757aa0d18f55aab80f692a03914908'
HNS_CHANGED_CARD='335f409ac5cb605f6d7fe5d875d01f80cdf31d49a92b3d0365c180720f3ec2ac'

def origin_growl_card(origin,rr_before,rr_after):
    require(digest(origin)==STARTER_CARD and digest(rr_before)==RR_CARD and digest(rr_after)==RR_CHANGED_CARD
            and uid(origin)==uid(rr_before)==uid(rr_after)==STARTER_UID
            and tuple((i,a,b) for i,(a,b) in enumerate(zip(rr_before,rr_after)) if a!=b)==((53,40,39),(86,19,15))
            and u16(rr_after,88)==19 and u32(rr_after,36)==134,
            'exact observed RR Growl PP/HP mutation required')
    pid,ot,parts=unpack_record(origin);a=bytearray(parts['A']);a[9]=rr_after[53]
    h=bytearray(origin[:32]);put16(h,30,u16(rr_after,88)-u16(rr_after,86))
    tail=bytearray(origin[80:]);put16(tail,6,u16(rr_after,86))
    projected=pack_record(h,{**parts,'A':bytes(a)},tail)
    p,o,now=unpack_record(projected)
    require(digest(projected)==HNS_CHANGED_CARD and (p,o)==(pid,ot) and now['A']==parts['A'][:9]+bytes([39])+parts['A'][10:]
            and all(now[k]==parts[k] for k in 'GEM') and u32(now['G'],4)==135
            and u16(projected,30)==4 and u16(projected,86)==15 and u16(projected,88)==19
            and validate_mon(projected)==(pid,ot),'H&S canonical source PP/HP projection differs')
    return projected

class GrowlReturnOwner(VerifiedRROwner):
    def __init__(self,path,base_bindings,carts,trainer,retired_bucket,card,damaged,rr_changed):
        super().__init__(path,base_bindings,carts,trainer,retired_bucket,card,damaged)
        self.hns_changed=origin_growl_card(card,self.rr_card,rr_changed)
        self.rr_changed=rr_changed
        self.starter=replace(self.starter,revisions=(*self.starter.revisions,Revision(3,self.hns_changed,
            (View(HNS,(self.hns_changed,),None),View(RR,(rr_changed,),None)))))
        self.bindings=(*self.bindings[:-1],self.starter)
        verify_binding_ots(self.bindings)
        self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['native_growl_origin']=R139
    def _schema(self):return 'xgba-three-same-player-v12-native-growl-return'
    def register_growl(self,old,saved,stable,cold):
        require(type(old)==VerifiedRROwner and old.path==self.path and old.carts==self.carts
                and old.trainer==self.trainer and old.bindings[:-1]==self.bindings[:-1]
                and old.starter.revisions==self.starter.revisions[:3],'exact R139 owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R139 and s.active==RR and s.generation==39 and not bag.shared
                    and digest(saved)==RR_GROWL_SAVE and digest(stable)==RR_GROWL_STABLE
                    and digest(cold)==RR_GROWL_COLD and flash(saved)==flash(stable)==flash(cold)
                    and digest(flash(saved))==RR_GROWL_FLASH,'exact ordinary RR Growl/HP Save and cold required')
            c=self.carts[RR];p=self.profiles[RR].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[RR],raw))
            require(b.generation==a.generation+1 and len(a.party)==len(b.party)==2
                    and b.party==(a.party[0],self.rr_changed) and b.storage==a.storage and a.party[1]==self.rr_card
                    and struct.unpack_from('<hhBB',raw,b.sections[1])==(20,14,3,0)
                    and region(RR).capture(c.original,raw)==region(RR).capture(c.original,a.flash)==((),dict(bag.buckets)[RR]),
                    'native RR move/HP Save altered unrelated custody')
            for snap in (saved,stable,cold):
                verify_live(self.trainer,RR,raw,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
                self.verify_bag_snapshot(RR,snap)
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                require(not plan(b,b,Aliases(sb,pc),snap[:RAM]).changes,'native RR Growl Save aliases differ')
            require(all(same_owner(self.trainer,x) for x in b.party) and not same_owner(self.trainer,b.boxed[0][1]),
                    'native RR same/foreign identity drift')
            out=reconcile_native(s,p,self.bindings,c.original,b,s.generation)
            require(tuple((x.identity,x.revision,x.position) for x in out.entries)==tuple(
                (x.identity,3 if x.identity==STARTER_UID else x.revision,x.position) for x in s.entries),'native canonical PP/HP progression differs')
            return self._write_locked(out,{**fl,RR:raw},replace(bag,generation=out.generation))
    def prepare_hns_growl(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==RR and s.generation==40 and digest(fl[RR])==RR_GROWL_FLASH and digest(fl[HNS])==HNS_PORTAL_FLASH and not bag.shared
                and raw['hns-frozen']==raw['hns-boarded'] and raw['gg-frozen']==raw['gg-boarded']
                and all(flash(raw[k])==fl[w] for k,w in (('rr-request',RR),('hns-frozen',HNS),('gg-frozen',GG))),
                'actual native Growl return frozen peers differ')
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
        gn=read(self.profiles[GG].native,g.original,fl[GG])
        ga=portal_aliases(self,GG,FrozenSnapshot(gs,g.selector),boarded=True)
        require(not plan(gn,gn,ga,gs[:RAM]).changes,'native Ghost dormant aliases differ')
        require(verify_oam(h.selector,*oam['hns-boarded'])>=0,'native short H&S OAM differs')
        hb,h2,hpc,_=live_aliases(h.original,h.selector,fl[HNS],hs,prepared_boarded=True)
        verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],h2)
        p=self.profiles[HNS].native;before=read(p,h.original,fl[HNS])
        require(not plan(before,before,hns_aliases(hb,hpc),hs[:RAM]).changes,'native H&S dormant aliases differ')
        provisional=make(HNS,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=stage_native(provisional,p,0,self.bindings,h.original,before)
        after=read(p,h.original,prepared.staged);out=commit_page(provisional,p,prepared,self.bindings,h.original,before,after)
        bag_next=region(RR).stage_depart(r.original,fl[RR],bag,s.generation,HNS_BAG)
        bag_only,bd=live_plan(h.original,h.selector,before.flash,hs,bag_next,prepared_boarded=True)
        final=hns_bag_rewrite(h.original,after.flash,bag_next,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True)
        n=read(p,h.original,final)
        require(n.party==after.party==(before.party[0],self.hns_changed) and n.storage==after.storage==before.storage and n.generation==after.generation
                and bag_capture(h.original,bag_only)==bag_capture(h.original,final)==((),LOCAL)
                and out.entries==s.entries,'combined native H&S Growl/HP projection differs')
        d=compose(plan(before,after,hns_aliases(hb,hpc),hs[:RAM]),bd)
        ew=apply_bytes(d,hs[:RAM]);candidate=ew+hs[RAM:RAM+IWRAM]+final+hs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==hs[:RAM],'native combined H&S rollback differs')
        live_aliases(h.original,h.selector,final,candidate,prepared_boarded=True);verify_live(self.trainer,HNS,final,candidate[:RAM],h2)
        out=make(HNS,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==HNS else x for x in out.caches))
        new={**fl,HNS:final};self._validate(out,new);self._validate_bag(out,new,bag_next)
        return sha,out,new,bag_next,candidate
    def publish_hns_growl(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_hns_growl(raw,oam)
        require(staged==candidate,'actual combined Growl/HP readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale native mutation owner')
            return self._write_locked(out,new,bag)
    def ordinary_hns_growl_save(self,saved,stable):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(s.active==HNS and s.generation==41 and not bag.shared and flash(saved)==flash(stable),'stable actual H&S Growl return Save required')
            c=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[HNS],raw))
            require(b.generation==a.generation+1 and b.party==a.party and b.storage==a.storage and b.party[1]==self.hns_changed
                    and bag_capture(c.original,raw)==((),LOCAL)
                    and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(23,14,0,0),'native H&S Growl return Save changed custody')
            for snap in (saved,stable):
                sb1,sb2,pc,_=live_aliases(c.original,c.selector,raw,snap)
                verify_live(self.trainer,HNS,raw,snap[:RAM],sb2)
                require(not plan(b,b,hns_aliases(sb1,pc),snap[:RAM]).changes,'native H&S Growl return aliases differ')
            out=make(HNS,s.generation+1,s.boxes,s.entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=s.generation+1) if x.world==HNS else x for x in s.caches))
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=out.generation))
    def verify_cold_hns_growl(self,cold):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==HNS and s.generation==42 and not bag.shared and flash(cold)==fl[HNS],'cold H&S Growl returned owner differs')
        c=self.carts[HNS];n=read(self.profiles[HNS].native,c.original,fl[HNS]);sb1,sb2,pc,_=live_aliases(c.original,c.selector,fl[HNS],cold)
        verify_live(self.trainer,HNS,fl[HNS],cold[:RAM],sb2)
        require(not plan(n,n,hns_aliases(sb1,pc),cold[:RAM]).changes and n.party[1]==self.hns_changed
                and all(same_owner(self.trainer,x) for x in n.party) and not same_owner(self.trainer,n.boxed[0][1])
                and bag_capture(c.original,fl[HNS])==((),LOCAL),'native H&S Chikorita Growl cold identity, PP/HP or bag differs')
        return dict(owner=sha,flash=digest(fl[HNS]),snapshot=digest(cold),native_generation=n.generation)
