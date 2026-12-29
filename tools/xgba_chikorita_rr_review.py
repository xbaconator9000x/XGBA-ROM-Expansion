"""Inspect exact native Chikorita and a reversible diagnostic RR party view.

The Ghost Grey native slot152 is unrelated. No Ghost binding is created.
Candidate RR data is NOT registered until independent native readback.
"""
import struct
from xgba_same_player_native_heal import *
from xgba_shared_dex_hns import (SHA as HNS_PIN,SPECIES,picture,move,ability,ids_at,u32)
from xgba_shared_dex_rr import RR_SHA,row,learnset,TABLES
from xgba_shared_dex_extract import GG as GG_PROFILE,graphics
from xgba_foreign_rr_battle_diagnostic import enc
from xgba_foreign_ghost_rowlet_pages import lz_page
from xgba_tardis_hoenn_roster import validate_mon

RR_MOUNT='05f36bcaa317cd32ec8eba5294f45ae000400a717ab690466999a9a858c06a1a'
RR_MOVE_TACKLE=33
RR_MOVE_GROWL=829 # existing mounted origin Growl40, not native RR Growl15
RR_SPECIES=152
HNS_SPECIES=152
# Explicit provisional foreign-origin marker, only native summary can admit it.
RR_FOREIGN_MET=0xfe

def _name(raw):return raw.split(b'\xff')[0]
def _label(raw):
    return ''.join(chr(65+c-0xbb) if 0xbb<=c<=0xd4 else chr(97+c-0xd5) if 0xd5<=c<=0xee else ' ' if c==0 else '?' for c in _name(raw)).lower()

def catalogue(h,r,g,mounted):
    require((digest(h),digest(r),digest(g),digest(mounted))==(HNS_PIN,RR_SHA,GG_PROFILE.sha,RR_MOUNT)
            and all(len(x)==32<<20 for x in (h,r,g,mounted)),'exact reviewed native donor and mounted selector required')
    hs=h[SPECIES+152*268:SPECIES+153*268]
    rs=row(r,0x17b98ec,152,28);gs=row(g,0x254784,152,28)
    require(_label(hs[44:57])==_label(row(r,0x14042cc,152,11))=='chikorita'
            and u16(hs,60)==152 and _label(row(g,0x245ee0,152,11))!='chikorita'
            and not any(_label(row(g,0x245ee0,i,11))=='chikorita' for i in range(1,412)),
            'native species/form catalogue differs')
    require(hs[:6]==rs[:6]==bytes((45,49,65,45,49,65)) and hs[6:8]==bytes((13,13))
            and rs[6:8]==bytes((12,12)) and row(mounted,0x17b98ec,152,28)==rs,
            'native Chikorita base statistics/types differ')
    ha=struct.unpack_from('<3H',hs,24);ra=(rs[22],rs[23],rs[26])
    require(ha==(65,0,102) and ra==(65,0,203)
            and _label(bytes.fromhex(ability(h,65)['name_raw']))==_label(row(r,0x10e32c0,65,17))=='overgrow',
            'ordinary ability mapping differs')
    hl,_=ids_at(h,u32(hs,0x98),4);rl,_=learnset(r,152)
    require(hl[:2]==[(33,1),(45,1)] and [(x['native_move_id'],x['level']) for x in rl[:2]]==[(33,1),(45,1)],
            'native starter level-one move semantics differ')
    hm=[move(h,i) for i in (33,45)]
    require(tuple((x['effect'],x['type_id'],x['category'],x['power'],x['accuracy'],x['pp']) for x in hm)
            ==((1,1,0,40,100,35),(15,1,2,0,100,40)),'native H&S level-one move mechanics differ')
    rr_t=row(r,0x11521d0,33,12);rr_g=row(r,0x11521d0,45,12);rg=row(mounted,0x11521d0,829,12)
    require(_label(row(r,0x10eeedc,33,17))=='tackle' and _label(row(r,0x10eeedc,45,17))==_label(row(mounted,0x10eeedc,829,17))=='growl'
            and rr_t[:5]==bytes((0,40,0,100,35)) and rr_g[:5]==bytes((18,0,0,100,15))
            and rg==rr_g[:4]+bytes([40])+rr_g[5:] and row(r,0x11521d0,829,12)==bytes(12)
            and u32(mounted,0x100baf0+829*4)==u32(r,0x100baf0+45*4)
            and u32(mounted,0x103df74+828*4)==u32(r,0x103df74+44*4),
            'reviewed origin Growl40 sidecar or native animation/effect differs')
    # Existing exact Ghost-native Growl record supplies the sidecar semantics.
    require(row(g,0x900000,45,12)[:5]==bytes((18,0,0,100,40)),'origin Growl40 drift')
    gfx={}
    for kind,table in TABLES:
        ptr,a,b=struct.unpack('<IHH',row(r,table,152,8));off=ptr-0x08000000;size=int.from_bytes(r[off+1:off+4],'little')
        require((a,b)==((2048,152) if kind in ('front','back') else (152 if kind=='normal' else 1533,0))
                and row(mounted,table,152,8)==row(r,table,152,8),'native graphics registry changed')
        gfx[kind]=digest(lz_page(r,ptr,size))
    require(gfx=={'front':'cac3c87a5afc05e88eb8c3fd0438e557ba29c9af2aba06f33eb69eee585be0cd',
                  'back':'a683fd555d845eaa6b8bf38ddfa74d4452ab9848cad6a891d85778ce1b2b32bd',
                  'normal':'500f2cc6383789fe3dcd225de99f83dd61e42a41d33cc8dc7e41880ca9819253',
                  'shiny':'9a7d1973af490b07e45d9b40f70362ebb688e87323b8ae471502e270aa291bb4'},'native RR art changed')
    h_art={}
    for kind,off in (('front',0x58),('back',0x5c)):
        blob,sz,codec=picture(h,u32(hs,off));h_art[kind]=(digest(blob),sz,codec)
    require(h_art=={'front':('52b244ec80accd77adbebba27779787e57b69280eb9a3693384bf759d1a1ecfd',4096,'hns-smol'),
                    'back':('8776e0402dd083dc3f07730b2bfe2d47665590c7f688ba969edacfb3338429fd',2048,'hns-smol')},'native H&S art changed')
    xp5,xp6=struct.unpack_from('<2I',r,0x1155d4c+5*4)
    require((xp5,xp6)==(134,179) and struct.unpack_from("<2I",h,0x8b7ff4+5*4)==(135,179) and hs[21]==rs[19]==3,'native growth curve differs')
    return dict(hns_stats=tuple(hs[:6]),rr_stats=tuple(rs[:6]),hns_abilities=ha,rr_abilities=ra,
                rr_graphics=gfx,hns_graphics=h_art,ghost_slot152_name=_label(row(g,0x245ee0,152,11)),
                ghost_slot152_stats=tuple(gs[:8]),ghost_projection=False,rr_xp_range=(xp5,xp6),
                rr_growl_native_pp=15,rr_growl_mounted_pp=40)

def rr_candidate(h,r,g,mounted,card):
    report=catalogue(h,r,g,mounted)
    require(digest(card)==STARTER_CARD and uid(card)==STARTER_UID,'exact full-health native Elm card required')
    pid,ot=validate_mon(card);_,_,parts=unpack_record(card);a,e,m,q=(parts[k] for k in 'AEMG')
    require(pid%25==18 and u32(q,4)==135 and card[84:86]==bytes((5,255))
            and u16(q,0)==(152|(13<<11)) and u16(q,2)==0 and q[8:12]==bytes((0,70,193,0))
            and a==struct.pack('<4H4B',33,45,0,0,35,40,0,0) and e==bytes(12)
            and u32(m,4)>>30==0 and u32(m,8)==0 and m[:4]==bytes.fromhex('003f8501'),
            'native source current form/ability/experience/held/move data differs')
    # PID-derived neutral nature, exact native base stats/IV/EV. Formula
    # verifies the source cached stats, never approximates a destination.
    ivs=tuple((u32(m,4)>>(5*i))&31 for i in range(6));level=card[84]
    computed=tuple((2*base+iv+ev//4)*level//100+(level+10 if i==0 else 5)
                   for i,(base,iv,ev) in enumerate(zip(report['rr_stats'],ivs,e[:6])))
    require(struct.unpack_from('<7H',card,86)==(computed[0],*computed) and computed==(19,11,11,10,10,12),
            'native stat rules or cached stats differ')
    # RR fixed party fields as in the previously reviewed ordinary RR native
    # carrier; only source identity/verified field semantics are substituted.
    # Full origin record (including regional met location, Poké Ball,
    # H&S tera/extra flags) remains canonical. The foreign marker and ball
    # selector below require independent native summary readback.
    head=card[:28]+bytes(4)
    growth=struct.pack('<HHIBBBB',152,0,report['rr_xp_range'][0],q[8],q[9],3,0)
    attacks=struct.pack('<4H4B',33,829,0,0,*a[8:])
    misc=bytes((m[0],RR_FOREIGN_MET))+m[2:4]+m[4:]
    result=head+growth+attacks+e+misc+card[80:]
    require(len(result)==100 and uid(result)==uid(card) and result[:28]==card[:28] and result[80:]==card[80:],
            'diagnostic RR candidate altered identity/HP')
    return result,report

R138='676115d74a12a808197735125c6be915da64022b9d1ffe78abb90a4873176171'
RR_DIAGNOSTIC_FLASH='2be1801db5f4626ddcfbcf8df19dea45a3a2aac03f4a612041e57f2e012994de'
RR_DIAGNOSTIC_COLD='a76115c413d0b12f054d72b14d3f9ea22ac2934e777df1b6576435619b828f1d'
RR_DIAGNOSTIC_STABLE='d52506f4589d6b87641fc9d3dbc01dee4ad31e6bf492a127942a0f13045bd822'
RR_CARD='53d977f48737feefce086958fa38ecf53b080cd76f12e974a51d6c288ff0672b'
HNS_PORTAL_FLASH='bd5cb8b448323b6a4c577436fc83b6ebb366f729aae483b50231122cf5e564b3'
HNS_PORTAL_SAVE='c180f6188d398f0ec82837af92320fe083566251d768cb31c118db53fd720f8c'
HNS_PORTAL_STABLE='be387952f92edb6ff78170e153fce98fe80638f23ce501655f2bb76a059e371f'

class VerifiedRROwner(NativeHealOwner):
    """Admit only exact native-readback RR revision 2; Ghost remains refused."""
    def __init__(self,path,base_bindings,carts,trainer,retired_bucket,card,damaged):
        super().__init__(path,base_bindings,carts,trainer,retired_bucket,card,damaged)
        h,r,g=(self.carts[w] for w in (HNS,RR,GG))
        rr_card,report=rr_candidate(h.original,r.original,g.original,r.selector,card)
        require(digest(rr_card)==RR_CARD and same_owner(trainer,rr_card),'exact RR candidate identity differs')
        self.rr_card=rr_card
        self.starter=replace(self.starter,revisions=tuple(
            replace(rev,views=(*rev.views,View(RR,(rr_card,),None))) if rev.number==2 else rev
            for rev in self.starter.revisions))
        self.bindings=(*self.bindings[:-1],self.starter)
        verify_binding_ots(self.bindings)
        self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['native_rr_origin']=R138
        self.identity['native_rr_view_receipt']=RR_DIAGNOSTIC_COLD
    def _schema(self):return 'xgba-three-same-player-v11-reviewed-chikorita-rr'
    def register_portal(self,old,saved,stable,diagnostic,cold):
        require(type(old)==NativeHealOwner and old.path==self.path and old.carts==self.carts
                and old.trainer==self.trainer and old.bindings[:-1]==self.bindings[:-1]
                and old.starter.revisions[:2]==self.starter.revisions[:2]
                and old.starter.revision(2).canonical==self.starter.revision(2).canonical,
                'exact pre-admission owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R138 and s.active==HNS and s.generation==36 and not bag.shared
                and digest(saved)==HNS_PORTAL_SAVE and digest(stable)==HNS_PORTAL_STABLE
                and flash(saved)==flash(stable) and digest(flash(saved))==HNS_PORTAL_FLASH
                and digest(cold)==RR_DIAGNOSTIC_COLD and digest(diagnostic)==RR_DIAGNOSTIC_STABLE
                and flash(diagnostic)==flash(cold) and digest(flash(cold))==RR_DIAGNOSTIC_FLASH,
                'exact native RR observation and H&S ordinary portal Save required')
            h,r=(self.carts[w] for w in (HNS,RR))
            hp,rp=(self.profiles[w].native for w in (HNS,RR))
            a,b=(read(hp,h.original,x) for x in (fl[HNS],flash(saved)))
            require(b.generation==a.generation+1 and a.party==b.party and a.storage==b.storage
                    and struct.unpack_from('<hhBB',b.flash,b.sections[1]+4)==(23,14,0,0)
                    and bag_capture(h.original,b.flash)==((),LOCAL),'source native portal return altered custody')
            for snap in (saved,stable):
                sb1,sb2,pc,_=live_aliases(h.original,h.selector,b.flash,snap)
                verify_live(self.trainer,HNS,b.flash,snap[:RAM],sb2)
                require(not plan(b,b,hns_aliases(sb1,pc),snap[:RAM]).changes,'source native portal aliases differ')
            ra,rb=(read(rp,r.original,x) for x in (fl[RR],flash(cold)))
            provisional=make(RR,s.generation,s.boxes,s.entries,self.bindings,s.caches)
            prepared=rr.named_stage(provisional,rp,s.cache(RR).page,self.bindings,r.original,ra)
            require(prepared.staged==rb.flash and rb.party==(*ra.party,self.rr_card)
                    and rb.storage==ra.storage and rb.generation==ra.generation
                    and region(RR).capture(r.original,rb.flash)==region(RR).capture(r.original,ra.flash)==((),dict(bag.buckets)[RR]),
                    'diagnostic native projection differs from exact contender')
            for snap in (cold,diagnostic):
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                verify_live(self.trainer,RR,rb.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
                require(not plan(rb,rb,Aliases(sb,pc),snap[:RAM]).changes,'RR diagnostic native alias readback differs')
            self.verify_bag_snapshot(RR,cold)
            require(same_owner(self.trainer,rb.party[0]) and same_owner(self.trainer,rb.party[1])
                    and not same_owner(self.trainer,rb.boxed[0][1]),'RR diagnostic ownership differs')
            out=make(HNS,s.generation+1,s.boxes,s.entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(b.flash),epoch=s.generation+1)
                if x.world==HNS else x for x in s.caches))
            # Registration preserves dormant RR save; isolated readback does not publish it.
            return self._write_locked(out,{**fl,HNS:b.flash},replace(bag,generation=out.generation))
    def prepare_rr(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==HNS and s.generation==37 and not bag.shared and digest(fl[HNS])==HNS_PORTAL_FLASH
                and raw['gg-frozen']==raw['gg-boarded'] and raw['rr-frozen']==raw['rr-boarded']
                and all(flash(raw[k])==fl[w] for k,w in (('hns-request',HNS),('rr-frozen',RR),('gg-frozen',GG))),
                'native source or dormant peers differ')
        h,r,g=(self.carts[w] for w in (HNS,RR,GG));hs,rs,gs=(raw[k] for k in ('hns-request','rr-frozen','gg-frozen'))
        require(verify_oam(h.selector,*oam['hns-request'])>=0,'native source OAM differs')
        sb1,sb2,pc,_=live_aliases(h.original,h.selector,fl[HNS],hs,prepared_boarded=True,selected_route=6)
        verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],sb2)
        hn=read(self.profiles[HNS].native,h.original,fl[HNS])
        require(not plan(hn,hn,hns_aliases(sb1,pc),hs[:RAM]).changes,'native source aliases differ')
        for w,snap in ((RR,rs),(GG,gs)):
            verify_live(self.trainer,w,fl[w],snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
            self.verify_bag_snapshot(w,snap,portal=True)
            c=self.carts[w];n=read(self.profiles[w].native,c.original,fl[w])
            alias=portal_aliases(self,w,FrozenSnapshot(snap,c.selector),boarded=True)
            require(not plan(n,n,alias,snap[:RAM]).changes,'dormant PC alias differs')
        aliases=portal_aliases(self,RR,FrozenSnapshot(rs,r.selector),boarded=True)
        p=self.profiles[RR].native;before=read(p,r.original,fl[RR])
        provisional=make(RR,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=rr.named_stage(provisional,p,s.cache(RR).page,self.bindings,r.original,before)
        after=read(p,r.original,prepared.staged)
        out=rr.named_commit(provisional,p,prepared,self.bindings,r.original,before,after)
        nxt=hns_depart(h.original,fl[HNS],bag,s.generation,region(RR).PROFILE)
        _,witness=self._bag_witness(RR,rs)
        bag_only,bp=pair_bag_plan(RR,r.original,before.flash,nxt,witness,
                                 expected_sha=digest(before.flash),expected_save_generation=before.generation,
                                 allow_pc_selector=True,portal=True,allow_selector_portal=True,compact_shared=True)
        final=region(RR).rewrite(r.original,after.flash,nxt,expected_sha=digest(after.flash),
                                 expected_save_generation=after.generation,compact_shared=True)
        n=read(p,r.original,final)
        require(region(RR).capture(r.original,final)==region(RR).capture(r.original,bag_only)==((),dict(bag.buckets)[RR])
                and n.party==after.party==(*before.party,self.rr_card)
                and n.storage==before.storage==after.storage and out.entries==s.entries
                and digest(final)==RR_DIAGNOSTIC_FLASH,'native candidate provenance/party/PC/empty bag differs')
        d=compose(plan(before,after,aliases,rs[:RAM]),tuple(Change(*c) for c in bp.changes))
        ew=apply_bytes(d,rs[:RAM]);candidate=ew+rs[RAM:RAM+IWRAM]+final+rs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==rs[:RAM],'native RR rollback differs')
        self.verify_bag_snapshot(RR,candidate,portal=True)
        verify_live(self.trainer,RR,final,candidate[:RAM],struct.unpack_from('<I',candidate,RAM+0x500c)[0])
        out=make(RR,out.generation,out.boxes,out.entries,self.bindings,tuple(
            replace(x,flash_sha=digest(final)) if x.world==RR else x for x in out.caches))
        new={**fl,RR:final};self._validate(out,new);self._validate_bag(out,new,nxt)
        return sha,out,new,nxt,candidate
    def publish_rr(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_rr(raw,oam)
        require(staged==candidate,'native RR Chikorita readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale native RR Chikorita owner')
            return self._write_locked(out,new,bag)
    def ordinary_rr_save(self,saved,stable):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(s.active==RR and s.generation==38 and not bag.shared and flash(saved)==flash(stable),
                    'stable actual RR native starter Save required')
            c=self.carts[RR];p=self.profiles[RR].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[RR],raw))
            require(b.generation==a.generation+1 and b.party==a.party and b.storage==a.storage
                    and b.party[1]==self.rr_card and struct.unpack_from('<hhBB',raw,b.sections[1])==(20,14,3,0)
                    and region(RR).capture(c.original,raw)==((),dict(bag.buckets)[RR]),'RR native ordinary Save changed custody')
            for snap in (saved,stable):
                verify_live(self.trainer,RR,raw,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,snap)
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                require(not plan(b,b,Aliases(sb,pc),snap[:RAM]).changes,'native RR ordinary Save aliases differ')
            out=make(RR,s.generation+1,s.boxes,s.entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=s.generation+1) if x.world==RR else x for x in s.caches))
            return self._write_locked(out,{**fl,RR:raw},replace(bag,generation=out.generation))
    def verify_cold_rr(self,cold):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==RR and s.generation==39 and not bag.shared and flash(cold)==fl[RR],
                'cold RR starter owner differs')
        c=self.carts[RR];n=read(self.profiles[RR].native,c.original,fl[RR])
        sb,pc=struct.unpack_from('<I',cold,RAM+0x5008)[0],struct.unpack_from('<I',cold,RAM+0x5010)[0]
        verify_live(self.trainer,RR,fl[RR],cold[:RAM],struct.unpack_from('<I',cold,RAM+0x500c)[0]);self.verify_bag_snapshot(RR,cold)
        require(not plan(n,n,Aliases(sb,pc),cold[:RAM]).changes and n.party[1]==self.rr_card
                and all(same_owner(self.trainer,x) for x in n.party) and not same_owner(self.trainer,n.boxed[0][1])
                and region(RR).capture(c.original,fl[RR])==((),dict(bag.buckets)[RR]),
                'cold RR Chikorita identity/moves or shared bag differs')
        return dict(owner=sha,flash=digest(fl[RR]),snapshot=digest(cold),native_generation=n.generation)
