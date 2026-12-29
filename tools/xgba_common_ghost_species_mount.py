"""Runtime-only shared origin species registry for the exact Ghost selector.

One canonical source resource pack, one batch allocator per mount. Existing
native and side-loaded rows must remain exact; no persistent ROM or save is
distributed. The current reviewed entry is H&S Chikorita, level-5 current
party use only; unreviewed evolution/cry/Dex/other destination ABI refuse.
"""
import json,struct
from pathlib import Path
from dataclasses import dataclass
from xgba_chikorita_growl_return import *
from xgba_chikorita_rr_review import _label
from xgba_ghost_foreign_cyndaquil import references,gray
from xgba_foreign_rr_battle_diagnostic import literal_lz,decode_smol,align,enc
from xgba_shared_dex_icons import pointer_span,palette
from xgba_shared_dex_hns import picture,SPECIES,move,ability
from xgba_shared_species_store import build,load
from xgba_resource_sidecar import iter_resource_chunks

GG_MOUNT='0ebb42a3e0b24bfe70a8d3ecbbdcd12c96f7db98c26d77b9c0ba33ac2577b2be'
CANON='heart-soul.2.0.6.species.0098'
ORIGIN_ID='heart-soul.2.0.6'
DECODER_SHA='53481c7d73892b213dbbf66cafb4f37a2b7015716ee7b3fceff410ea16ce479f'
BASE=0x08000000
FIRST=442
REGION=(0x1f50000,0x1fa0000)
BOUNDS=(0x96e72,0x96f86,0x9700a,0x970a6,0x9713e,0x971d2,0x971fe,0x40fda,0xec94,0xed6c,0xf0e4,0xf1b0,0x440fe)
REGISTRY={
    'name':(0x245ee0,11,40,b'\xff'*11),
    'stats':(0x254784,28,60,bytes(28)),
    'front':(0x2350ac,8,28,bytes(8)),
    'back':(0x23654c,8,10,bytes(8)),
    'normal':(0x23730c,8,5,bytes(8)),
    'shiny':(0x2380cc,8,3,bytes(8)),
    'front.coords':(0x2349cc,4,16,bytes(4)),
    'back.coords':(0x235e6c,4,8,bytes(4)),
    'icon.tiles':(0x3d37a0,4,3,bytes(4)),
    'icon.palette':(0x3d3e80,1,11,bytes(1)),
    'evolutions':(0x259754,40,7,bytes(40)),
    'learnset':(0x25d7b4,4,6,bytes(4)),
}

def source_pages(h):
    """Exact origin pages, not destination-converted sprites or records."""
    require(digest(h)==HNS_PIN and len(h)==32<<20,'exact H&S origin required')
    b=h[SPECIES+152*268:SPECIES+153*268]
    require(b[44:55]==enc('CHIKORITA')+b'\0' and u16(b,60)==152 and b[:8]==bytes((45,49,65,45,49,65,13,13))
            and struct.unpack_from('<3H',b,24)==(65,0,102) and b[18:24]==bytes((31,20,70,3,1,7)),
            'origin Chikorita metadata drift')
    pages={'species.raw':b}
    gfx={}
    for k,off in (('front',0x58),('back',0x5c)):
        data,n,codec=picture(h,u32(b,off));require(codec=='hns-smol','origin Smol codec drift')
        pages[k+'.smol']=data;gfx[k]=dict(decoded_bytes=n,sha256=digest(data))
    for k,off in (('normal',0x60),('shiny',0x64)):
        pages[k+'.palette']=pointer_span(h,u32(b,off),32,2)
    pages['icon.tiles']=pointer_span(h,u32(b,0x6c),1024,4)
    _,pages['icon.palette']=palette(h,0xd39cc0,b[0x8e]&7,5)
    for i in (33,45):pages[f'move.{i:04x}.json']=json.dumps(move(h,i),sort_keys=True,separators=(',',':')).encode()
    pages['ability.0041.json']=json.dumps(ability(h,65),sort_keys=True,separators=(',',':')).encode()
    meta=dict(canonical_id=CANON,origin=dict(id=ORIGIN_ID,sha256=HNS_PIN),native_species_id=152,
              graphics=gfx,resource_sha256={k:digest(v) for k,v in pages.items()})
    pages['definition.json']=json.dumps(meta,sort_keys=True,separators=(',',':')).encode()
    return {CANON+'.'+k:v for k,v in pages.items()}

@dataclass(frozen=True)
class Slot:
    canonical:str
    native:int

def allocate_slots(ids,*,prior=()):
    """Stable namespaced IDs; later entries append without renumbering prior."""
    ids=tuple(ids);prior=tuple(prior)
    require(all(type(x) is str and x and '.' in x for x in ids) and len(set(ids))==len(ids),'invalid/duplicate canonical species')
    require(all(type(x) is Slot for x in prior) and tuple(x.native for x in prior)==tuple(range(FIRST,FIRST+len(prior)))
            and len({x.canonical for x in prior})==len(prior) and set(x.canonical for x in prior)<=set(ids),'stale or colliding prior slot registry')
    fresh=sorted(set(ids)-{x.canonical for x in prior})
    out=(*prior,*(Slot(x,FIRST+len(prior)+i) for i,x in enumerate(fresh)))
    require(not out or out[-1].native<=510,'native species selector immediate exhausted')
    return out

class MountBatch:
    """Stage one batch of runtime table relocations and immutable pages."""
    def __init__(self,original,mounted):
        require(digest(original)==GG_PROFILE.sha and digest(mounted)==GG_MOUNT
                and len(original)==len(mounted)==32<<20,'exact predecessor Ghost selector required')
        self.original=original;self.mounted=mounted;self.image=bytearray(mounted)
        self.cursor=REGION[0];self.writes=[]
        require(mounted[REGION[0]:REGION[1]]==b'\xff'*(REGION[1]-REGION[0]),'runtime overlay arena occupied')
        self.pointers={}
    def add(self,data):
        start=self.cursor;end=start+len(data)
        require(len(data)>0 and end<=REGION[1] and self.mounted[start:end]==b'\xff'*len(data),'runtime overlay arena exhausted or occupied')
        self.image[start:end]=data;self.cursor=align(end);self.writes.append((start,end))
        return BASE+start
    def _pointer(self,off,width,expected):
        refs=references(self.original,off);ptrs={u32(self.mounted,i) for i in refs}
        require(len(refs)==expected and len(ptrs)==1,'native predecessor table callers drift')
        ptr=ptrs.pop()-BASE
        require(0x1fa0000<=ptr<0x1fb0000 and ptr+FIRST*width<=0x1fb0000,'native prior relocation geometry differs')
        return refs,ptr,self.mounted[ptr:ptr+FIRST*width]
    def install(self,slots,rows):
        require(slots and tuple(x.native for x in slots)==tuple(range(FIRST,FIRST+len(slots)))
                and set(rows)=={x.canonical for x in slots},'invalid allocation batch')
        require(all(set(row)==set(REGISTRY) for row in rows.values()),'missing native reviewed table row')
        maximum=slots[-1].native;upper=((maximum+1)//2)*2
        # Bounds use movs #N; lsl #1; compare inclusive. Allocate through
        # that bound, but no padding ID is ever offered as owned or spawnable.
        for key,(off,width,n,pad) in REGISTRY.items():
            refs,prior,existing=self._pointer(off,width,n)
            require(all(len(rows[s.canonical][key])==width for s in slots),'native row width differs')
            payload=existing+b''.join(rows[s.canonical][key] for s in slots)+pad*(upper-maximum)
            addr=self.add(payload)
            for site in refs:struct.pack_into('<I',self.image,site,addr);self.writes.append((site,site+4))
            self.pointers[key]=(prior,addr-BASE,width,existing)
        # Native national-number lookup has no bounds guard. Preserve the
        # old exact lookup behavior through prior slot441, give added foreign
        # rows 0 (no mapped local Dex number). No Dex registration is claimed.
        dex=0x251fee;refs=references(self.original,dex);require(len(refs)==2 and all(u32(self.mounted,i)==BASE+dex for i in refs),'native Dex lookup caller drift')
        prior=self.mounted[dex:dex+2*(FIRST-1)]
        addr=self.add(prior+bytes(2*(upper-FIRST+1)))
        for site in refs:struct.pack_into('<I',self.image,site,addr);self.writes.append((site,site+4))
        for at in BOUNDS:
            require(self.mounted[at:at+2]==bytes((221,0x20)),'native prior inclusive species bound drift')
            self.image[at]=upper//2;self.writes.append((at,at+1))
        # No unrelated original byte may change; all current native rows,
        # including Petill152, Rowlet1 and imported 440/441, stay byte exact.
        for key,(prior,new,width,existing) in self.pointers.items():
            require(self.image[new:new+len(existing)]==existing,'existing native resource row overwritten')
        spans=sorted(self.writes);require(all(a<b and (i==0 or spans[i-1][1]<=a) for i,(a,b) in enumerate(spans)),'overlapping overlay writes')
        cursor=0
        for a,b in spans:
            require(self.image[cursor:a]==self.mounted[cursor:a],'unowned native bytes changed')
            cursor=b
        require(self.image[cursor:]==self.mounted[cursor:],'unowned native suffix changed')
        return bytes(self.image),dict(slots=[dict(canonical=s.canonical,native=s.native) for s in slots],
            upper_bound=upper,bytes_used=self.cursor-REGION[0],prior_sha=digest(self.mounted),
            mount_sha=digest(self.image),native_prior_rows=FIRST,changed_spans=len(spans))

def materialize(h,original,mounted,manifest,decoder):
    """Registered source page pack is independent of destination; no asset copies."""
    p=source_pages(h);m=load(manifest)
    require(set(m.resources)==set(p),'unexpected common-species source pack scope')
    for k,v in p.items():require(b''.join(iter_resource_chunks(m,k,256))==v,'origin page receipt differs')
    require(digest(Path(decoder).read_bytes())==DECODER_SHA,'exact origin Smol decoder required')
    batch=MountBatch(original,mounted);slots=allocate_slots((CANON,));slot=slots[0].native
    def page(k):return p[CANON+'.'+k]
    b=page('species.raw')
    require(b[8]==45 and u16(b,10)==64 and u16(b,12)==1024 and b[14:18]==bytes(4)
            and b[30]==0 and b[0x50]==3 and b[0x88:0x8c]==bytes((0x75,13,0x56,10)),
            'source native legacy fields/coordinate semantics drift')
    # Legacy native row layout (FR engine), explicit type and first-ability
    # translation. No hidden ability/held item mapping or extra move granted.
    require(_label(original[0x950000+65*13:0x950000+66*13])=='overgrow'
            and _label(original[0x245ee0+152*11:0x245ee0+153*11])=='petill',
            'native Ghost base ability/collision differs')
    stats=(b[:6]+bytes((12,12,b[8],u16(b,10)))+b[12:14]+bytes(4)+b[18:24]
           +bytes((65,0,b[30],b[0x50],0,0)))
    require(len(stats)==28,'legacy stat row width')
    # Existing verified common Tackle355 and native Growl45 are reused.
    t=mounted[0x900000+355*12:0x900000+356*12];g=mounted[0x900000+45*12:0x900000+46*12]
    require(t[:5]==bytes((0,40,0,100,35)) and g[:5]==bytes((18,0,0,100,40))
            and _label(mounted[0x901800+355*13:0x901800+356*13])=='tackle'
            and _label(mounted[0x901800+45*13:0x901800+46*13])=='growl'
            and u32(mounted,0x90336c+45*4)==0x081cdb57,'native current move rules differ')
    require(struct.unpack_from('<2I',original,0x253ae4+3*404+5*4)==(135,179),'native experience curve differs')
    rows={'name':b[44:54]+b'\xff','stats':stats,'front.coords':b[0x88:0x8a]+bytes(2),'back.coords':b[0x8a:0x8c]+bytes(2),
          'evolutions':bytes(40),'learnset':struct.pack('<I',batch.add(struct.pack('<HHH',(1<<9)|355,(1<<9)|45,0xffff)))}
    for kind,n in (('front',4096),('back',2048)):
        pixels=decode_smol(decoder,page(kind+'.smol'),n)
        expected={'front':'43b943ab02e31e6033103068ad1343b49d5e7091202ac609f567af01a2931d42',
                  'back':'44874cd4553a258354c9f4e505ceef5f6a077b32436160470e28a44df255ce58'}[kind]
        require(digest(pixels)==expected,'source native decoded sprite drift')
        rows[kind]=struct.pack('<IHH',batch.add(literal_lz(pixels[:2048])),2048,slot)
    for kind,tag in (('normal',slot),('shiny',slot+500)):
        rows[kind]=struct.pack('<IHH',batch.add(literal_lz(gray(page(kind+'.palette')))),tag,0)
    tiles=page('icon.tiles');pal=struct.unpack('<16H',gray(page('icon.palette')));dp=struct.unpack_from('<16H',original,0x3d3740)
    shades=[i for i,v in enumerate(dp) if i and v&31==((v>>5)&31)==((v>>10)&31)]
    mapping={0:0}
    for i in set(n for b in tiles for n in (b&15,b>>4))-{0}:
        mapping[i]=min(shades,key=lambda k:abs((pal[i]&31)-(dp[k]&31)))
    mapped=bytes(mapping[v&15]|mapping[v>>4]<<4 for v in tiles)
    rows['icon.tiles']=struct.pack('<I',batch.add(mapped));rows['icon.palette']=bytes(1)
    image,receipt=batch.install(slots,{CANON:rows})
    return image,receipt

MOUNT_SHA='0322c48dc6b29981edbe02f631194e4fcc194dc56ae426961888f82377157677'
R140='55f2efa40569e721d780cb3523761c26499c4c3295e909f1f777698f1f55e627'

def ghost_candidate(origin):
    """Exact rev3 H&S current record, legacy native target representation.
    All expanded source metadata remains canonical and is not invented.
    """
    require(digest(origin)==HNS_CHANGED_CARD and validate_mon(origin)==unpack_record(origin)[:2],
            'exact H&S returned Growl record required')
    pid,ot,p=unpack_record(origin);q,a,m=(bytearray(p[k]) for k in 'GAM')
    require(u16(q,0)==(152|(13<<11)) and u32(q,4)==135 and q[8:12]==bytes((0,70,193,0))
            and bytes(a)==struct.pack('<4H4B',33,45,0,0,35,39,0,0)
            and m[:4]==bytes.fromhex('003f8501') and u32(m,4)>>30==0 and m[8:]==bytes(4)
            and u16(origin,30)==4 and u16(origin,86)==15 and u16(origin,88)==19,
            'exact current species/experience/PP/HP/ability/provenance differs')
    put16(q,0,FIRST);q[10:12]=bytes(2);put16(a,0,355)
    # Reviewed foreign met marker and native Poké Ball4, source met game/
    # level and full identity remain in the canonical origin card.
    m[1]=0xfe;put16(m,2,(u16(m,2)&0x87ff)|(4<<11))
    header=bytearray(origin[:32]);header[30:32]=bytes(2)
    out=pack_record(header,{**p,'G':bytes(q),'A':bytes(a),'M':bytes(m)},origin[80:])
    p2,o2,blocks=unpack_record(out)
    require((p2,o2)==(pid,ot) and uid(out)==STARTER_UID and out[:28]==origin[:28]
            and blocks['E']==p['E'] and blocks['M'][4:]==p['M'][4:] and out[80:]==origin[80:],
            'native Ghost current target identity/condition differs')
    return out

from xgba_resident_pc_multi_owner import Cart
from xgba_tardis_pair_bag_live import live_read as paired_live_read
MANIFEST_SHA='477d2e5e549b179b05766b6324bbe6742d4161c638e8894bfd275e17127a4440'
GG_CARD='2e7268d5d2764477ae27a2d814883b2d62a6fb9e5f156666b8a54e3950c461ff'
DIAG_FLASH='b8294b7b2320c258f65f9c77f388cd5300c85b4d07ee241586e55821ec73c744'
DIAG_COLD='5319a5d792ac3b839e33d707ea3fbd82b084ea727f893e629847f7c2c30dcaee'
DIAG_SAVE='91b5bbbdadfeb381d4b51fd10f66ed58df6fec7c318e1cf6fa0829b70d20e90e'
DIAG_STABLE='42a05752a803b2d6e9ae032bd65432ceb8654e41fc61c5e4d95116b384a2eb80'
DIAG_POST_FLASH='6b2370d26533ef4afb6e2df42b223ffdcf7608adbee0dd0086a24b6ac28008ab'
HNS_R140_FLASH='0b7dd6b4698e9b621bcbb7873e0f112710c42cb580125ce8b314e85d52edbb91'

class CommonGhostOwner(GrowlReturnOwner):
    """Exact R141 runtime map admission, no blanket selector/hash relaxation."""
    def __init__(self,path,base_bindings,carts,trainer,retired_bucket,card,damaged,rr_changed,mounted,manifest):
        super().__init__(path,base_bindings,carts,trainer,retired_bucket,card,damaged,rr_changed)
        require(type(mounted)==bytes and len(mounted)==32<<20 and digest(mounted)==MOUNT_SHA,'exact reviewed common Ghost runtime mount required')
        catalogue=load(manifest)
        require(catalogue.source_identity.sha256==MANIFEST_SHA,'exact canonical common species pack required')
        self.base_ghost=self.carts[GG]
        self.carts[GG]=Cart(GG,self.base_ghost.original,mounted)
        self.profiles[GG]=replace(self.profiles[GG],cart_sha=MOUNT_SHA)
        self.identity['carts'][GG]=[digest(self.base_ghost.original),digest(mounted)]
        self.gg_card=ghost_candidate(self.hns_changed)
        require(digest(self.gg_card)==GG_CARD and same_owner(self.trainer,self.gg_card),'native Ghost candidate own identity differs')
        self.starter=replace(self.starter,revisions=tuple(replace(rev,views=(*rev.views,View(GG,(self.gg_card,),None)))
            if rev.number==3 else rev for rev in self.starter.revisions))
        self.bindings=(*self.bindings[:-1],self.starter);verify_binding_ots(self.bindings)
        self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['common_ghost_origin']=R140
        self.identity['common_species_manifest']=MANIFEST_SHA
    def _schema(self):return 'xgba-three-same-player-v13-shared-ghost-species'
    def verify_bag_snapshot(self,world,raw,*,portal=False):
        if world!=GG:return super().verify_bag_snapshot(world,raw,portal=portal)
        require(digest(self.carts[GG].selector)==MOUNT_SHA,'exact runtime Ghost bag lane required')
        native,witness=self._bag_witness(GG,raw)
        paired_live_read(GG,self.carts[GG].original,native,witness,allow_pc_selector=True,
                         portal=portal,allow_selector_portal=portal,allow_common_ghost=True)
    def register_overlay(self,old,cold,isolated_save,stable):
        require(type(old)==GrowlReturnOwner and old.path==self.path and old.carts[GG]==self.base_ghost
                and all(old.carts[w]==self.carts[w] for w in (HNS,RR)) and old.trainer==self.trainer
                and old.bindings[:-1]==self.bindings[:-1] and old.starter.revisions[:3]==self.starter.revisions[:3]
                and old.starter.revision(3).canonical==self.starter.revision(3).canonical,'exact prior owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R140 and s.generation==42 and s.active==HNS and not bag.shared
                    and digest(cold)==DIAG_COLD and digest(flash(cold))==DIAG_FLASH
                    and digest(isolated_save)==DIAG_SAVE and digest(stable)==DIAG_STABLE
                    and digest(flash(isolated_save))==DIAG_POST_FLASH and flash(isolated_save)==flash(stable),
                    'exact native diagnostic readback and ordinary starter-unlock receipt required')
            c=self.carts[GG];p=self.profiles[GG].native
            a,b,n=(read(p,c.original,x) for x in (fl[GG],flash(cold),flash(isolated_save)))
            provisional=make(GG,s.generation,s.boxes,s.entries,self.bindings,s.caches)
            prepared=stage_native(provisional,p,0,self.bindings,c.original,a)
            require(prepared.staged==b.flash and b.party[1]==self.gg_card and b.storage==a.storage
                    and len(n.party)==3 and n.party[:2]==b.party and n.storage==b.storage and n.generation==b.generation+1
                    and u16(unpack_record(n.party[2])[2]['G'],0)==7 and same_owner(self.trainer,n.party[2])
                    and region(GG).capture(c.original,b.flash)==region(GG).capture(c.original,n.flash)==((),dict(bag.buckets)[GG]),
                    'isolated native starter changed projected Pokémon/PC or custody')
            # The disposable native starter is not a canonical entry. Review
            # both imported records in genuine native RAM/save after normal
            # starter unlock, then leave that diagnostic campaign isolated.
            for snap,record in ((cold,b),(isolated_save,n),(stable,n)):
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                verify_live(self.trainer,GG,record.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
                self.verify_bag_snapshot(GG,snap)
                require(not plan(record,record,Aliases(sb,pc),snap[:RAM]).changes,'native diagnostic alias readback differs')
            require(all(same_owner(self.trainer,x) for x in b.party) and not same_owner(self.trainer,b.boxed[0][1]),
                    'native common and foreign provenance differ')
            out=make(HNS,43,s.boxes,s.entries,self.bindings,tuple(replace(x,epoch=43) if x.world==HNS else x for x in s.caches))
            # Only registry/mount changes. All actual three Flash banks and
            # existing owner records are unchanged; no diagnostic Spiritile.
            return self._write_locked(out,fl,replace(bag,generation=out.generation))
    def prepare_ghost_overlay(self,raw,oam):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==HNS and s.generation==43 and not bag.shared and digest(fl[HNS])==HNS_R140_FLASH
                and raw['gg-frozen']==raw['gg-boarded'] and raw['rr-frozen']==raw['rr-boarded']
                and all(flash(raw[k])==fl[w] for k,w in (('hns-request',HNS),('rr-frozen',RR),('gg-frozen',GG))),
                'actual native common Ghost frozen mirrors differ')
        h,r,g=(self.carts[w] for w in (HNS,RR,GG));hs,rs,gs=(raw[k] for k in ('hns-request','rr-frozen','gg-frozen'))
        require(verify_oam(h.selector,*oam['hns-request'])>=0,'native H&S source OAM differs')
        # Explicit scoped Ghost selection, still exact native H&S source geometry.
        sb1,sb2,pc,_=live_aliases(h.original,h.selector,fl[HNS],hs,prepared_boarded=True,selected_route=3,allow_common_ghost=True)
        verify_live(self.trainer,HNS,fl[HNS],hs[:RAM],sb2)
        hn=read(self.profiles[HNS].native,h.original,fl[HNS])
        require(not plan(hn,hn,hns_aliases(sb1,pc),hs[:RAM]).changes,'native source H&S aliases differ')
        for w,snap in ((RR,rs),(GG,gs)):
            verify_live(self.trainer,w,fl[w],snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
            self.verify_bag_snapshot(w,snap,portal=True)
            c=self.carts[w];n=read(self.profiles[w].native,c.original,fl[w])
            alias=portal_aliases(self,w,FrozenSnapshot(snap,c.selector),boarded=True)
            require(not plan(n,n,alias,snap[:RAM]).changes,'dormant native PC aliases differ')
        aliases=portal_aliases(self,GG,FrozenSnapshot(gs,g.selector),boarded=True)
        p=self.profiles[GG].native;before=read(p,g.original,fl[GG])
        provisional=make(GG,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=stage_native(provisional,p,0,self.bindings,g.original,before)
        after=read(p,g.original,prepared.staged)
        out=commit_page(provisional,p,prepared,self.bindings,g.original,before,after)
        nxt=hns_depart(h.original,fl[HNS],bag,s.generation,region(GG).PROFILE)
        _,witness=self._bag_witness(GG,gs)
        bag_only,bp=pair_bag_plan(GG,g.original,before.flash,nxt,witness,
               expected_sha=digest(before.flash),expected_save_generation=before.generation,
               allow_pc_selector=True,portal=True,allow_selector_portal=True,compact_shared=True,allow_common_ghost=True)
        final=region(GG).rewrite(g.original,after.flash,nxt,expected_sha=digest(after.flash),
                                 expected_save_generation=after.generation,compact_shared=True)
        n=read(p,g.original,final)
        require(region(GG).capture(g.original,final)==region(GG).capture(g.original,bag_only)==((),dict(bag.buckets)[GG])
                and n.party==after.party and n.party[1]==self.gg_card and n.storage==before.storage==after.storage
                and out.entries==s.entries and digest(final)==DIAG_FLASH,'actual native Ghost projection differs from reviewed isolated contender')
        d=compose(plan(before,after,aliases,gs[:RAM]),tuple(Change(*c) for c in bp.changes))
        ew=apply_bytes(d,gs[:RAM]);candidate=ew+gs[RAM:RAM+IWRAM]+final+gs[-240*160*3:]
        require(apply_bytes(d,ew,reverse=True)==gs[:RAM],'native Ghost rollback differs')
        self.verify_bag_snapshot(GG,candidate,portal=True)
        verify_live(self.trainer,GG,final,candidate[:RAM],struct.unpack_from('<I',candidate,RAM+0x500c)[0])
        out=make(GG,out.generation,out.boxes,out.entries,self.bindings,tuple(replace(x,flash_sha=digest(final)) if x.world==GG else x for x in out.caches))
        new={**fl,GG:final};self._validate(out,new);self._validate_bag(out,new,nxt)
        return sha,out,new,nxt,candidate
    def publish_ghost_overlay(self,raw,oam,staged):
        old,out,new,bag,candidate=self.prepare_ghost_overlay(raw,oam)
        require(staged==candidate,'actual native Ghost common species readback differs')
        with self._lock():
            require(self._read_joint()[2]==old,'stale common Ghost owner')
            return self._write_locked(out,new,bag)
    def ordinary_ghost_overlay_save(self,saved,stable):
        with self._lock():
            s,fl,sha,bag=self._read_joint()
            require(s.active==GG and s.generation==44 and not bag.shared and flash(saved)==flash(stable),'stable native Ghost ordinary Save required')
            c=self.carts[GG];p=self.profiles[GG].native;raw=flash(saved)
            a,b=(read(p,c.original,x) for x in (fl[GG],raw))
            require(b.generation==a.generation+1 and b.party==a.party and b.storage==a.storage and b.party[1]==self.gg_card
                    and struct.unpack_from('<hhBB',raw,b.sections[1])==(25,14,3,0)
                    and region(GG).capture(c.original,raw)==((),dict(bag.buckets)[GG]),'actual native Ghost Save changed custody')
            for snap in (saved,stable):
                verify_live(self.trainer,GG,raw,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0]);self.verify_bag_snapshot(GG,snap)
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                require(not plan(b,b,Aliases(sb,pc),snap[:RAM]).changes,'native Ghost Save aliases differ')
            out=make(GG,s.generation+1,s.boxes,s.entries,self.bindings,tuple(
                replace(x,native_generation=b.generation,flash_sha=digest(raw),epoch=s.generation+1) if x.world==GG else x for x in s.caches))
            return self._write_locked(out,{**fl,GG:raw},replace(bag,generation=out.generation))
    def verify_cold_ghost_overlay(self,cold):
        s,fl,sha,bag=self.recover_joint()
        require(s.active==GG and s.generation==45 and not bag.shared and flash(cold)==fl[GG],'actual common Ghost cold owner differs')
        c=self.carts[GG];n=read(self.profiles[GG].native,c.original,fl[GG])
        sb,pc=struct.unpack_from('<I',cold,RAM+0x5008)[0],struct.unpack_from('<I',cold,RAM+0x5010)[0]
        verify_live(self.trainer,GG,fl[GG],cold[:RAM],struct.unpack_from('<I',cold,RAM+0x500c)[0]);self.verify_bag_snapshot(GG,cold)
        require(not plan(n,n,Aliases(sb,pc),cold[:RAM]).changes and n.party[1]==self.gg_card
                and all(same_owner(self.trainer,x) for x in n.party) and not same_owner(self.trainer,n.boxed[0][1])
                and region(GG).capture(c.original,fl[GG])==((),dict(bag.buckets)[GG]),
                'cold Ghost common species/PC/identity/bag differs')
        return dict(owner=sha,flash=digest(fl[GG]),snapshot=digest(cold),native_generation=n.generation)
