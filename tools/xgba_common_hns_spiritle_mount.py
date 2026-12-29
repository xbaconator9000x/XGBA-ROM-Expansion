"""R144 source-native Ghost Spiritle resource pack and exact H&S runtime ABI.

No source assets are committed. Reuse the existing reviewed Startle935
adapter, rather than replacing any existing H&S move. Only the current
species/party state and current move list are admitted; broader learnset
and evolution execution is not implied by the retained origin metadata.
"""
from xgba_ghost_primary_rival import *
from xgba_chikorita_rr_review import _label
from xgba_shared_dex_extract import GG as GHOST_ORIGIN,graphics,learnset,moves,abilities,packed
from xgba_hns_foreign_rowlet import SPECIES as HNS_TABLE,BASE
from xgba_shared_dex_icons import palette,pointer_span
from xgba_shared_dex_hns import picture,text_at
from xgba_foreign_rr_battle_diagnostic import enc,literal_lz,align
from xgba_shared_species_store import build,load
from xgba_resource_sidecar import iter_resource_chunks
from xgba_battle_sprite_framing import bounds,pixels,translate_bottom

CANON_SPIRITLE=SPIRITILE_CANON
HNS_FIRST=1525
HNS_LAST=1572
HNS_ARENA=(0x1f40000,0x1f50000)
HNS_PREPARED='b0df9f6e6739dc107c42821218169a7f28b0e4949e2a519a7f23750dfa131213'
HNS_STARTLE=935
HNS_ABILITY=0xd35cbc
HNS_SPIRITLE_SLOT=1525

def spiritle_pages(ghost):
    """Retain source pages and full origin learnset/evolution data as escrow."""
    require(digest(ghost)==GHOST_ORIGIN.sha,'exact Ghost Grey 1.0.5 origin required')
    i=7;name=ghost[0x245ee0+i*11:0x245ee0+(i+1)*11];stats=ghost[0x254784+i*28:0x254784+(i+1)*28]
    require(_label(name)=='spiritle' and stats==bytes.fromhex('2c30412b32400b072d420000000000007f1446030102437200010000'),'source Spiritle definition drift')
    p,prov=graphics(ghost,i)
    p.update({'name.raw':name,'base-stats.raw':stats,
              'front.coords':ghost[0x2349cc+i*4:0x2349cc+(i+1)*4],
              'back.coords':ghost[0x235e6c+i*4:0x235e6c+(i+1)*4],
              'evolutions.raw':ghost[0x259754+i*40:0x259754+(i+1)*40]})
    ls,ptr=learnset(ghost,i,GHOST_ORIGIN)
    p['learnset.json']=packed(ls)
    move_ids={x['native_move_id'] for x in ls};ability_ids=set(stats[22:24])-{0}
    for ref,data in {**moves(ghost,GHOST_ORIGIN,move_ids),**abilities(ghost,GHOST_ORIGIN,ability_ids)}.items():
        p[ref.removeprefix(GHOST_ORIGIN.origin+'.')+'.json']=data
    icon=u32(ghost,0x3d37a0+i*4);iconpal=ghost[0x3d3e80+i]
    require(iconpal==0 and icon==0x08d346b4,'native source icon registry drift')
    p['icon.tiles']=pointer_span(ghost,icon,1024,4);_,p['icon.palette']=palette(ghost,0x3d4038,iconpal,5)
    p['definition.json']=packed(dict(canonical_id=CANON_SPIRITLE,
        origin=dict(id=GHOST_ORIGIN.origin,sha256=GHOST_ORIGIN.sha),native_species_id=i,
        graphics=prov,learnset_pointer=ptr,source_type_ids=list(stats[6:8]),
        source_abilities=list(stats[22:24]),resource_sha256={k:digest(v) for k,v in p.items()}))
    return {CANON_SPIRITLE+'.'+k:v for k,v in p.items()}

def allocate_hns_species(mounted,ids,*,prior=()):
    """Append-only, namespaced allocations in the exact reviewed spare range."""
    require(digest(mounted)==HNS_PREPARED,'exact prepared H&S selector required')
    ids=tuple(ids);prior=tuple(prior)
    require(all(type(x) is str and '.' in x for x in ids) and len(ids)==len(set(ids))
            and all(type(x) is Slot for x in prior)
            and tuple(x.native for x in prior)==tuple(range(HNS_FIRST,HNS_FIRST+len(prior)))
            and len({x.canonical for x in prior})==len(prior)
            and {x.canonical for x in prior}<=set(ids),'invalid or unstable H&S canonical allocation')
    fresh=sorted(set(ids)-{x.canonical for x in prior})
    out=(*prior,*(Slot(x,HNS_FIRST+len(prior)+i) for i,x in enumerate(fresh)))
    require(not out or out[-1].native<=HNS_LAST,'H&S reviewed spare range exhausted')
    require(all(mounted[HNS_TABLE+s.native*268:HNS_TABLE+(s.native+1)*268]==bytes(268) for s in out),'H&S native species collision')
    return out

def review_hns_mechanics(h,source):
    """Check actual existing H&S Startle and native move/ability records."""
    require(digest(h)==HNS_PREPARED,'exact prepared H&S required')
    at=u32(h,0x1cc)-BASE
    require(at==0x1f21f78,'existing shared Startle move table drift')
    a,b,c=(h[at+i*68:at+(i+1)*68] for i in (33,39,HNS_STARTLE))
    require(_label(bytes.fromhex(text_at(h,u32(a,0))))=='tackle'
            and _label(bytes.fromhex(text_at(h,u32(b,0))))=='tail whip'
            and _label(bytes.fromhex(text_at(h,u32(c,0))))=='startle',
            'target current move names differ')
    require((u16(c,8),u16(c,10)&31,(u16(c,10)>>5)&3,u16(c,10)>>7,u16(c,12)&127,c[14])
            ==(1,8,0,40,95,35)
            and c[14:]==a[14:] and (u16(b,8),u16(b,10),u16(b,12)&127,b[14])==(16,0x41,100,30),
            'target move effect/power/type/category/accuracy/PP differs')
    for i,name in ((67,'torrent'),(142,'overcoat')):
        data=h[HNS_ABILITY+i*28:HNS_ABILITY+(i+1)*28]
        require(_label(data[:20])==name,'target ability identity differs')
    require(_label(bytes.fromhex(text_at(h,u32(h,HNS_ABILITY+142*28+20))))=='blocks weather and powder?',
            'target Overcoat description differs')
    require(source['base-stats.raw'][22:24]==bytes((67,114)),'source ability identity differs')
    s,t=(json.loads(source[f'move.{i:04x}.json']) for i in (33,39))
    require((s['effect'],s['power'],s['type_id'],s['accuracy'],s['pp'])==(0,40,7,95,35)
            and (t['effect'],t['power'],t['type_id'],t['accuracy'],t['pp'])==(19,0,0,100,30),
            'source current move semantics drift')
    require(_label(bytes.fromhex(s['name_raw']))=='startle' and _label(bytes.fromhex(t['name_raw']))=='tail whip'
            and _label(bytes.fromhex(json.loads(source['ability.0072.json'])['name_raw']))=='overcoat',
            'source move or ability names drift')
    return dict(startle=935,tail_whip=39,overcoat=142,torrent=67)

def materialize_spiritle(ghost,h,manifest):
    p=spiritle_pages(ghost);m=load(manifest)
    require(set(m.resources)==set(p),'foreign source pack scope differs')
    for k,v in p.items():require(b''.join(iter_resource_chunks(m,k,256))==v,'foreign source page receipt differs')
    slots=allocate_hns_species(h,(CANON_SPIRITLE,));slot=slots[0].native
    source={k.removeprefix(CANON_SPIRITLE+'.'):v for k,v in p.items()}
    mechanics=review_hns_mechanics(h,source)
    row=h[HNS_TABLE+7*268:HNS_TABLE+8*268]
    ghostslot=h[HNS_TABLE+1524*268:HNS_TABLE+1525*268]
    require(_label(row[44:57])=='squirtle' and row[:8]==bytes((44,48,65,43,50,64,12,12))
            and _label(ghostslot[44:57])=='rowlet' and ghostslot[:8]==bytes((45,49,49,45,65,65,13,8))
            and picture(h,u32(row,0x58))[1]==4096 and picture(h,u32(row,0x5c))[1]==2048,
            'native spare/template/previous foreign species differs')
    require(h[HNS_ARENA[0]:HNS_ARENA[1]]==b'\xff'*(HNS_ARENA[1]-HNS_ARENA[0]),'runtime arena occupied')
    out=bytearray(h);cursor=HNS_ARENA[0];spans=[]
    def add(data):
        nonlocal cursor
        start=cursor;end=start+len(data)
        require(end<=HNS_ARENA[1] and h[start:end]==b'\xff'*len(data),'H&S runtime arena exhausted')
        out[start:end]=data;cursor=align(end);spans.append((start,end))
        return BASE+start
    r=bytearray(row);src=source['base-stats.raw']
    r[:8]=src[:6]+bytes((12,8));r[8]=src[8]
    # Preserve source EV-zero, source gender/egg/friendship/growth/egg group.
    r[12:14]=bytes(2);r[18:24]=src[16:22];struct.pack_into('<3H',r,24,67,142,0)
    # Current move set only. Keep complete origin resource escrow, not an
    # incorrectly translated stock Squirtle learnset/evolution.
    for off in (0x9c,0xa0,0xa4,0xa8,0xac):put32(r,off,0)
    put32(r,0x98,add(struct.pack('<6H',935,1,39,4,0xffff,0xffff)))
    framing={}
    for off,key,qty,offset in ((0x58,'front.tiles',2,row[0x89]),(0x5c,'back.tiles',1,row[0x8b])):
        require(len(source[key])==2048,'native source frame geometry')
        framed=translate_bottom(source[key],63-offset)
        framing[key]=dict(before=bounds(pixels(source[key])),after=bounds(pixels(framed)),offset=offset)
        put32(r,off,add(literal_lz(framed*qty)))
    for off,key in ((0x60,'normal.palette'),(0x64,'shiny.palette')):
        put32(r,off,add(source[key]))
    # Exact source silhouettes are losslessly translated vertically to
    # the target template baseline, matching 63 minus native y offset.
    # This avoids buried/cropped Ghost back sprites on H&S.
    r[0x88:0x8c]=bytes((source['front.coords'][0],row[0x89],source['back.coords'][0],row[0x8b]))
    # Grayscale source silhouette mapped to the closest native grey entries.
    pal_idx=1;_,dp=palette(h,u32(h,0x140)-BASE,pal_idx,5)
    a=struct.unpack('<16H',gray(source['icon.palette']));b=struct.unpack('<16H',dp)
    shades=[i for i,v in enumerate(b) if i and v&31==((v>>5)&31)==((v>>10)&31)]
    require(len(shades)>=3,'target grayscale icon palette unavailable')
    mapping={0:0,**{i:min(shades,key=lambda j:abs((a[i]&31)-(b[j]&31))) for i in range(1,16)}}
    icon=bytes(mapping[v&15]|mapping[v>>4]<<4 for v in source['icon.tiles'])
    put32(r,0x6c,add(icon));r[142]=(r[142]&~7)|pal_idx
    r[44:57]=enc('SPIRITLE').ljust(13,b'\0');put16(r,60,0)
    pos=HNS_TABLE+slot*268;out[pos:pos+268]=r;spans.append((pos,pos+268))
    i=0
    for a,b in sorted(spans):
        require(i<=a and out[i:a]==h[i:a],'unowned native bytes changed');i=b
    require(out[i:]==h[i:] and out[HNS_TABLE+7*268:HNS_TABLE+8*268]==row
            and out[HNS_TABLE+1524*268:HNS_TABLE+1525*268]==ghostslot,'prior native/sidecar species overwritten')
    return bytes(out),dict(slot=slot,bytes_used=cursor-HNS_ARENA[0],changed_spans=len(spans),
                          mount_sha=digest(out),prior_sha=digest(h),mechanics=mechanics,
                          manifest_sha=m.source_identity.sha256,canonical_id=CANON_SPIRITLE,framing=framing)

def hns_spiritle_candidate(raw,trainer):
    """Origin-preserving current-level exact target candidate, not generic conversion."""
    require(digest(raw)==RIVAL_SPIRITLE and uid(raw)==SPIRITILE_UID and same_owner(trainer,raw),'exact canonical Ghost Spiritle required')
    pid,ot,p=unpack_record(raw);g,a,m=(bytearray(p[k]) for k in 'GAM')
    require(u16(g,0)==7 and u32(g,4)==168 and g[8:]==bytes((0,70,0,0))
            and bytes(a)==struct.pack('<4H4B',33,39,0,0,35,30,35,35)
            and m[:4]==bytes.fromhex('00580522') and u32(m,4)>>30==2 and not any(m[8:])
            and p['E']==bytes(12) and raw[84]==5 and u16(raw,86)==u16(raw,88)==19,
            'exact current Ghost starter semantics differ')
    put16(g,0,HNS_SPIRITLE_SLOT|(12<<11));put16(g,10,1)
    put16(a,0,HNS_STARTLE);a[10:12]=bytes(2)
    m[1]=0xd7;put16(m,2,u16(m,2)&~0x7800);put32(m,4,u32(m,4)&0x3fffffff);put32(m,8,1<<29)
    header=bytearray(raw[:32]);header[16:18]=b'\xff'*2;put16(header,30,0)
    out=pack_record(header,{**p,'G':bytes(g),'A':bytes(a),'M':bytes(m)},raw[80:])
    q,z,blocks=unpack_record(out)
    require((q,z)==(pid,ot) and uid(out)==SPIRITILE_UID and out[:16]==raw[:16]
            and blocks['E']==p['E'] and out[80:]==raw[80:]
            and u32(blocks['G'],4)==168 and u32(blocks['M'],4)&0x3fffffff==u32(p['M'],4)&0x3fffffff,
            'target identity, date/condition or origin IV differs')
    return out

R143='21bc3c38deb9020275ad3a1b458b24de7e2291f2a3a321531f04ed7f870ae781'
HNS_SPIRITLE_MOUNT='e98aabc0546a76970a7c175240ef917349610c3cfa7b072e70c70705d684184b'
SPIRITLE_PACK='bae3222e7747a396bb769b1a89e137fbb1f19e6679772da80fcb658bd1fd820e'
HNS_SPIRITLE_CARD='a822527d599eb7ee0fea631d8815b658e0e640fa72d8c20c2d1a7b79571b1688'
HNS_DIAGNOSTIC_FLASH='109bbfcb46b8cd43ea85addea9e94a8b6d7f4d70a3fbb7a272d9d7c8d189f681'
HNS_DIAGNOSTIC_SAVE_FLASH='141d32908fdc660cee22199cca2c35f7972f5149f19c8093ad6e12c8aef8a9b6'
HNS_DIAGNOSTIC_COLD='d8f0b816022b6e18e529a6942375a5d40f9dbfbb55af6285395e8afe86e29e92'
HNS_DIAGNOSTIC_SAVE='a75ba9fc56269dc83bede76a95953a501aaba0845d650e165c88a0d6da2ee787'
HNS_DIAGNOSTIC_STABLE='b7e4c358d61c220d9efb4e35192f0d872d7b0c7f0e004fea14af14b39d503fc6'

class CommonHnsSpiritleOwner(PrimaryGhostRivalOwner):
    """Exact reviewed view admission; primary live route remains guarded."""
    def __init__(self,*args,spiritile,gg_chiko_after,spiritle_after,hns_mounted,hns_manifest):
        super().__init__(*args,spiritile=spiritile,gg_chiko_after=gg_chiko_after,spiritle_after=spiritle_after)
        self.base_hns=self.carts[HNS]
        require(digest(self.base_hns.selector)==HNS_PREPARED and digest(hns_mounted)==HNS_SPIRITLE_MOUNT
                and load(hns_manifest).source_identity.sha256==SPIRITLE_PACK,'exact reviewed H&S Spiritle mount and source pack required')
        self.carts[HNS]=Cart(HNS,self.base_hns.original,hns_mounted)
        self.profiles[HNS]=replace(self.profiles[HNS],cart_sha=HNS_SPIRITLE_MOUNT)
        self.identity['carts'][HNS]=[digest(self.base_hns.original),HNS_SPIRITLE_MOUNT]
        self.hns_spiritle=hns_spiritle_candidate(spiritle_after,self.trainer)
        require(digest(self.hns_spiritle)==HNS_SPIRITLE_CARD,'exact target Spiritle native card required')
        self.spiritile=replace(self.spiritile,revisions=(*self.spiritile.revisions[:-1],replace(self.spiritile.revisions[-1],
            views=(*self.spiritile.revisions[-1].views,View(HNS,(self.hns_spiritle,),None)))))
        self.bindings=(*self.bindings[:-1],self.spiritile);verify_binding_ots(self.bindings)
        self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['primary_ghost_spiritle_mount_origin']=R143
        self.identity['primary_ghost_spiritle_manifest']=SPIRITLE_PACK
    def _schema(self):return 'xgba-three-same-player-v16-common-hns-spiritle'
    def scoped_hns_aliases(self,raw,snapshot,**kwargs):
        """Explicit exact new overlay pin, use unchanged predecessor field ABI.

        materialize_spiritle restricts modifications to one species record
        and its private tail pages. Existing field code, portal, bag and PC
        structures are byte exact. The original live_aliases API remains
        unchanged and does not accept the new selector by itself.
        """
        require(digest(self.carts[HNS].selector)==HNS_SPIRITLE_MOUNT
                and digest(self.base_hns.selector)==HNS_PREPARED,'exact H&S runtime ABI scope required')
        return live_aliases(self.base_hns.original,self.base_hns.selector,raw,snapshot,**kwargs)
    def register_hns_spiritle(self,old,cold,saved,stable):
        require(type(old)==PrimaryGhostRivalOwner and old.path==self.path and old.trainer==self.trainer
                and old.carts[HNS]==self.base_hns and all(old.carts[w]==self.carts[w] for w in (GG,RR))
                and self.bindings[:-1]==old.bindings[:-1]
                and self.spiritile.revisions[:-1]==old.spiritile.revisions[:-1]
                and self.spiritile.revision(1).canonical==old.spiritile.revision(1).canonical
                and self.spiritile.revision(1).view(GG)==old.spiritile.revision(1).view(GG),'exact R143 owner required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R143 and s.active==GG and s.generation==47 and bag.shared==BALL_REWARD
                and digest(cold)==HNS_DIAGNOSTIC_COLD and digest(saved)==HNS_DIAGNOSTIC_SAVE
                and digest(stable)==HNS_DIAGNOSTIC_STABLE and digest(flash(cold))==HNS_DIAGNOSTIC_FLASH
                and flash(saved)==flash(stable) and digest(flash(saved))==HNS_DIAGNOSTIC_SAVE_FLASH,
                'exact isolated native H&S Spiritle readback required')
            c=self.carts[HNS];p=self.profiles[HNS].native;g=self.carts[GG]
            before,native,post=(read(p,c.original,x) for x in (fl[HNS],flash(cold),flash(saved)))
            provisional=make(HNS,s.generation,s.boxes,s.entries,self.bindings,s.caches)
            prepared=stage_native(provisional,p,0,self.bindings,c.original,before)
            bag_next=region(GG).stage_depart(g.original,fl[GG],bag,s.generation,HNS_BAG)
            final=hns_bag_rewrite(c.original,prepared.staged,bag_next,
                expected_sha=digest(prepared.staged),expected_save_generation=before.generation,compact_shared=True)
            require(final==native.flash and native.party==(before.party[0],self.starter.revision(4).canonical,self.hns_spiritle)
                    and post.party==native.party and post.storage==native.storage==before.storage
                    and post.generation==native.generation+1
                    and all(bag_capture(c.original,n.flash)==(BALL_REWARD,LOCAL) for n in (native,post))
                    and all(same_owner(self.trainer,x) for x in native.party)
                    and not same_owner(self.trainer,native.boxed[0][1]),'isolated native target cards/PC/bag differ')
            for snap,n in ((cold,native),(saved,post),(stable,post)):
                sb1,sb2,pc,_=self.scoped_hns_aliases(n.flash,snap)
                verify_live(self.trainer,HNS,n.flash,snap[:RAM],sb2)
                require(not plan(n,n,hns_aliases(sb1,pc),snap[:RAM]).changes,'native H&S target alias readback differs')
            # Registration adds a reviewed current destination view only.
            # Isolated H&S Flash/Save remains diagnostic, not actual travel.
            out=make(GG,48,s.boxes,s.entries,self.bindings,tuple(
                replace(x,epoch=48) if x.world==GG else x for x in s.caches))
            return self._write_locked(out,fl,replace(bag,generation=out.generation))
