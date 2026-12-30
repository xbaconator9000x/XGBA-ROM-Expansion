"""R159 primary Ghost → H&S after actual R158 isolated H&S codec review."""
from xgba_primary_hns_healed_spiritle_review import *

PORTAL_FLASH='7cb590238181969eeb7034d3a5b120fac62d7ba39e99bd82c6dbaf13b462819d'
PORTAL_PARTIAL='4e4a69938b065391d22525220d8f0dc335ebfe84c5045d91305b464867c84cf3'
PORTAL_STABLE='826e2366c6a1ca0efa90788570b9dffbe1374888ffb0a7505de2a04253eb3cd0'

class PrimaryGhostHnsNineBallReturn(PrimaryGhostBallToss):
    @classmethod
    def from_native(cls,o,bad,cold,stable):
        bindings=verify_diagnostic(o,bad,cold)
        require(digest(stable)==PORTAL_STABLE and digest(flash(stable))==PORTAL_FLASH,'exact native ordinary portal Save required')
        g=o.carts[GG];n=read(o.profiles[GG].native,g.original,flash(stable));sp=bindings[-1];r=sp.revision(5)
        changed=with_friendship_ghost(r.canonical,73)
        require(n.party[2]==changed and unpack_record(r.canonical)[2]['G'][9]==72,'exact native source walking friendship mutation required')
        h=with_friendship_ghost(r.view(HNS).parties[0],73)
        require(u16(h,86)==u16(h,88)==19 and u16(h,30)==0 and unpack_record(h)[2]['A'][8]==31,'exact healed H&S representation required')
        sp=replace(sp,revisions=(*sp.revisions,Revision(6,changed,(View(GG,(changed,),None),View(HNS,(h,),None)))))
        result=cls.__new__(cls);result.__dict__.update(o.__dict__);result.identity=dict(o.identity)
        result.spiritile=sp;result.bindings=(*bindings[:-1],sp);verify_binding_ots(result.bindings);result.identity['binding_sha']=binding_pin(result.bindings)
        result.identity['primary_nine_ball_return_origin']=GEN68
        return result
    def _schema(self):return 'xgba-three-same-player-v27-primary-ghost-hns-nine-ball-return'
    def ordinary_ghost_portal(self,o,before,partial,stable):
        require(type(o)==PrimaryGhostBallToss and o.path==self.path and o.carts==self.carts and o.trainer==self.trainer,'exact R157 primary owner required')
        require((digest(before),digest(partial),digest(stable))==(RECEIPTS[-1],PORTAL_PARTIAL,PORTAL_STABLE),'exact native portal walk and Save receipts required')
        with o._lock():
            s,fl,sha,bag=o._read_joint();require((sha,s.active,s.generation,bag.shared)==(GEN68,GG,68,BALLS_NINE) and flash(before)==fl[GG] and digest(flash(stable))==PORTAL_FLASH,'exact immutable owner and complete native Save required')
            c=self.carts[GG];p=self.profiles[GG].native;raw=flash(stable);a,b=(read(p,c.original,v) for v in (fl[GG],raw))
            try:read(p,c.original,flash(partial))
            except ValueError as e:require('Newer corrupt or incomplete save bank' in str(e),'unexpected native partial bank error')
            else:raise ValueError('partial bank accepted')
            require(a.generation==8 and b.generation==9 and a.storage==b.storage and a.party[:2]==b.party[:2] and b.party[2]==self.spiritile.revision(6).canonical and struct.unpack_from('<hhBB',raw,b.sections[1])==(25,14,3,0) and all(region(GG).capture(c.original,n.flash)==(BALLS_NINE,dict(bag.buckets)[GG]) for n in (a,b)),'actual portal walk changed unrelated custody')
            for snap,n in ((before,a),(stable,b)):
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                verify_live(self.trainer,GG,n.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0]);self.verify_bag_snapshot(GG,snap);require(not plan(n,n,Aliases(sb,pc),snap[:RAM]).changes,'actual native source aliases differ')
            out=reconcile_native(s,p,self.bindings,c.original,b,s.generation)
            require(out.generation==69 and tuple((e.identity,e.position,e.revision) for e in out.entries)==tuple((e.identity,e.position,6 if e.identity==SPIRITILE_UID else e.revision) for e in s.entries),'unexpected canonical source walk mutation')
            return self._write_locked(out,{**fl,GG:raw},replace(bag,generation=69))
    def prepare_hns_nine_ball(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(tuple(digest(raw[k]) for k in ('gg-request','rr-frozen','hns-frozen'))==('243155a74e4147bff71cc4135efee7e0ac96c1426925f54e47dc21de325deef3','be12f60a5d22d157d51f90ba931714a9330a4bf0333ef76bc6c149d0b6f24540','20ec1d4663961a76b47da9a0e1d2d769df3c34bf69ba4e7eb5c7b1755be18924'),'exact actual native resident request/frozen receipt required')
        require((sha,s.active,s.generation,bag.shared)==('3312dbecc9612d4b545d46afa2df6578c1bf37925351d29b03b2bbd0d4679da1',GG,69,BALLS_NINE) and raw['hns-frozen']==raw['hns-boarded'] and raw['rr-frozen']==raw['rr-boarded'] and all(flash(raw[k])==fl[w] for k,w in (('gg-request',GG),('rr-frozen',RR),('hns-frozen',HNS))),'exact primary native frozen peers required')
        g,h,r=(self.carts[w] for w in (GG,HNS,RR));gs,hs,rs=(raw[k] for k in ('gg-request','hns-frozen','rr-frozen'))
        from xgba_paged_pc_live_rr import FIELD_CB
        from xgba_tardis_pair_bag_live import portal_coords
        gf=FrozenSnapshot(gs,g.selector)
        require(gf.ram(0x030030f0,8)==FIELD_CB and gf.ram(0x020370b8,4)==struct.pack('<HH',7,14),'native Ghost source selection differs')
        sb,pc=struct.unpack('<II',gf.ram(0x03005008,4)+gf.ram(0x03005010,4))
        gn=read(self.profiles[GG].native,g.original,fl[GG]);portal_coords(GG,struct.unpack('<hhBB',gf.ram(sb,6)),struct.unpack_from('<hhBB',fl[GG],gn.sections[1]))
        verify_live(self.trainer,GG,fl[GG],gs[:RAM],struct.unpack_from('<I',gs,RAM+0x500c)[0]);self.verify_bag_snapshot(GG,gs,portal=True);require(not plan(gn,gn,Aliases(sb,pc),gs[:RAM]).changes,'actual Ghost source aliases differ')
        rn=read(self.profiles[RR].native,r.original,fl[RR]);verify_live(self.trainer,RR,fl[RR],rs[:RAM],struct.unpack_from('<I',rs,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,rs,portal=True)
        require(not plan(rn,rn,portal_aliases(self,RR,FrozenSnapshot(rs,r.selector),boarded=True),rs[:RAM]).changes,'dormant RR native alias differs')
        require(verify_oam(self.base_hns.selector,*oam)>=0,'H&S exact short target anchor required')
        hb,h2,hpc,_=self.scoped_hns_aliases(fl[HNS],hs,prepared_boarded=True);verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],h2)
        p=self.profiles[HNS].native;before=read(p,h.original,fl[HNS]);provisional=make(HNS,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=stage_native(provisional,p,0,self.bindings,h.original,before);after=read(p,h.original,prepared.staged);out=commit_page(provisional,p,prepared,self.bindings,h.original,before,after)
        next_bag=region(GG).stage_depart(g.original,fl[GG],bag,s.generation,HNS_BAG)
        bag_only,bd=live_plan(h.original,self.base_hns.selector,before.flash,hs,next_bag,prepared_boarded=True)
        final=hns_bag_rewrite(h.original,after.flash,next_bag,expected_sha=digest(after.flash),expected_save_generation=after.generation,compact_shared=True);n=read(p,h.original,final)
        wanted=(self.bindings[0].revision(self.quilava_revision).view(HNS).parties[0],self.starter.revision(8).canonical,self.spiritile.revision(6).view(HNS).parties[0])
        require(n.party==wanted and n.storage==after.storage and before.boxed[1:]==n.boxed and before.storage[:4]==n.storage[:4] and before.storage[84:]==n.storage[84:] and n.storage[4:84]==bytes(80) and bag_capture(h.original,final)==bag_capture(h.original,bag_only)==(BALLS_NINE,LOCAL) and next_bag.buckets==bag.buckets and out.entries==s.entries,'primary healed native return changed ownership')
        d=compose(plan(before,after,hns_aliases(hb,hpc),hs[:RAM]),bd);ew=apply_bytes(d,hs[:RAM]);candidate=ew+hs[RAM:RAM+IWRAM]+final+hs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==hs[:RAM],'native H&S rollback differs');self.scoped_hns_aliases(final,candidate,prepared_boarded=True);verify_live(self.trainer,HNS,final,candidate[:RAM],h2)
        out=make(HNS,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==HNS else x for x in out.caches));new={**fl,HNS:final};self._validate(out,new);self._validate_bag(out,new,next_bag)
        return sha,out,new,next_bag,candidate
    def publish_hns_nine_ball(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_hns_nine_ball(raw,oam)
        require(staged==candidate and digest(staged)=='99b83b50194634024d03ed1bf17fefe868f43caa4693dbd6f8cd7bf3a086e329','actual native staged H&S readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale primary H&S owner');return self._write_locked(out,new,bag)
    def ordinary_hns_save(self,arrival,partial,saved,stable):
        require(tuple(digest(x) for x in (arrival,partial,saved,stable))==('f1b16a161ff532353779906ced88df0f46f6e252f4fedef41f1f34cb662982ab','ad32375888f9e702e1fbfb1ccebc03e02ea09dd9f317d56f1d1ce12e0ee0208a','8d7d2adea3ac93a767d614ebe384297de600ce29567c121c11998daff1e202f3','d1ab7c90aa646279e1d3d19276d7465ec73e297bf1777be7c173478b846ce762'),'exact actual H&S Save receipts required')
        with self._lock():
            s,fl,sha,bag=self._read_joint();require((sha,s.active,s.generation,bag.shared)==('691d63ec0b442b1992790084dc331906fac50b325723ed9d428cb762db1137e2',HNS,70,BALLS_NINE) and flash(arrival)==fl[HNS] and flash(saved)==flash(stable) and digest(flash(saved))=='3e78852ee884f580702a70f57df3b64f5bc550d381277a48b9bd63a821857795','exact primary H&S walkout ordinary Save required')
            h=self.carts[HNS];p=self.profiles[HNS].native;raw=flash(saved);a,b=(read(p,h.original,v) for v in (fl[HNS],raw))
            try:read(p,h.original,flash(partial))
            except ValueError as e:require('Newer corrupt or incomplete save bank' in str(e),'unexpected partial H&S bank error')
            else:raise ValueError('partial H&S bank accepted')
            require(a.generation==22 and b.generation==23 and a.party==b.party==(self.bindings[0].revision(self.quilava_revision).view(HNS).parties[0],self.starter.revision(8).canonical,self.spiritile.revision(6).view(HNS).parties[0]) and a.storage==b.storage and all(same_owner(self.trainer,x) for x in b.party) and not same_owner(self.trainer,b.boxed[0][1]) and all(bag_capture(h.original,n.flash)==(BALLS_NINE,LOCAL) for n in (a,b)) and struct.unpack_from('<hhBB',raw,b.sections[1]+4)==(23,14,0,0),'H&S native ordinary Save changed unrelated custody')
            for snap,n in ((arrival,a),(saved,b),(stable,b)):
                sb,s2,pc,_=self.scoped_hns_aliases(n.flash,snap);verify_live(self.trainer,HNS,n.flash,snap[:RAM],s2);require(not plan(n,n,hns_aliases(sb,pc),snap[:RAM]).changes,'actual H&S Save aliases differ')
            out=make(HNS,71,s.boxes,s.entries,self.bindings,tuple(replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=71) if x.world==HNS else x for x in s.caches))
            return self._write_locked(out,{**fl,HNS:raw},replace(bag,generation=71))
    def verify_hns_cold(self,cold):
        s,fl,sha,bag=self.recover_joint();require((sha,s.active,s.generation,bag.shared)==('f66d4b88f3f6ba7025e46d4e637b74fdaed57210ab479da2b00056679df1a64a',HNS,71,BALLS_NINE) and digest(cold)=='89e887107f3e1bb40494e6b2cb99eed2ccfc196aeae078c5ce7f067b095b223d' and flash(cold)==fl[HNS],'exact native returned H&S cold owner required')
        h=self.carts[HNS];n=read(self.profiles[HNS].native,h.original,fl[HNS]);sb,s2,pc,_=self.scoped_hns_aliases(n.flash,cold);verify_live(self.trainer,HNS,n.flash,cold[:RAM],s2)
        card=n.party[2];require(not plan(n,n,hns_aliases(sb,pc),cold[:RAM]).changes and n.generation==23 and card==self.spiritile.revision(6).view(HNS).parties[0] and u16(card,86)==u16(card,88)==19 and u16(card,30)==0 and unpack_record(card)[2]['A'][8]==31 and unpack_record(card)[2]['G'][9]==73 and bag_capture(h.original,n.flash)==(BALLS_NINE,LOCAL),'actual cold native card or item ledger differs')
        return dict(owner=sha,flash=digest(n.flash),snapshot=digest(cold),native_generation=n.generation)
