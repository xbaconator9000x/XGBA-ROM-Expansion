"""R148 exact origin-resource RR sidecar for present Spiritle state only."""
from xgba_spiritle_hns_name_battle import *
from xgba_chikorita_rr_review import _label
from xgba_shared_dex_rr import row,TABLES
from xgba_rr_foreign_icon import rgb

RR_SPIRITLE_SLOT=255 # 252 Rowlet; 253 Pelagecko / 254 Caroot reserved from existing diagnostic bindings
RR_SPIRITLE_ARENA=(0x1ff0000,0x1ff4000)
RR_STARTLE=821
RR_SPIRITLE_CANONICAL='8a73bca727ea62e94a896ef4ab2332c61c24dc735f63cc8fa937097562add431'

def rr_clear_slot(rr,slot):
    require(255<=slot<=276 and row(rr,0x17b98ec,slot,28)==bytes(28)
            and row(rr,0x14042cc,slot,11)==b'\xac'+b'\xff'*10
            and u32(rr,0x180175c+4*slot)==0x09811205
            and u32(rr,0x17fe6cc+4*slot)==0x0965bcf0 and rr[0x17fe164+slot]==0,
            'RR reserved slot not empty')
    for kind,table in TABLES:
        p,a,b=struct.unpack('<IHH',row(rr,table,slot,8))
        require((p,a,b)==({'front':(0x095b3820,2048,slot),'back':(0x0948a26c,2048,slot),
                           'normal':(0x095b39a4,slot,0),'shiny':(0x0948a3f0,slot+1381,0)}[kind]),
                'RR reserved graphics collision')
    require(row(rr,0x17b5830,slot,4)==bytes.fromhex('88010000')
            and row(rr,0x17f8c30,slot,4)==bytes.fromhex('88060000'),'RR reserved framing differs')

def materialize_rr_spiritle(ghost,rr,manifest):
    require(digest(rr)==RR_MOUNT,'exact resident RR selector required')
    p=spiritle_pages(ghost);m=load(manifest)
    require(set(m.resources)==set(p),'source manifest extent differs')
    for k,v in p.items():require(b''.join(iter_resource_chunks(m,k,256))==v,'source sidecar page differs')
    src={k.removeprefix(CANON_SPIRITLE+'.'):v for k,v in p.items()}
    slot=RR_SPIRITLE_SLOT;rr_clear_slot(rr,slot)
    stats=src['base-stats.raw']
    require(row(rr,0x17b98ec,7,28)[6:8]==bytes((11,11))
            and row(rr,0x17b98ec,92,28)[6:8][0]==7
            and stats[6:8]==bytes((11,7)) and stats[22:24]==bytes((67,114))
            and all(_label(row(rr,0x10e32c0,i,17))==_label(bytes.fromhex(json.loads(src[f'ability.{i:04x}.json'])['name_raw']))==n
                    for i,n in ((67,'torrent'),(114,'overcoat'))),'RR native type/ability identity differs')
    desc=enc('Immune to weather and powder')[:-1]+b'\xad\xff'
    require(u32(rr,0x1009b84+114*4)==0x090e1cc6 and u32(ghost,0x9507f0+114*4)==0x08950e80
            and rr[0x10e1cc6:0x10e1cc6+len(desc)]==ghost[0x950e80:0x950e80+len(desc)]==desc,
            'source and native RR Overcoat descriptions differ')
    require(stats[19]==3 and struct.unpack_from('<2I',rr,0x1155d4c+5*4)==(134,179),
            'RR current-level growth threshold differs')
    for origin,target,n,record in ((33,821,'startle',bytes.fromhex('0028075f23')),
                                  (39,39,'tail whip',bytes.fromhex('130000641e'))):
        d=json.loads(src[f'move.{origin:04x}.json'])
        require(_label(bytes.fromhex(d['name_raw']))==_label(row(rr,0x10eeedc,target,17))==n
                and bytes.fromhex(d['record_raw'])[:5]==row(rr,0x11521d0,target,12)[:5]==record,
                'RR exact reviewed current move mechanics differ')
    require(row(rr,0x11521d0,821,12)==bytes.fromhex('0028075f2300000013640000')
            and row(rr,0x11521d0,39,12)==bytes.fromhex('130000641e00080016000208')
            and u32(rr,0x100baf0+821*4)==u32(rr,0x100baf0+33*4),'existing Startle/Tail Whip adapter drift')
    require(tuple((x['level'],x['native_move_id']) for x in json.loads(src['learnset.json']) if x['level']<=5)==((1,33),(4,39)),
            'source current-level learnset differs')
    begin,end=RR_SPIRITLE_ARENA
    require(rr[begin:end]==b'\xff'*(end-begin),'RR private resource arena occupied')
    out=bytearray(rr);cursor=begin;spans=[]
    def put(at,data):
        out[at:at+len(data)]=data;spans.append((at,at+len(data)))
    def add(data):
        nonlocal cursor
        at=cursor;require(at+len(data)<=end,'RR private resource space exhausted')
        put(at,data);cursor=align(at+len(data));return BASE+at
    native=bytearray(28);native[:20]=stats[:20];native[20:24]=stats[20:24];native[24:28]=bytes((0,128,0,0))
    put(0x17b98ec+slot*28,native);put(0x14042cc+slot*11,enc('SPIRITLE').ljust(11,b'\xff'))
    for k,t in TABLES:
        page=src[k+('.tiles' if k in ('front','back') else '.palette')]
        if k=='back':page=translate_bottom(page,61)
        put(t+8*slot,struct.pack('<I',add(literal_lz(page))))
    put(0x180175c+4*slot,struct.pack('<I',add(struct.pack('<HBHBHB',821,1,39,4,0,255))))
    source=struct.unpack('<16H',src['icon.palette']);dest=struct.unpack_from('<16H',rr,0x3d3740)
    used={v for b in src['icon.tiles'] for v in (b&15,b>>4)}
    require(used=={0,3,15},'source icon palette differs')
    gray_indices=[i for i in range(1,16) if len(set(rgb(dest[i])))==1]
    mapping={0:0,**{i:min(gray_indices,key=lambda j:sum((a-b)**2 for a,b in zip(rgb(source[i]),rgb(dest[j])))) for i in used-{0}}}
    require(mapping=={0:0,3:3,15:15},'RR grayscale icon mapping differs')
    icon=bytes(mapping[b&15]|(mapping[b>>4]<<4) for b in src['icon.tiles'])
    put(0x17fe6cc+slot*4,struct.pack('<I',add(icon)))
    i=0
    for a,b in sorted(spans):
        require(i<=a and out[i:a]==rr[i:a],'unowned RR bytes changed');i=b
    require(out[i:]==rr[i:] and all(row(out,0x17b98ec,k,28)==row(rr,0x17b98ec,k,28) for k in (7,152,252,253,254)),
            'prior native or reserved species overwritten')
    return bytes(out),dict(slot=slot,manifest_sha=m.source_identity.sha256,mount_sha=digest(out),spans=len(spans),bytes_used=cursor-begin,canonical=CANON_SPIRITLE)

def rr_spiritle_card(origin):
    require(digest(origin)==RR_SPIRITLE_CANONICAL and uid(origin)==SPIRITILE_UID,'exact gen53 canonical Ghost Spiritle required')
    pid,ot,p=unpack_record(origin);g,a,m=p['G'],p['A'],p['M']
    require(pid%25==5 and pid&1 and g==struct.pack('<HHIBBBB',7,0,168,0,71,0,0)
            and a==struct.pack('<4H4B',33,39,0,0,32,30,35,35)
            and m[:4]==bytes.fromhex('00580522') and u32(m,4)>>30==2 and p['E']==bytes(12)
            and not any(m[8:]) and struct.unpack_from('<7H',origin,86)==(14,19,8,12,9,10,11),
            'native source current stats/PP/identity differ')
    iv=tuple((u32(m,4)>>(5*i))&31 for i in range(6));level=origin[84]
    base=(44,48,65,43,50,64);stats=[(2*b+i)*level//100+(level+10 if k==0 else 5)
                                    for k,(b,i) in enumerate(zip(base,iv))]
    stats[1]=stats[1]*9//10;stats[2]=stats[2]*11//10 # native PID nature 5 Bold
    require(tuple(stats)==struct.unpack_from('<6H',origin,88) and 134<=168<179,
            'native RR current cached stats/XP do not agree')
    head=bytearray(origin[:28])+bytes(4);head[16:18]=b'\xff'*2
    # RR normal second ability uses native odd PID; no hidden ability bit.
    growth=struct.pack('<HHIBBBB',RR_SPIRITLE_SLOT,0,168,0,71,3,0)
    attacks=struct.pack('<4H4B',821,39,0,0,32,30,0,0)
    misc=bytes((m[0],RR_FOREIGN_MET))+struct.pack('<H',u16(m,2)&0x87ff)+struct.pack('<I',u32(m,4)&0x3fffffff)+m[8:]
    out=bytes(head)+growth+attacks+p['E']+misc+origin[80:]
    require(uid(out)==SPIRITILE_UID and out[80:]==origin[80:] and len(out)==100,'RR target card identity/HP differs')
    return out

def rr_chikorita_current(origin,prior):
    require(digest(origin)==HNS_CHIKO_71 and digest(prior)==RR_CHANGED_CARD and uid(origin)==uid(prior)==STARTER_UID,
            'exact Chikorita current/prior cards required')
    _,_,p=unpack_record(origin);g,a,m=p['G'],p['A'],p['M']
    require(u32(g,4)==168 and g[9]==71 and a==struct.pack('<4H4B',33,45,0,0,35,40,0,0)
            and p['E']==bytes(12) and prior[80:86]==origin[80:86] and prior[88:]==origin[88:]
            and 134<=168<179,'Chikorita current source semantics differ')
    out=bytearray(prior);put32(out,36,168);out[41]=71;out[53]=40;put16(out,86,19)
    require(out[80:]==origin[80:] and uid(out)==STARTER_UID,'Chikorita target current stats differ')
    return bytes(out)

RR_SPIRITLE_MOUNT='05155a60c4119d8b9705945d7235d47d736825d5426470212e233bd36ad6e232'
RR_SPIRITLE_CARD='efabae06a73de6272c430b440aa7a3d000d68410eaa499f5a366e91dbb0de3f5'
RR_CHIKO_CURRENT='4ea9a5e287384c79c1a594fca4216dfccd26dc23342e5f882d513e7a1a6022ee'

class RrSpiritleCandidate(HnsSpiritleNameOwner):
    """Candidate registry: only scoped isolated projection before readback."""
    def __init__(self,*args,rr_manifest,**kwargs):
        super().__init__(*args,**kwargs)
        self.base_rr=self.carts[RR]
        r,report=materialize_rr_spiritle(self.carts[GG].original,self.base_rr.selector,rr_manifest)
        require(digest(r)==RR_SPIRITLE_MOUNT,'exact candidate mount differs')
        self.carts[RR]=Cart(RR,self.base_rr.original,r)
        self.profiles[RR]=replace(self.profiles[RR],cart_sha=RR_SPIRITLE_MOUNT)
        self.identity['carts'][RR]=[digest(self.base_rr.original),RR_SPIRITLE_MOUNT]
        v=self.starter.revision(5);c=rr_chikorita_current(v.canonical,self.starter.revision(3).view(RR).parties[0])
        z=self.spiritile.revision(3);q=rr_spiritle_card(z.canonical)
        require(digest(c)==RR_CHIKO_CURRENT and digest(q)==RR_SPIRITLE_CARD
                and all(same_owner(self.trainer,t) for t in (c,q)),'RR candidates differ')
        self.starter=replace(self.starter,revisions=(*self.starter.revisions[:-1],replace(v,views=(*v.views,View(RR,(c,),None)))))
        self.spiritile=replace(self.spiritile,revisions=(*self.spiritile.revisions[:-1],replace(z,views=(*z.views,View(RR,(q,),None)))))
        self.bindings=(*self.bindings[:-2],self.starter,self.spiritile);verify_binding_ots(self.bindings)
        self.identity['binding_sha']=binding_pin(self.bindings)
        self.identity['native_rr_spiritle_candidate_origin']='28a87434b9fb1a0237ed3a271624fd6c499166b88649fa6fd6ead5dea6b77309'
        self.report=report
    def _schema(self):return 'xgba-three-same-player-v19-rr-spiritle-candidate'
    def prepare_isolated_rr(self,old):
        from xgba_rr_shared_pc_named import named_stage
        from xgba_tardis_hns_bag import stage_depart
        require(type(old)==HnsSpiritleNameOwner and old.path==self.path and old.trainer==self.trainer
                and old.carts[RR]==self.base_rr and all(old.carts[w]==self.carts[w] for w in (HNS,GG))
                and old.bindings[:-2]==self.bindings[:-2] and old.starter.revisions[:-1]==self.starter.revisions[:-1]
                and old.spiritile.revisions[:-1]==self.spiritile.revisions[:-1],
                'exact previous R147 primary required')
        s,fl,sha,bag=old.recover_joint()
        require(sha=='28a87434b9fb1a0237ed3a271624fd6c499166b88649fa6fd6ead5dea6b77309'
                and s.generation==53 and s.active==HNS and bag.shared==BALL_REWARD,'exact gen53 active primary required')
        r=self.carts[RR];p=self.profiles[RR].native
        before=read(p,r.original,fl[RR]);st=make(RR,s.generation,s.boxes,s.entries,self.bindings,s.caches)
        prepared=named_stage(st,p,s.cache(RR).page,self.bindings,r.original,before)
        a=read(p,r.original,prepared.staged)
        bn=stage_depart(self.carts[HNS].original,fl[HNS],bag,s.generation,region(RR).PROFILE)
        final=region(RR).rewrite(r.original,a.flash,bn,expected_sha=digest(a.flash),expected_save_generation=a.generation,compact_shared=True)
        actual=read(p,r.original,final)
        require(tuple(digest(x) for x in actual.party)==(digest(self.bindings[0].revision(QUILAVA_61).view(RR).parties[0]),RR_CHIKO_CURRENT,RR_SPIRITLE_CARD)
                and actual.storage==before.storage and actual.generation==before.generation
                and region(RR).capture(r.original,final)==(BALL_REWARD,dict(bag.buckets)[RR]),'isolated candidate custody differs')
        return final

RR_ISOLATED_FLASH='65e7b1acdb69612805b5337a4c2967abe986fba4f76f661f533a88c98c955ac8'
RR_ISOLATED_BEFORE='03df516a71c62464945a07597738eb5684c2af3746b04c93b969cd24c648eaf5'
RR_ISOLATED_SAVE='d3c7917ad946556a501a99126d48e49770e4afe3f5aff941e3dd933d6544c1fc'
RR_ISOLATED_STABLE='e12a0a1154afff9b84939f1f384ade3353013bb8711955ceee5ad6de52390fd6'
RR_ISOLATED_SAVED_FLASH='75f7d230e4af12236e7ae6d4c064809f4958f85be0c21a369ee19ecf0f29a010'
RR_ISOLATED_COLD='c8d83063725a579a74b5f7de4ad4eb870f40bb5748435882a2d00354633fa3fd'
R147_OWNER='28a87434b9fb1a0237ed3a271624fd6c499166b88649fa6fd6ead5dea6b77309'

class ReviewedRrSpiritleOwner(RrSpiritleCandidate):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.identity['native_rr_spiritle_isolated_receipt']=RR_ISOLATED_COLD
    def _schema(self):return 'xgba-three-same-player-v19-reviewed-rr-spiritle'
    def admit_isolated_rr(self,old,before,saved,stable,cold):
        staged=self.prepare_isolated_rr(old)
        require(digest(staged)==RR_ISOLATED_FLASH and staged==flash(before)
                and digest(before)==RR_ISOLATED_BEFORE and digest(saved)==RR_ISOLATED_SAVE
                and digest(stable)==RR_ISOLATED_STABLE and digest(cold)==RR_ISOLATED_COLD
                and flash(saved)==flash(stable)==flash(cold) and digest(flash(saved))==RR_ISOLATED_SAVED_FLASH,
                'exact isolated native RR readback required')
        with old._lock():
            s,fl,sha,bag=old._read_joint()
            require(sha==R147_OWNER and s.active==HNS and s.generation==53,'stale original primary')
            r=self.carts[RR];p=self.profiles[RR].native
            original,a,b=(read(p,r.original,v) for v in (fl[RR],staged,flash(saved)))
            require(a.party==b.party and b.storage==a.storage==original.storage and b.generation==a.generation+1
                    and all(same_owner(self.trainer,t) for t in a.party)
                    and not same_owner(self.trainer,a.boxed[0][1])
                    and all(region(RR).capture(r.original,v.flash)==(BALL_REWARD,dict(bag.buckets)[RR]) for v in (a,b)),
                    'isolated native RR card/PC/bag custody differs')
            for snap,n in ((before,a),(saved,b),(stable,b),(cold,b)):
                sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
                verify_live(self.trainer,RR,n.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
                require(not plan(n,n,Aliases(sb,pc),snap[:RAM]).changes,'isolated RR native aliases differ')
                # The exact 14-span candidate changes only species data/resources;
                # the predecessor native bag ABI and field callbacks are unchanged.
                old.verify_bag_snapshot(RR,snap)
            out=make(HNS,54,s.boxes,s.entries,self.bindings,tuple(replace(x,epoch=54) if x.world==HNS else x for x in s.caches))
            return self._write_locked(out,fl,replace(bag,generation=out.generation))
