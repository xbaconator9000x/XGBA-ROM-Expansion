"""Private native Ghost Grey expanded-species summary proof for RR Cyndaquil.

No existing species row is replaced. Relocate the exact native prefix to a
new tail and add slot 440 after the last native graphics/Unown row. Current
level-5 record only; no full progression, battle, Dex or held-item use claim.
"""
import argparse, json, struct
from pathlib import Path
from xgba_foreign_rr_battle_diagnostic import check,digest,enc,literal_lz,align
from xgba_shared_dex_rr import extract,ORIGIN,row
from xgba_shared_dex_extract import packed
from xgba_shared_species_store import build as shared_build,load
from xgba_resource_sidecar import iter_resource_chunks
from xgba_tardis_party import pack_record,unpack_record,checked_sections,FR_LAYOUT,put16,checksum,u16,u32
from xgba_rr_resident_return import R65_SAVE,partida,RR_LAYOUT,RR_SHA,SOURCE
from xgba_expansion_trainer_pages import private_create
from xgba_tardis_direct_ee import text
BASE=0x08000000
PREFIX=ORIGIN+'.species.009b.'
CAPTURED='611a04c64c3eb44333e881dce176c8d3a0966b78add3fbce4f44918a91ea922f'
PREPARED='63776bdabd5d83af4a7789886cb39ade7b2439ac9def6b374d8ccef1fdecc313'
SLOT=440
MOVE=355
ITEM=52
FREE=0x1fc0000
def source_pages(rr):
    check(digest(rr)==RR_SHA,'unreviewed RR donor')
    allp,_=extract(rr,packed)
    p={k:v for k,v in allp.items() if k.startswith(PREFIX) or k in (ORIGIN+'.move.0021',ORIGIN+'.move.002b',ORIGIN+'.ability.0042')}
    ptr=u32(rr,0x17fe6cc+155*4)-BASE
    check(ptr==0x16e17f0 and rr[0x17fe164+155]==1,'origin icon pointer drift')
    p[PREFIX+'icon.tiles']=rr[ptr:ptr+1024]
    for key,site,table in [('front',0x11f4c,0x17f8c30),('back',0x74634,0x17b5830)]:
        check(u32(rr,site)==BASE+table,'origin coordinate table drift')
        p[PREFIX+key+'.coords']=row(rr,table,155,4)
    p[PREFIX+'icon.palette']=rr[0x3d3760:0x3d3780]
    p[ORIGIN+'.item.008b.raw']=row(rr,0x13c0000,139,44)
    p[PREFIX+'growth-profile.json']=packed(dict(origin_sha=RR_SHA,growth_native=3,level5=u32(rr,0x1155d4c+5*4),level6=u32(rr,0x1155d4c+6*4)))
    check(p[ORIGIN+'.item.008b.raw'].startswith(enc('Oran Berry')) and p[ORIGIN+'.item.008b.raw'][18:20]==bytes([1,10]),'origin berry drift')
    return p
def references(raw,off):
    k=struct.pack('<I',BASE+off);out=[];p=-1
    while (p:=raw.find(k,p+1))>=0:
        if not p%4:out.append(p)
    return out
def gray(p):
    vals=struct.unpack('<16H',p)
    out=[]
    for v in vals:
        r,g,b=v&31,v>>5&31,v>>10&31
        y=(3*r+6*g+b+5)//10
        out.append(y|(y<<5)|(y<<10))
    return struct.pack('<16H',*out)
def bind(ghost,raw,catalogue):
    check(digest(ghost)==SOURCE and digest(raw)==PREPARED,'unreviewed Ghost donor or prepared cartridge')
    m=load(catalogue)
    def read(k):return b''.join(iter_resource_chunks(m,k,256))
    definition=json.loads(read(PREFIX+'definition.json'))
    check(definition['origin']['sha256']==RR_SHA and definition['native_species_id']==155 and definition['canonical_id']==PREFIX[:-1],'origin definition drift')
    check(definition['name_raw'].startswith(enc('Cyndaquil').hex()),'origin name drift')
    out=bytearray(raw);cursor=FREE
    def append(b):
        nonlocal cursor
        start=cursor;end=start+len(b)
        check(end<0x1fd0000 and raw[start:end]==b'\xff'*len(b),'expanded slot tail occupied')
        out[start:end]=b;cursor=align(end);return BASE+start
    def extend(off,width,count,record,expected_refs,pad=b'\x00'):
        check(len(record)==width and count<=SLOT,'table geometry')
        refs=references(ghost,off)
        check(len(refs)==expected_refs and all(u32(raw,i)==BASE+off for i in refs),'table caller drift')
        existing=ghost[off:off+width*count];check(raw[off:off+width*count]==existing,'native table mutated')
        addr=append(existing+pad*(width*(SLOT-count))+record)
        for at in refs:struct.pack_into('<I',out,at,addr)
    name=bytes.fromhex(definition['name_raw'])
    stats=bytearray.fromhex(definition['base_stats_raw'])
    check(stats[22]==66 and stats[23]==0 and stats[26]==18,'unreviewed ability profile')
    # Ghost native ability name and the ordinary first-ability selector agree.
    check(ghost[0x950000+66*13:0x950000+67*13].startswith(enc('Blaze')),'native Blaze unavailable')
    stats[26:28]=bytes(2) # RR hidden ability slot has no verified FR equivalent.
    extend(0x245ee0,11,412,name,40,pad=b'\xff')
    extend(0x254784,28,412,bytes(stats),60)
    for kind,table,refs in [('front',0x2350ac,28),('back',0x23654c,10)]:
        tile=read(PREFIX+kind+'.tiles');check(len(tile)==2048,'origin pic geometry')
        extend(table,8,440,struct.pack('<IHH',append(literal_lz(tile)),2048,SLOT),refs)
    for kind,table,refs,tag in [('normal',0x23730c,5,SLOT),('shiny',0x2380cc,3,SLOT+500)]:
        pal=gray(read(PREFIX+kind+'.palette'))
        extend(table,8,440,struct.pack('<IHH',append(literal_lz(pal)),tag,0),refs)
    # Exact native coordinates from the origin's GBA pic geometry; original
    # target coordinate arrays stay byte-for-byte intact.
    extend(0x2349cc,4,440,read(PREFIX+'front.coords'),len(references(ghost,0x2349cc)))
    extend(0x235e6c,4,440,read(PREFIX+'back.coords'),len(references(ghost,0x235e6c)))
    # Origin icon silhouette, remapped to native monochrome palette entries.
    tile=read(PREFIX+'icon.tiles');pal=struct.unpack('<16H',read(PREFIX+'icon.palette'))
    dest=struct.unpack_from('<16H',ghost,0x3d3740)
    shades=[i for i,v in enumerate(dest) if i and v&31==((v>>5)&31)==((v>>10)&31)]
    mapping={0:0}
    for i in set(v for b in tile for v in (b&15,b>>4))-{0}:
        y=gray(struct.pack('<16H',*[pal[i]]*16))[0]&31
        mapping[i]=min(shades,key=lambda k:abs(y-(dest[k]&31)))
    # Prevent nonzero source pixels from becoming transparent.
    icon=bytes(mapping[b&15]|mapping[b>>4]<<4 for b in tile)
    extend(0x3d37a0,4,440,struct.pack('<I',append(icon)),3)
    extend(0x3d3e80,1,440,b'\x00',11)
    # Reviewed species upper-bound comparisons only; do not adjust Unown form arithmetic.
    for at in (0x96e72,0x96f86,0x9700a,0x970a6,0x9713e,0x971d2,0x971fe,
               0x40fda,0xec94,0xed6c,0xf0e4,0xf1b0,0x440fe):
        check(raw[at:at+2]==bytes.fromhex('ce20'),'native reviewed species bound opcode drift')
        out[at]=220
    # Native level-up and evolution data are only valid for this read-only
    # level-5 fixture. No later evolution is asserted or permitted in public.
    extend(0x259754,40,412,bytes(40),7)
    learn=struct.pack('<HHH',(1<<9)|MOVE,(1<<9)|43,0xffff)
    extend(0x25d7b4,4,412,struct.pack('<I',append(learn)),6)
    # Current Tackle is Ghost Startle, reserve reviewed zeroed native 355.
    t=json.loads(read(ORIGIN+'.move.0021'));l=json.loads(read(ORIGIN+'.move.002b'))
    check(bytes.fromhex(t['record_raw'])[:5]==bytes([0,40,0,100,35]) and bytes.fromhex(l['record_raw'])[:7]==ghost[0x900000+43*12:0x900000+43*12+7],'move effect drift')
    check(raw[0x900000+MOVE*12:0x900000+(MOVE+1)*12]==bytes(12) and raw[0x901800+MOVE*13:0x901800+(MOVE+1)*13]==bytes.fromhex('aeffffffffffffff0000000000'),'Tackle slot no longer blank')
    mov=bytearray(ghost[0x900000+33*12:0x900000+34*12]);mov[2]=0;mov[3]=100;mov[8]=0x13
    out[0x900000+MOVE*12:0x900000+(MOVE+1)*12]=mov
    out[0x901800+MOVE*13:0x901800+(MOVE+1)*13]=enc('Tackle').ljust(13,b'\x00')
    desc=append(text('A physical attack.$'))
    struct.pack_into('<I',out,0x904000+(MOVE-1)*4,desc)
    # Distinct item namespace, not Candy Corn (native 139 restores 30 HP).
    item=row(ghost,0x3db028,ITEM,44)
    check(item==row(ghost,0x3db028,0,44),'item placeholder occupied')
    ori=read(ORIGIN+'.item.008b.raw');local=bytearray(row(ghost,0x3db028,139,44))
    check(local[18:20]==bytes([1,30]) and ori[18:20]==bytes([1,10]),'held effect drift')
    local[:14]=ori[:14];put16(local,14,ITEM);local[19]=10
    struct.pack_into('<I',local,20,append(text('Restores HP when held.$')))
    local[26]=1 # ordinary item; no native berry-table indexing for ID52.
    out[0x3db028+ITEM*44:0x3db028+(ITEM+1)*44]=local
    return bytes(out)
def project(ghostsave,rrsave,ghost,cat):
    check(digest(ghost)==SOURCE,'exact Ghost donor required for XP mapping')
    m=load(cat);growth=json.loads(b''.join(iter_resource_chunks(m,PREFIX+'growth-profile.json',256)))
    check(growth==dict(origin_sha=RR_SHA,growth_native=3,level5=134,level6=179),'origin XP thresholds drift')
    xp5,xp6=struct.unpack_from('<II',ghost,0x253ae4+3*404+5*4)
    check((xp5,xp6)==(135,179),'target XP thresholds drift')
    check(digest(ghostsave)==CAPTURED and digest(rrsave)==R65_SAVE,'unreviewed exact private native seeds')
    _,gs=checked_sections(ghostsave,FR_LAYOUT);off=gs[1]
    _,cards=partida(rrsave,RR_LAYOUT)
    check(len(cards)==2 and u32(ghostsave,off+0x34)==1,'source roster drift')
    r=cards[1];check(u16(r,32)==155 and u16(r,34)==139 and not(u32(r,72)>>30) and not(u32(r,0)&1),'ordinary Blaze carrier only')
    check(struct.unpack_from('<4H',r,44)==(33,43,0,0) and r[52:56]==bytes([35,30,35,35]),'unreviewed moves/PP')
    head=bytearray(r[:32]);head[28:32]=bytes(4)
    g=bytearray(r[32:44]);put16(g,0,SLOT);put16(g,2,ITEM);g[10:12]=bytes(2)
    check(u32(g,4)==growth['level5'],'only exact level-start XP witness supported')
    struct.pack_into('<I',g,4,xp5) # native level-start equivalence; canonical remains 134.
    a=bytearray(r[44:56]);put16(a,0,MOVE);a[10:12]=bytes(2)
    misc=bytearray(r[68:80]);misc[1]=0xfe # transfer/trade marker; precise origin retained in RR canonical escrow.
    put16(misc,2,u16(misc,2)|(4<<11))
    card=pack_record(head,dict(G=bytes(g),A=bytes(a),E=r[56:68],M=bytes(misc)),r[80:])
    check(unpack_record(card)[0:2]==(u32(r,0),u32(r,4)),'projection identity')
    out=bytearray(ghostsave);out[off+0x9c:off+0x100]=card;struct.pack_into('<I',out,off+0x34,2)
    put16(out,off+0xff6,checksum(out[off:off+FR_LAYOUT[1][1]]));checked_sections(out,FR_LAYOUT)
    return bytes(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('ghost','prepared','rr','ghostsave','rrsave','catalogue','romout','saveout'):p.add_argument(n,type=Path)
    a=p.parse_args()
    if not a.catalogue.exists():shared_build(source_pages(a.rr.read_bytes()),a.catalogue)
    for path,data in [(a.romout,bind(a.ghost.read_bytes(),a.prepared.read_bytes(),a.catalogue/'manifest.json')),(a.saveout,project(a.ghostsave.read_bytes(),a.rrsave.read_bytes(),a.ghost.read_bytes(),a.catalogue/'manifest.json'))]:
        with private_create(path) as f:f.write(data)
        print(path,digest(data))
