"""Opt-in shared saved-checkpoint bridge for reviewed Ghost/RR resident pair.

Canonical provenance is held independently of target slots. Only this two-card
profile and level range are supported; other species, evolution, PC and
bag changes are deliberately not projected. The host must authenticate ROMs,
live aliases and native requests before committing the returned candidate.
"""
import copy, json, struct
from pathlib import Path
from xgba_tardis_party import unpack_record, pack_record, checked_sections, checksum, u16, u32, put16, digest
from xgba_rr_resident_return import RR_LAYOUT, FR_LAYOUT, R65_SAVE, partida
from xgba_tardis_shared_potion import durable_write

GG='ghost-grey'; RR='radical-red'
SCHEMA='xgba-pair-ledger-v1'
ROM={GG:('d927cc661dfe1aae8f2a0831b7d632797700e9ad4a6be2177d25056cbf01f4a5',
         'c630efd2e8e26f60c3cbd3a131ec996b1046ac28586c9d4e52df42f18cc2404e'),
     RR:('26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140',)}
INITIAL={GG:'8ca1eea453bc85f1cd6db132a3000012d2e68b163dc8e71948a3908f60830fe9',RR:R65_SAVE}
LAYOUT={GG:FR_LAYOUT,RR:RR_LAYOUT}
# Origin-keyed native bindings reviewed in R67–69, not numeric ID matching.
BIND={'ghost-grey.1.0.5.species.0001':{GG:1,RR:252},
      'radical-red.4.1.species.009b':{GG:440,RR:155}}
# Both exact native source growth tables rounded at level 5 differently.
GROWTH={GG:{5:135,6:179,7:236},RR:{5:134,6:179,7:236}}
HELD={GG:52,RR:139}
ANCHORS={
    'ghost-grey.1.0.5.species.0001':{
        GG:'1b1cbb3bbe3162128caedbee104c2ba1119df3830164f9dfe1cdc8c7f2851050',
        RR:'92070ef8fefa95d8f513f31c5e528f4346a45c3389dc8b2ecd7d46382ec2c21a'},
    'radical-red.4.1.species.009b':{
        GG:'b874f9c4bb4c24fbe772e176283baaa69c097127679035c95ee9ccf80b847ccd',
        RR:'f06659dfa39f9dd1d512d6f83284454591dd8afbd2238ec28a7a9a24eb2ad344'}}

def require(ok,msg):
    if not ok:raise ValueError(msg)
def mon(raw,world):
    require(len(raw)==100 and raw[19]&7==2,'expected non-egg occupied record')
    if world==GG:_,_,b=unpack_record(raw)
    else:b={k:raw[i:i+12] for k,i in zip('GAEM',(32,44,56,68))}
    return b
def ident(raw):return raw[:8].hex()
def records(raw,world):
    gen,rows=partida(raw,LAYOUT[world])
    require(len(rows)==2 and len({ident(c) for c in rows})==2,'unsupported native party count or duplicate identity')
    return gen,{ident(c):c for c in rows},[ident(c) for c in rows]
def kind(raw,world):
    species=u16(mon(raw,world)['G'],0)
    ids=[k for k,v in BIND.items() if species==v[world]]
    require(len(ids)==1,'unreviewed native species')
    return ids[0]
def origin(k):return GG if k.startswith(GG) else RR
def make(raw,world,*,held,xp,friend,pp,tail):
    b={k:bytearray(v) for k,v in mon(raw,world).items()}
    put16(b['G'],2,HELD[world] if held else 0)
    struct.pack_into('<I',b['G'],4,xp);b['G'][9]=friend
    b['A'][8:10]=bytes(pp)
    b={k:bytes(v) for k,v in b.items()}
    return pack_record(raw[:32],b,tail) if world==GG else raw[:32]+b''.join(b[k] for k in 'GAEM')+tail
def values(raw,world):
    b=mon(raw,world);g,a=b['G'],b['A'];k=kind(raw,world);level=raw[84]
    held=u16(g,2);xp=u32(g,4);pp=tuple(a[8:10])
    require(held==0 or (origin(k)==RR and held==HELD[world]),'unreviewed held item')
    require(level in (5,6) and GROWTH[world][level]<=xp<GROWTH[world][level+1],'unreviewed level/XP')
    require(u16(raw,86)<=u16(raw,88) and u16(raw,88)>0 and raw[85]==255 and not u32(raw,80),'unreviewed HP/status/mail')
    require(level==5 or (origin(k)==RR and struct.unpack('<6H',raw[88:100])==(22,10,10,13,13,13)),'unreviewed level-six stat calculation')
    require(pp[0]<=35 and pp[1]<=(40 if origin(k)==GG else 30),'PP overflow')
    return dict(held=bool(held),xp=xp,friend=g[9],pp=pp,tail=raw[80:])
def immutable(raw,anchor,world):
    # Mask only explicitly supported progression and native unused move PP
    # (R68 native story heal writes phantom PP). No ID, metadata, EV/IV,
    # move ID, ability, nickname or met-location edits are accepted.
    a,b=mon(raw,world),mon(anchor,world)
    require(raw[:28]==anchor[:28] and raw[30:32]==anchor[30:32] and (world==GG or raw[28:30]==anchor[28:30]),'native header/provenance drift')
    require(a['G'][:2]==b['G'][:2] and a['G'][8]==b['G'][8] and a['G'][10:]==b['G'][10:] and a['A'][:8]==b['A'][:8] and a['E']==b['E'] and a['M']==b['M'],'unreviewed native identity, move, IV/EV or metadata drift')
def initialize(ghost,rr,active=GG,generation=0):
    require(active in LAYOUT and type(generation)is int and generation>=0,'invalid initial owner')
    raw={GG:ghost,RR:rr}
    require(all(digest(raw[w])==INITIAL[w] for w in raw),'exact reviewed bootstrap saves required')
    pairs={w:records(raw[w],w) for w in raw}
    require(pairs[GG][1].keys()==pairs[RR][1].keys(),'bootstrap identity mismatch')
    entries={}
    for uid,c in pairs[GG][1].items():
        k=kind(c,GG);r=pairs[RR][1][uid]
        require(kind(r,RR)==k,'bootstrap binding mismatch')
        o=origin(k)
        entries[uid]={'kind':k,'origin':o,'canonical':pairs[o][1][uid].hex(),
                      'views':{w:pairs[w][1][uid].hex() for w in raw},
                      'anchors':{w:pairs[w][1][uid].hex() for w in raw}}
    return {'schema':SCHEMA,'active':active,'generation':generation,'entries':entries,
            'flash':{w:{'sha256':digest(raw[w]),'generation':pairs[w][0]} for w in raw}}
def mapxp(xp,level,src,dst):
    n=GROWTH[dst][level]+xp-GROWTH[src][level]
    require(GROWTH[dst][level]<=n<GROWTH[dst][level+1],'XP projection would change level')
    return n
def stage(doc,source_name,target_name,generation,source,target):
    require(doc and doc.get('schema')==SCHEMA and source_name in LAYOUT and target_name in LAYOUT and source_name!=target_name,'unsupported pair bootstrap or route')
    require(doc['active']==source_name and type(generation)is int and doc['generation']==generation,'stale canonical owner/generation')
    s,t=source_name,target_name
    sg,src,order=records(source,s);tg,dst,_=records(target,t)
    entries=doc['entries']; prior=doc['flash']
    require(set(entries)==set(src)==set(dst) and {e['kind'] for e in entries.values()}==set(BIND),'lost/new/duplicate party identity; unsupported PC/capture')
    require(tg==prior[t]['generation'] and digest(target)==prior[t]['sha256'],'dormant target changed')
    require(sg>=prior[s]['generation'] and (sg>prior[s]['generation'] or digest(source)==prior[s]['sha256']),'stale or divergent active Flash')
    updated=copy.deepcopy(doc);nextcards=[]
    for uid in order:
        e=entries[uid];k=e['kind'];o=origin(k);canon=bytes.fromhex(e['canonical']);old={w:bytes.fromhex(e['views'][w]) for w in LAYOUT}
        require(e['origin']==o and ident(canon)==uid and kind(canon,o)==k and all(ident(old[w])==uid and kind(old[w],w)==k for w in LAYOUT),'inconsistent identity ledger')
        anchors={w:bytes.fromhex(e['anchors'][w]) for w in LAYOUT}
        require(all(digest(anchors[w])==ANCHORS[k][w] for w in LAYOUT),'untrusted anchor identity')
        immutable(canon,anchors[o],o)
        for w in LAYOUT:immutable(old[w],anchors[w],w)
        require(dst[uid]==old[t],'dormant native record drift')
        immutable(src[uid],old[s],s)
        before,after,cv=values(old[s],s),values(src[uid],s),values(canon,o)
        # Canonical mutable data and active projection must agree; only the
        # explicitly grandfathered bootstrap RR Rowlet level-start differs
        # by the reviewed special one point before its first XP delta.
        expect=mapxp(before['xp'],before['tail'][4],s,o)
        allow_initial=(k.startswith(GG) and s==RR and cv['xp']==135 and before['xp']==135)
        require((cv['xp']==expect or allow_initial) and all(cv[f]==before[f] for f in ('held','friend','pp','tail')),'canonical active projection mismatch')
        require(after['xp']>=before['xp'] and after['tail'][4]>=before['tail'][4],'XP or level rollback')
        require(before['held'] or not after['held'],'unreviewed held acquisition or resurrection')
        require(after['friend']>=before['friend'],'unreviewed friendship decrease')
        level=after['tail'][4]
        if level==before['tail'][4]:
            require(after['tail'][8:]==before['tail'][8:],'same-level stat drift')
        else:
            require(k.startswith(RR) and level==6 and before['tail'][4]==5,'unreviewed level progression')
            # In these exact zero-EV Cyndaquil profiles only the observed level
            # six stat pattern is reviewed. Reject arbitrary inflated stats.
            require(struct.unpack('<6H',after['tail'][8:])==(22,10,10,13,13,13),'unreviewed level-six stat calculation')
        # Preserve canonical XP exactly across unchanged source projections,
        # including the historically verified R65 initial RR Rowlet XP.
        canonical_xp=cv['xp'] if after['xp']==before['xp'] else mapxp(after['xp'],level,s,o)
        require(canonical_xp>=cv['xp'],'canonical XP rollback')
        semantics={**after,'xp':canonical_xp}
        newcanon=make(canon,o,**semantics)
        old_target_xp=values(old[t],t)['xp']
        # The dormant projection can be older than canonical (e.g. a
        # previous completed trip). Preserve the special baseline only
        # when both records are still at that exact bootstrap state.
        xp_t=(135 if k.startswith(GG) and t==RR and canonical_xp==135 and old_target_xp==135
              else mapxp(canonical_xp,level,o,t))
        newtarget=make(dst[uid],t,**{**after,'xp':xp_t})
        # Validate both records before any candidate flash is emitted.
        values(newcanon,o);values(newtarget,t)
        updated['entries'][uid].update(canonical=newcanon.hex(),views={s:src[uid].hex(),t:newtarget.hex()})
        nextcards.append(newtarget)
    _,sections=checked_sections(target,LAYOUT[t]);off=sections[1]
    out=bytearray(target);out[off+0x38:off+0x100]=b''.join(nextcards)
    put16(out,off+0xff6,checksum(out[off:off+LAYOUT[t][1][1]]))
    pg,pr,po=records(bytes(out),t)
    require(pg==tg and po==order and list(pr.values())==nextcards,'projected native readback')
    updated.update(active=t,generation=generation+1,
                   flash={s:{'sha256':digest(source),'generation':sg},t:{'sha256':digest(out),'generation':tg}})
    return bytes(out),updated

def cli(args):
    import sys
    state,source_name,target_name,generation,source,target,out,candidate=args
    path=Path(state);doc=json.loads(path.read_text()) if path.exists() else None
    a,b=Path(source).read_bytes(),Path(target).read_bytes()
    if doc is None:
        # Bootstrap only exact paired normal saves. No automatic use for
        # arbitrary progressed checkpoints; caller explicitly initializes.
        require(int(generation)==0,'missing canonical pair ledger')
        doc=initialize(a if source_name==GG else b,b if source_name==GG else a,source_name)
    projected,updated=stage(doc,source_name,target_name,int(generation),a,b)
    durable_write(Path(out),projected)
    durable_write(Path(candidate),(json.dumps(updated,separators=(',',':'))+'\n').encode())
    print('SHARED PAIR verified generation='+str(updated['generation']),flush=True)

if __name__=='__main__':
    import sys
    try:
        if len(sys.argv)==7 and sys.argv[1]=='initialize':
            _,_,ghost,rr,active,generation,state=sys.argv
            doc=initialize(Path(ghost).read_bytes(),Path(rr).read_bytes(),active,int(generation))
            durable_write(Path(state),(json.dumps(doc,separators=(',',':'))+'\n').encode())
        else:cli(sys.argv[1:])
    except (ValueError,KeyError,TypeError,OSError,IndexError,struct.error) as e:
        print('SHARED PAIR REFUSED:',e,file=sys.stderr);sys.exit(2)
