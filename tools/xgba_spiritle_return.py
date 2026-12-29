"""R145 actual primary Ghost → H&S return with the common Spiritle mount."""
from xgba_common_hns_spiritle_mount import *

R144='963dc9f50aa07a6c0a7bb32ae098e28385d70e818a3e6b88a4cdc284be4f7051'
PORTAL_FLASH='f2357d2f4cb3a9fda3c54744193a78ba2caa013687204f593727e9e2487bd8b6'
PORTAL_SAVE='16856bb98c1aa8a952c13da14d79e8b88a8aa25c1985a939efd2e752c8dba047'
PORTAL_STABLE='641c00d766cf5e07ba97f87d2ae00bc037ed291d2bfa3830c01f9b829dd67c5f'
PORTAL_OWNER='b4cc60f2ec2bf9a9d9f74f68586873a98bbb05e0b7b15b3c3413135edbef33ed'
ARRIVAL_OWNER='b6aa99a0e885ba35aa1054fa7a4fe3a07db4631d3a607073179423fb7f50029e'
ACTUAL_STAGE='a138a4ad7aeb867cfb8bd97b9e2ebf15abfcb36ed2fd34b4a6c51121ed067365'
ACTUAL_FLASH='ad8496a9f71eb36d3b6b77b4aa17304580b3c2d3131a1842b3043db4efe1c929'
ACTUAL_SAVE='bc8004d2ed9074104b99de924c6d699bf030fe90c02fcc1df2e7642fa6129bc9'
ACTUAL_STABLE='3035f09109ad52c06625a9cde9b16025c50c1d2567740bfa8ba05aad92027bc1'
ACTUAL_COLD='40ffbc1d95aff416eef05f66c7e0984080bec0b694a49084000942b587543e48'
ACTUAL_FINAL_OWNER='f696a73f2d7facf2fca4bc2f183abc5ae43c4d3b6c95fb50bced2446cbc9d1bf'

class HnsSpiritleReturnOwner(CommonHnsSpiritleOwner):
    def ordinary_ghost_portal_walk(self,before,saved,stable):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(sha==R144 and s.active==GG and s.generation==48 and bag.shared==BALL_REWARD
                    and digest(before)==RIVAL_COLD and flash(before)==fl[GG]
                    and digest(saved)==PORTAL_SAVE and digest(stable)==PORTAL_STABLE
                    and flash(saved)==flash(stable) and digest(flash(saved))==PORTAL_FLASH,'exact normal walk from primary lab to native portal required')
            c=self.carts[GG];p=self.profiles[GG].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[GG],raw))
            require(b.generation==a.generation+1 and a.party==b.party and a.storage==b.storage
                    and struct.unpack_from('<hhBB',raw,b.sections[1])==(25,14,3,0)
                    and region(GG).capture(c.original,raw)==(BALL_REWARD,dict(bag.buckets)[GG]),'ordinary Ghost portal Save custody differs')
            for snap,n in ((before,a),(saved,b),(stable,b)):
                verify_live(self.trainer,GG,n.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0]);self.verify_bag_snapshot(GG,snap)
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                require(not plan(n,n,Aliases(sb,pc),snap[:RAM]).changes,'native ordinary walk Save aliases differ')
            out=make(GG,49,s.boxes,s.entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=49) if x.world==GG else x for x in s.caches))
            return self._write_locked(out,{**fl,GG:raw},replace(bag,generation=49))
    def prepare_hns_spiritle(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(sha==PORTAL_OWNER and s.active==GG and s.generation==49 and digest(fl[GG])==PORTAL_FLASH
                and bag.shared==BALL_REWARD and raw['hns-frozen']==raw['hns-boarded']
                and raw['rr-frozen']==raw['rr-boarded']
                and all(flash(raw[k])==fl[w] for k,w in (('gg-request',GG),('rr-frozen',RR),('hns-frozen',HNS))),
                'actual primary Ghost/H&S frozen mirrors differ')
        h,r,g=(self.carts[w] for w in (HNS,RR,GG));gs,rs,hs=(raw[k] for k in ('gg-request','rr-frozen','hns-frozen'))
        from xgba_paged_pc_live_rr import FIELD_CB
        from xgba_tardis_pair_bag_live import portal_coords
        gf=FrozenSnapshot(gs,g.selector)
        require(gf.ram(0x030030f0,8)==FIELD_CB and gf.ram(0x020370b8,4)==struct.pack('<HH',7,14),'native primary Ghost→H&S selected scratch differs')
        sb,pc=struct.unpack('<II',gf.ram(0x03005008,4)+gf.ram(0x03005010,4))
        gn=read(self.profiles[GG].native,g.original,fl[GG])
        portal_coords(GG,struct.unpack('<hhBB',gf.ram(sb,6)),struct.unpack_from('<hhBB',fl[GG],gn.sections[1]))
        verify_live(self.trainer,GG,fl[GG],gs[:RAM],struct.unpack_from('<I',gs,RAM+0x500c)[0]);self.verify_bag_snapshot(GG,gs,portal=True)
        require(not plan(gn,gn,Aliases(sb,pc),gs[:RAM]).changes,'native Ghost source party aliases differ')
        verify_live(self.trainer,RR,fl[RR],rs[:RAM],struct.unpack_from('<I',rs,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,rs,portal=True)
        rn=read(self.profiles[RR].native,r.original,fl[RR])
        ra=portal_aliases(self,RR,FrozenSnapshot(rs,r.selector),boarded=True)
        require(not plan(rn,rn,ra,rs[:RAM]).changes,'native dormant RR party aliases differ')
        require(digest(h.selector)==HNS_SPIRITLE_MOUNT and verify_oam(self.base_hns.selector,*oam['hns-boarded'])>=0,'exact native H&S target OAM differs')
        hb,h2,hpc,_=self.scoped_hns_aliases(fl[HNS],hs,prepared_boarded=True)
        verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],h2)
        p=self.profiles[HNS].native;before=read(p,h.original,fl[HNS])
        provisional=make(HNS,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=stage_native(provisional,p,0,self.bindings,h.original,before)
        after=read(p,h.original,prepared.staged);out=commit_page(provisional,p,prepared,self.bindings,h.original,before,after)
        nxt=region(GG).stage_depart(g.original,fl[GG],bag,s.generation,HNS_BAG)
        bag_after,bd=live_plan(h.original,self.base_hns.selector,before.flash,hs,nxt,prepared_boarded=True)
        final=hns_bag_rewrite(h.original,after.flash,nxt,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True)
        n=read(p,h.original,final)
        require(digest(final)==HNS_DIAGNOSTIC_FLASH and n.party==(before.party[0],self.starter.revision(4).canonical,self.hns_spiritle)
                and n.storage==after.storage==before.storage and bag_capture(h.original,bag_after)==bag_capture(h.original,final)==(BALL_REWARD,LOCAL)
                and out.entries==s.entries,'actual native return projection differs from reviewed isolated target')
        d=compose(plan(before,after,hns_aliases(hb,hpc),hs[:RAM]),bd)
        ew=apply_bytes(d,hs[:RAM]);candidate=ew+hs[RAM:RAM+IWRAM]+final+hs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==hs[:RAM],'actual native H&S return rollback differs')
        self.scoped_hns_aliases(final,candidate,prepared_boarded=True)
        verify_live(self.trainer,HNS,final,candidate[:RAM],h2)
        out=make(HNS,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==HNS else x for x in out.caches))
        new={**fl,HNS:final};self._validate(out,new);self._validate_bag(out,new,nxt)
        return sha,out,new,nxt,candidate
    def publish_hns_spiritle(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_hns_spiritle(raw,oam)
        require(staged==candidate and digest(staged)==ACTUAL_STAGE,'actual native H&S return readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale H&S return owner')
            return self._write_locked(out,new,bag)
    def ordinary_hns_spiritle_save(self,saved,stable):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(sha==ARRIVAL_OWNER and s.active==HNS and s.generation==50 and bag.shared==BALL_REWARD
                    and digest(saved)==ACTUAL_SAVE and digest(stable)==ACTUAL_STABLE
                    and flash(saved)==flash(stable) and digest(flash(saved))==ACTUAL_FLASH,'stable actual H&S ordinary Save required')
            c=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[HNS],raw))
            require(b.generation==a.generation+1 and b.party==a.party and b.storage==a.storage and b.party[2]==self.hns_spiritle
                    and bag_capture(c.original,raw)==(BALL_REWARD,LOCAL)
                    and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(23,14,0,0),'actual H&S ordinary Save changed unrelated custody')
            for snap in (saved,stable):
                sb1,sb2,pc,_=self.scoped_hns_aliases(raw,snap)
                verify_live(self.trainer,HNS,raw,snap[:RAM],sb2)
                require(not plan(b,b,hns_aliases(sb1,pc),snap[:RAM]).changes,'actual H&S Save aliases differ')
            out=make(HNS,51,s.boxes,s.entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=51) if x.world==HNS else x for x in s.caches))
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=51))
    def verify_hns_spiritle_cold(self,cold):
        s,fl,sha,bag=self.recover_joint()
        require(sha==ACTUAL_FINAL_OWNER and s.active==HNS and s.generation==51 and bag.shared==BALL_REWARD
                and digest(cold)==ACTUAL_COLD and flash(cold)==fl[HNS],'actual H&S cold owner differs')
        c=self.carts[HNS];n=read(self.profiles[HNS].native,c.original,fl[HNS])
        sb1,sb2,pc,_=self.scoped_hns_aliases(fl[HNS],cold)
        verify_live(self.trainer,HNS,fl[HNS],cold[:RAM],sb2)
        require(not plan(n,n,hns_aliases(sb1,pc),cold[:RAM]).changes and n.party[1]==self.starter.revision(4).canonical
                and n.party[2]==self.hns_spiritle and all(same_owner(self.trainer,x) for x in n.party)
                and not same_owner(self.trainer,n.boxed[0][1]) and bag_capture(c.original,fl[HNS])==(BALL_REWARD,LOCAL),
                'cold actual H&S Spiritle/Chikorita/PC/bag differs')
        return dict(owner=sha,flash=digest(fl[HNS]),snapshot=digest(cold),native_generation=n.generation)
