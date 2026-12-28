"""Private exact H&S origin-bound Ghost Rowlet diagnostic.

Uses a zero native species slot in this exact build, not the existing Rowlet.
Move registry is extended rather than replacing any native move. The slot is
version-specific (not a universal species ID or release-safe allocator).
"""
import struct
from pathlib import Path
from xgba_foreign_ghost_rowlet_pages import extract, SOURCE, PREFIX, check, digest, lz_page
from xgba_foreign_rr_battle_diagnostic import enc, literal_lz,align
from xgba_ghost_foreign_cyndaquil import references
from xgba_shared_dex_hns import SHA as HNS_DONOR,picture,text_at
from xgba_shared_species_store import build,load
from xgba_resource_sidecar import iter_resource_chunks
from xgba_shared_dex_icons import palette
from xgba_tardis_party import *
from xgba_tardis_mixed_hns import HNS_ROM
from xgba_ghost_foreign_battle import ROUTE_SAVE

SLOT=1524
MOVE_ID=935
FREE=0x1f20000
BASE=0x08000000
SPECIES=0x7e6acc
MOVES=0x7b61f0
HNS_ROUTE='bfe458abb9ea12a05bd264e3af4a94de8b1ff322458ac928a50c55a71ea813e1'
HNS_TOWN='9fe42346210f3e65073b30455fb7ea40e2e405beeafd3c91997bed80cf4a07df'

def pages(ghost):
    p=extract(ghost)
    ptr=u32(ghost,0x3d37a4);i=ghost[0x3d3e81]
    pp,pal=palette(ghost,0x3d4038,i,5)
    check(ptr==0x08d3018c and i==1,'native Ghost icon pointer drift')
    p[PREFIX+'icon.tiles']=ghost[ptr-BASE:ptr-BASE+1024]
    p[PREFIX+'icon.palette']=pal
    return p

def bind(hns,ghost,catalogue,*,prepared=False):
    check(type(prepared)==bool,'explicit H&S diagnostic mode required')
    check(digest(hns)==(PREPARED_ROM if prepared else HNS_ROM) and digest(ghost)==SOURCE,'exact pinned H&S walk / Ghost donors required')
    check(u32(hns,0x1bc)==BASE+SPECIES and u32(hns,0x1cc)==BASE+MOVES,'native registry pointer drift')
    m=load(catalogue);p=pages(ghost)
    for k,v in p.items():check(b''.join(iter_resource_chunks(m,k,256))==v,'shared Ghost origin page drift')
    def read(s):return p[PREFIX+s]
    row=hns[SPECIES+722*268:SPECIES+723*268]
    check(row[44:57].startswith(enc('ROWLET')) and row[:8]==bytes((68,55,55,42,50,50,13,3)),'ordinary H&S Rowlet drift')
    at=SPECIES+SLOT*268
    check(hns[at:at+268]==bytes(268),'exact private spare occupied')
    check(hns[SPECIES+1573*268+0x58:SPECIES+1573*268+0x5c]!=bytes(4),'native table egg sentinel missing')
    # The exact H&S build has a native Scrappy, normal/Grass/Ghost IDs
    # differ from Ghost Grey by 1. Verify the actual strings and native
    # representative species rather than infer numeric equivalence.
    # locate pinned unique native ability strings in the exact build and
    # ascertain the 28 byte contiguous table with the independently-known IDs.
    needle=enc('SCRAPPY')
    loc=hns.find(needle)
    candidates=[]
    while loc!=-1:
        a=loc-113*28
        if a>=0 and hns[a+65*28:a+65*28+20].startswith(enc('OVERGROW')):candidates.append(a)
        loc=hns.find(needle,loc+1)
    check(len(candidates)==1,'native H&S Scrappy/Overgrow registry ambiguous')
    check(read('ability.0053.name').startswith(enc('Scrappy')),'origin Scrappy unavailable')
    check(hns[SPECIES+1*268+6:SPECIES+1*268+8]==bytes((13,4)) and hns[SPECIES+92*268+6:SPECIES+92*268+8]==bytes((8,4)),'native Grass/Ghost IDs drift')
    out=bytearray(hns);cursor=FREE
    def append(data):
        nonlocal cursor
        start=cursor;end=start+len(data)
        check(end<FREE+0x20000 and hns[start:end]==b'\xff'*len(data),'reviewed tail occupied')
        out[start:end]=data;cursor=align(end);return BASE+start
    r=bytearray(row);src=read('base-stats.raw')
    check(src[:8]==bytes((45,49,49,45,65,65,12,7)) and src[22:24]==bytes((65,83)),'native Ghost Rowlet stats/abilities drift')
    r[:8]=src[:6]+bytes((13,8))
    # Native source catch rate, gender, egg cycles, friendship and growth.
    r[8]=src[8];r[18:22]=src[16:20]
    struct.pack_into('<3H',r,24,65,113,0)
    # No normal Rowlet evolution, teachable list or form inheritance.
    struct.pack_into('<I',r,0xa4,0)
    for off in (0x9c,0xa0,0xa8,0xac):struct.pack_into('<I',r,off,0)
    struct.pack_into('<I',r,0x98,append(struct.pack('<5H',MOVE_ID,1,45,1,0xffff)+b'\xff\xff'))
    # Native front template has two 64x64 images. Preserve exact origin
    # image twice to fit its native frame geometry (no new artwork).
    for off,key,size in ((0x58,'front.tiles',4096),(0x5c,'back.tiles',2048)):
        raw=read(key);check(len(raw)==2048 and picture(hns,u32(row,off))[1]==size,'picture geometry drift')
        struct.pack_into('<I',r,off,append(literal_lz(raw*(size//2048))))
    for off,key in ((0x60,'normal.palette'),(0x64,'shiny.palette')):
        struct.pack_into('<I',r,off,append(read(key)))
    # Preserve origin icon silhouette; nearest native palette colours by
    # squared BGR555 distance, transparent index only stays transparent.
    ptr,pal=palette(hns,u32(hns,0x140)-BASE,1,5)
    a=struct.unpack('<16H',read('icon.palette'));b=struct.unpack('<16H',pal)
    def rgb(v):return v&31,(v>>5)&31,(v>>10)&31
    mapping={0:0}
    for i in range(1,16):mapping[i]=min(range(1,16),key=lambda j:sum((x-y)**2 for x,y in zip(rgb(a[i]),rgb(b[j]))))
    tiles=bytes(mapping[v&15]|mapping[v>>4]<<4 for v in read('icon.tiles'))
    struct.pack_into('<I',r,0x6c,append(tiles));r[142]=(r[142]&~7)|1
    # Explicit foreign species label and no inherited native dex identity.
    r[44:57]=enc('ROWLET').ljust(13,b'\0');put16(r,60,0)
    # Same native physical attack script as Tackle, different type/accuracy.
    t=bytearray(hns[MOVES+33*68:MOVES+34*68]);growl=hns[MOVES+45*68:MOVES+46*68]
    check(text_at(hns,u32(t,0))==enc('TACKLE').hex() and text_at(hns,u32(growl,0))==enc('GROWL').hex(),'native move anchors drift')
    check(read('move.0021.name').startswith(enc('Startle')) and read('move.0021.raw')[:5]==bytes((0,40,7,95,35)),'Ghost Startle mechanics drift')
    check(read('move.002d.name').startswith(enc('Growl')) and read('move.002d.raw')[:5]==bytes((18,0,0,100,40)),'Ghost Growl mechanics drift')
    check(u16(t,8)==1 and u16(t,10)==0x1401 and u16(t,12)==228 and t[14]==35 and u16(growl,8)==15 and growl[14]==40,'native type/effect table drift')
    struct.pack_into('<I',t,0,append(enc('STARTLE')))
    struct.pack_into('<I',t,4,append(enc('A ghostly physical attack.')))
    put16(t,10,0x1408);put16(t,12,(u16(t,12)&~127)|95)
    registry=append(hns[MOVES:MOVES+MOVE_ID*68]+t)
    # Exact aligned code literal owners for field access, verified by the
    # original count; other coincidental opcode words inside the range are
    # not changed. Native registry bytes remain physically intact.
    for delta,count in ((0,373),(8,34),(20,21),(44,19),(24,7),(28,2),(46,2),(14,2)):
        refs=references(hns,MOVES+delta);check(len(refs)==count,'native move owner drift')
        for site in refs:struct.pack_into('<I',out,site,registry+delta)
    # Native checked accessors use the literal max move (934). Only
    # owners adjacent to exact native move table or diagnostic strings
    # are raised by one, retaining the upper-bound guard for 936+.
    bounds=[]
    for site in range(0x80,0x300000,4):
        if u32(hns,site)!=MOVE_ID-1:continue
        nearby=[u32(hns,k) for k in range(site-64,site+68,4)]
        if any(BASE+MOVES<=v<BASE+MOVES+68 for v in nearby) or (0x0842ca78 in nearby and 0x0842ca88 in nearby):
            bounds.append(site)
    check(len(bounds)==468 and 0x1c0810 in bounds and digest(struct.pack('<468I',*bounds))=='8ca0f8f405f830423ff535788e8c2eba6554ef5250751944f4c748552a61afb0','native bounded move owners drift')
    check(hns[0x1c07ca:0x1c07ce]==bytes.fromhex('934217d8') and u32(hns,0x1c0810)==934,'native PP accessor upper-bound opcode drift')
    for site in bounds:struct.pack_into('<I',out,site,MOVE_ID)
    out[at:at+268]=r
    check(out[SPECIES+722*268:SPECIES+723*268]==row and out[MOVES:MOVES+MOVE_ID*68]==hns[MOVES:MOVES+MOVE_ID*68],'native existing species or moves overwritten')
    check(digest(out)==(PREPARED_CANDIDATE if prepared else CANDIDATE),'reviewed private candidate drift')
    return bytes(out)

PREPARED_ROM='2943c31b8ae129bf757a1ceb416bc8f661ed0740bcee0327f8c7afa0c7210fd5'
PREPARED_CANDIDATE='69f46c26617903f8877a400289134e4a41aafe7c0829c8174f917c065af7ca71'
CANDIDATE='e11c5089c0503636da272701bdd71c70ce4c0612fa4b568223ea042582fa3152'

def stage(ghostsave,hnsraw,rom):
    check(digest(ghostsave)==ROUTE_SAVE and digest(hnsraw) in (HNS_TOWN,HNS_ROUTE),'exact ordinary Ghost/H&S native checkpoints required')
    check(digest(rom)==CANDIDATE and u16(rom,SPECIES+SLOT*268+24)==65 and u16(rom,SPECIES+SLOT*268+26)==113,'native foreign species unbound')
    gg,sec=checked_sections(ghostsave,FR_LAYOUT);p=sec[1]
    c=ghostsave[p+0x9c:p+0x100]
    pid,ot,blocks=unpack_record(c);g,a,e,m=(blocks[x] for x in 'GAEM')
    check(u16(g,0)==1 and u16(g,2)==0 and u32(g,4)==169 and u32(m,4)==0x80000000 and u32(m,8)==0,'unreviewed actual original Scrappy Rowlet')
    check(struct.unpack_from('<2I',rom,0x8b857c+5*4)==(135,179),'native H&S medium-slow growth interval drift')
    check(struct.unpack_from('<4H',a)==(33,45,0,0) and a[8:10]==bytes((35,40)) and c[84]==5,'unreviewed original Ghost move or level')
    q=bytearray(g);put16(q,0,SLOT|(13<<11));put16(q,10,1)
    aa=bytearray(a);put16(aa,0,MOVE_ID);aa[10:12]=bytes(2)
    mm=bytearray(m);mm[1]=0xd7;put16(mm,2,u16(mm,2)&~0x7800);put32(mm,4,u32(mm,4)&0x3fffffff);put32(mm,8,1<<29)
    header=bytearray(c[:32]);header[15:18]=b'\xff'*3;put16(header,30,u16(c,88)-u16(c,86))
    native=pack_record(header,{'G':bytes(q),'A':bytes(aa),'E':e,'M':bytes(mm)},c[80:])
    gen,hs=checked_sections(hnsraw,EXPECTED_TABLE);b=hs[1]
    check(u32(hnsraw,b+HNS_PARTY_COUNT)==1,'actual one-native-H&S-member required')
    out=bytearray(hnsraw);old=out[b+HNS_PARTY:b+HNS_PARTY+100];out[b+HNS_PARTY:b+HNS_PARTY+200]=native+old;put32(out,b+HNS_PARTY_COUNT,2)
    put16(out,b+0xff6,checksum(out[b:b+EXPECTED_TABLE[1][1]]));checked_sections(out,EXPECTED_TABLE)
    return bytes(out)

BATTLE=0x420
OPPONENT=0x4a8
PARTY_RAM=0x12714
NATIVE_SAVE='6cce6ef63cdbece526bb2daf2ec06acf58d99b6f4888c8681233d6e1d7a9c9f6'

def verify_battle(before,turn,growl):
    check(all(len(x)==0x40000 for x in (before,turn,growl)),'full native battle RAM needed')
    for x,pp,hp in ((before,bytes((35,40,0,0)),19),(turn,bytes((34,40,0,0)),13),(growl,bytes((34,39,0,0)),13)):
        a=x[BATTLE:BATTLE+136];b=x[OPPONENT:OPPONENT+136]
        check(u16(a,0)==SLOT and struct.unpack_from('<4H',a,12)==(MOVE_ID,45,0,0)
              and u16(a,32)==113 and a[34:36]==bytes((13,8)) and a[37:41]==pp and u16(a,42)==hp
              and u16(a,46)==19 and u16(a,48)==0,'native foreign move, Scrappy, type, PP, HP or held drift')
        check(u16(b,0)==16 and b[34:36]==bytes((1,3)) and u16(b,42)==16,'actual native Pidgey Normal/Flying immunity drift')
    # Actual separate Growl trial lowers opponent Attack stage 6->5;
    # this branch was not used as the ordinary native post-flee Save.
    check(before[OPPONENT+25]==turn[OPPONENT+25]==6 and growl[OPPONENT+25]==5,'native Growl Attack stage drift')
    return dict(native_species=SLOT,native_move=MOVE_ID,ability=113,startle_pp=(35,34),
                pidgey_hp=(16,16),rowlet_hp=(19,13),growl_pp=(40,39),growl_opponent_attack_stage=(6,5))

def verify_save(staged,saved,cold,before,turn,growl):
    receipt=verify_battle(before,turn,growl)
    check(digest(staged)=='488caf297fd8a819e3fc9bfd0fe37c49c7b9e87aa9db156bf35da05642459565' and digest(saved)==NATIVE_SAVE,'exact private native route Save required')
    g,s=checked_sections(staged,EXPECTED_TABLE);ng,ns=checked_sections(saved,EXPECTED_TABLE)
    a=s[1]+HNS_PARTY;b=ns[1]+HNS_PARTY
    check((g,ng)==(5,6) and u32(staged,a-4)==u32(saved,b-4)==2,'native Save generation/party count drift')
    old=staged[a:a+100];new=saved[b:b+100]
    x=unpack_record(old)[2];y=unpack_record(new)[2]
    m=bytearray(x['A']);m[8]=34
    check(y=={**x,'A':bytes(m)} and old[:28]==new[:28] and old[80:86]==new[80:86] and new[88:]==old[88:] and u16(new,86)==13 and u16(new,30)==6,'native card delta outside reviewed PP and battle HP')
    check(saved[b+100:b+600]==staged[a+100:a+600],'unrelated H&S native party changed')
    check(len(cold)==0x40000 and cold[PARTY_RAM:PARTY_RAM+600]==saved[b:b+600],'cold native party readback drift')
    return {**receipt,'native_save_generation':ng}
