"""Exact private stock-FR-derived foreign Ghost Rowlet native binding.

Allocates appended native species/move/ability; no native slot is repurposed.
Scrappy's reviewed Ghost immunity bypass uses native Foresight chart boundary
for live battle actions and explicit-attacker calculation, retaining all
other immunities and multipliers. No full modern Scrappy effects claimed.
"""
import struct,subprocess,tempfile
from pathlib import Path
from xgba_hns_foreign_rowlet import pages
from xgba_foreign_ghost_rowlet_pages import PREFIX,SOURCE,check,digest
from xgba_foreign_rr_battle_diagnostic import enc,literal_lz,align
from xgba_ghost_foreign_cyndaquil import references
from xgba_shared_species_store import build,load
from xgba_resource_sidecar import iter_resource_chunks
from xgba_shared_dex_icons import palette
from xgba_tardis_party import *
from xgba_tardis_mixed_fr import FR_ROM,FR_SEED
from xgba_ghost_foreign_battle import ROUTE_SAVE
from xgba_tardis_direct_ee import text

SLOT=440
MOVE_ID=355
ABILITY=78
BASE=0x08000000
FREE=0x1fc0000
STOCK='3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac'
FR_NATIVE='88749bdcf68b5b6751b999e23acfa8eb337b2566436fe4a9a0aecb7d7ccc73d3'
HOOK_HASH='7b9e956ff2293c0ccf6ac0d0b6fb8d75b0572dc07d083f0467466842148400a1'

def hooks(toolchain):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);asm=Path(__file__).with_name('xgba_fr_foreign_scrappy.S')
        subprocess.run([str(Path(toolchain)/'arm-none-eabi-as'),'-mthumb','-mcpu=arm7tdmi',str(asm),'-o',str(p/'a.o')],check=True)
        subprocess.run([str(Path(toolchain)/'arm-none-eabi-objcopy'),'-O','binary','-j','.text',str(p/'a.o'),str(p/'a.bin')],check=True)
        b=(p/'a.bin').read_bytes()
    check(digest(b)==HOOK_HASH,'exact reviewed Thumb hooks drift')
    return b

def bind(stock,fr,ghost,catalogue,toolchain):
    check(digest(stock)==STOCK and digest(fr)==FR_ROM and digest(ghost)==SOURCE,'exact stock/FR walk/Ghost donor required')
    p=pages(ghost);m=load(catalogue)
    for k,v in p.items():check(b''.join(iter_resource_chunks(m,k,256))==v,'shared origin catalogue drift')
    def read(k):return p[PREFIX+k]
    out=bytearray(fr+b'\xff'*(0x2000000-len(fr)));cursor=FREE
    def append(data):
        nonlocal cursor
        start=cursor;end=start+len(data)
        check(end<0x1ff0000 and out[start:end]==b'\xff'*len(data),'private native expanded tail exhausted')
        out[start:end]=data;cursor=align(end);return BASE+start
    def extend(off,w,n,record,expected,pad=b'\x00',slot=SLOT):
        check(len(record)==w and n<=slot,'native table geometry drift')
        ref=references(stock,off);check(len(ref)==expected and all(u32(fr,i)==BASE+off for i in ref),'native literal owner drift')
        existing=stock[off:off+w*n]
        check(fr[off:off+w*n]==existing,'native table modified')
        addr=append(existing+pad*(w*(slot-n))+record)
        for site in ref:put32(out,site,addr)
        return addr
    # Source origin exact stats/typing and ordinary ability selector. The
    # ability 83 is new target 78; target ability 65 is already Overgrow.
    stats=bytearray(read('base-stats.raw'))
    check(stats[:8]==bytes((45,49,49,45,65,65,12,7)) and stats[22:24]==bytes((65,83)) and read('ability.0053.name').startswith(enc('Scrappy')),'exact source species/ability drift')
    check(stock[0x24fc40+65*13:0x24fc40+66*13].startswith(enc('OVERGROW')) and stock[0x24fc40+77*13:0x24fc40+78*13].startswith(enc('AIR LOCK')),'native ability registry drift')
    stats[23]=ABILITY
    extend(0x245ee0,11,412,read('name.raw'),40,pad=b'\xff')
    extend(0x254784,28,412,bytes(stats),56)
    for kind,table,refs in (('front',0x2350ac,28),('back',0x23654c,10)):
        blob=read(kind+'.tiles');check(len(blob)==2048,'native picture geometry')
        extend(table,8,440,struct.pack('<IHH',append(literal_lz(blob)),2048,SLOT),refs)
    for kind,table,refs,tag in (('normal',0x23730c,5,SLOT),('shiny',0x2380cc,3,SLOT+500)):
        extend(table,8,440,struct.pack('<IHH',append(literal_lz(read(kind+'.palette'))),tag,0),refs)
    for table,refs in ((0x2349cc,16),(0x235e6c,8)):
        extend(table,4,440,ghost[table+4:table+8],refs)
    # Origin icon geometry/palette remapped to nearest native non-transparent
    # entries, exact original pixels retain silhouette.
    a=struct.unpack('<16H',read('icon.palette'));_,pal=palette(stock,0x3d4038,1,5);b=struct.unpack('<16H',pal)
    def rgb(v):return v&31,(v>>5)&31,(v>>10)&31
    mapping={0:0}
    for i in range(1,16):mapping[i]=min(range(1,16),key=lambda j:sum((x-y)**2 for x,y in zip(rgb(a[i]),rgb(b[j]))))
    tiles=bytes(mapping[v&15]|mapping[v>>4]<<4 for v in read('icon.tiles'))
    extend(0x3d37a0,4,440,struct.pack('<I',append(tiles)),3)
    extend(0x3d3e80,1,440,b'\x01',11)
    for at in (0x96e72,0x96f86,0x9700a,0x970a6,0x9713e,0x971d2,0x971fe,0x40fda,0xec94,0xed6c,0xf0e4,0xf1b0,0x440fe):
        check(fr[at:at+2]==bytes.fromhex('ce20'),'reviewed native species bound drift');out[at]=220
    # Current learned moves only; evolution and future acquisition are not
    # yet translated. No borrowed native species progression.
    extend(0x259754,40,412,bytes(40),5)
    extend(0x25d7b4,4,412,struct.pack('<I',append(struct.pack('<3H',(1<<9)|MOVE_ID,(1<<9)|45,0xffff))),6)
    # Startle native attack data, same native animation pointer as Tackle.
    orig=read('move.0021.raw');check(orig[:5]==bytes((0,40,7,95,35)),'native Ghost Startle drift')
    check(read('move.002d.raw')[:7]==stock[0x250c04+45*12:0x250c04+46*12][:7],'native Growl compatibility drift')
    extend(0x250c04,12,355,orig,137,slot=MOVE_ID)
    extend(0x247094,13,355,read('move.0021.name'),32,slot=MOVE_ID)
    extend(0x1c68f4,4,355,stock[0x1c68f4+33*4:0x1c68f4+34*4],1,slot=MOVE_ID)
    extend(0x4886e8,4,354,struct.pack('<I',append(text('A ghostly physical attack.$'))),2,slot=MOVE_ID-1)
    # Ability name and description distinct new native slot (no alias).
    extend(0x24fc40,13,78,enc('SCRAPPY').ljust(13,b'\0'),4,slot=ABILITY)
    extend(0x24fb08,4,78,struct.pack('<I',append(text('NORMAL and FIGHTING hit GHOST.$'))),2,slot=ABILITY)
    # All type table bytes unchanged. Only exact native checked Foresight
    # branch is expanded to the new ability predicate.
    check(fr[0x24f194:0x24f1a0]==bytes.fromhex('fefe00000700010700ffff00'),'native immunity suffix drift')
    src=append(hooks(toolchain))
    for site,off,old in ((0x1e9c8,0,'0068802189050840'),(0x1ecb8,0x28,'8021890508400028'),(0x1ef44,0x50,'0068802189050840')):
        check(fr[site:site+8]==bytes.fromhex(old),'native exact type calculation hook drift')
        out[site:site+8]=bytes.fromhex('00490847')+struct.pack('<I',src+off+1)
    # All three native battle-text move-name upper bounds originally accept
    # only 0..354. Add exactly 355 (177 + 178) rather than the generic
    # type-name label, retaining fallback above the real registry.
    for site in (0xd75fc,0xd7e96,0xd7eae):
        check(fr[site:site+6]==bytes.fromhex('b12040008142'),'native move-name bound drift')
        out[site+2:site+4]=bytes.fromhex('b230')
    check(digest(out)==CANDIDATE,'reviewed exact native candidate drift')
    return bytes(out)

def stage(ghostsave,fr):
    check(digest(ghostsave)==ROUTE_SAVE and digest(fr)==FR_NATIVE,'reviewed exact normal native checkpoints required')
    _,s=checked_sections(ghostsave,FR_LAYOUT);c=ghostsave[s[1]+0x9c:s[1]+0x100]
    pid,ot,p=unpack_record(c);g=bytearray(p['G']);a=bytearray(p['A'])
    check(u16(g,0)==1 and u32(g,4)==169 and u16(g,2)==0 and u32(p['M'],4)==0x80000000 and struct.unpack_from('<4H',a)==(33,45,0,0),'unreviewed original Rowlet')
    put16(g,0,SLOT);put16(a,0,MOVE_ID)
    native=pack_record(c[:32],{**p,'G':bytes(g),'A':bytes(a)},c[80:])
    gen,ss=checked_sections(fr,FR_LAYOUT);b=ss[1];check(u32(fr,b+0x34)==1,'ordinary stock FR party not present')
    out=bytearray(fr);old=out[b+0x38:b+0x9c];out[b+0x38:b+0x100]=native+old;put32(out,b+0x34,2)
    put16(out,b+0xff6,checksum(out[b:b+FR_LAYOUT[1][1]]))
    # Preserve native story state, do not advance the player's real save.
    checked_sections(out,FR_LAYOUT)
    check(digest(out)==STAGED,'reviewed exact staged card drift')
    return bytes(out)

CANDIDATE='7fb42227eaac9f64b4f080be0e6f5b59c3f2be75f6c40d072247a53983f6c0c7'
STAGED='2d3344c5b2bf9702b1c5d2991c3843bd84e2e6e64e50541fabd3dbea5d096b45'
ROUTE='6befceee81ac5836d9834ecdec0b3a05ea9e95a64c08d5d9a583e2c405ccc8c1'

def route_fixture(staged):
    """Separate disposable gate-only fixture, no real story advancement."""
    check(digest(staged)==STAGED,'exact private staged FR save required')
    o=bytearray(staged);_,s=checked_sections(o,FR_LAYOUT)
    check(u16(o,s[2]+0x120)==0,'reviewed native Oak gate drift')
    put16(o,s[2]+0x120,1)
    put16(o,s[2]+0xff6,checksum(o[s[2]:s[2]+FR_LAYOUT[2][1]]))
    checked_sections(o,FR_LAYOUT);check(digest(o)==ROUTE,'gate-only fixture drift')
    return bytes(o)

def control(rom,route,ability=True,fighting=False):
    """Disposable controlled combat: native Gastly versus native attack."""
    check(digest(rom)==CANDIDATE and digest(route)==ROUTE and type(ability)==type(fighting)==bool,'exact control inputs required')
    check(rom[0x3ca384:0x3ca388]==bytes.fromhex('03130000') and u32(rom,0x3ca388)==BASE+0x3c8e90 and u32(rom,0x3c8e94)==BASE+0x3c8e60,'exact native route encounter table drift')
    o=bytearray(rom)
    # Only the identical level-3 native Pidgey encounter rows of the natural
    # witness are replaced; frequencies, map, levels and battle engine stay.
    for i in (0,2,6):
        at=0x3c8e60+i*4
        check(struct.unpack_from('<BBH',rom,at)==(3,3,16),'controlled encounter row drift')
        put16(o,at+2,92) # actual native Gastly
    q=bytearray(route);_,s=checked_sections(q,FR_LAYOUT);b=s[1]
    c=route[b+0x38:b+0x9c];_,_,p=unpack_record(c);a=bytearray(p['A']);m=bytearray(p['M'])
    check(u16(p['G'],0)==SLOT and u32(m,4)==0x80000000 and struct.unpack_from('<4H',a)==(MOVE_ID,45,0,0),'exact staged diagnostic card drift')
    # Third move only is an explicit extra test move, not a learned move
    # or any real campaign card. Selector 0 gives legitimate Overgrow.
    put16(a,4,2 if fighting else 33);a[10]=25 if fighting else 35
    if not ability:put32(m,4,0)
    q[b+0x38:b+0x9c]=pack_record(c[:32],{**p,'A':bytes(a),'M':bytes(m)},c[80:])
    put16(q,b+0xff6,checksum(q[b:b+FR_LAYOUT[1][1]]));checked_sections(q,FR_LAYOUT)
    return bytes(o),bytes(q)

NATIVE_SAVE='929126e4bfca4e06a09d8bbc6046d93e1897aae932392a300da99f2d847deca8'
CONTROL_ROM='c7593606ee68c428767244039fdd0f1e2b89d529e639afd3ba534e774d2a9195'
BATTLE=0x23be4
PARTY_RAM=0x24284

def verify_control(before,after,ability,fighting):
    check(len(before)==len(after)==0x40000,'actual full native battle EWRAM required')
    def rows(x):return x[BATTLE:BATTLE+88],x[BATTLE+88:BATTLE+176]
    a,b=rows(before);c,d=rows(after)
    native_ability=ABILITY if ability else 65;move=2 if fighting else 33;pp=25 if fighting else 35
    expected=13 if fighting and ability else 11 if ability else 15
    for p,q in ((a,b),(c,d)):
        check(u16(p,0)==SLOT and p[32:35]==bytes((native_ability,12,7)) and u16(p,16)==move and u16(p,40)==19 and u16(p,46)==0,'native controlled species/ability/move/preserved HP drift')
        check(u16(q,0)==92 and q[33:35]==bytes((7,3)) and q[42]==3,'actual native Gastly Ghost/Poison opponent required')
    check(a[38]==pp and c[38]==pp-1 and u16(b,40)==15 and u16(d,40)==expected,'actual controlled native damage/PP drift')
    return dict(ability=native_ability,move=move,hp_before=15,hp_after=expected,pp_before=pp,pp_after=pp-1)

def verify_save(route,saved,cold,before,after):
    check(digest(route)==ROUTE and digest(saved)==NATIVE_SAVE,'exact private gate-only natural battle native Save required')
    check(len(before)==len(after)==len(cold)==0x40000,'actual native EWRAM required')
    for x,pp in ((before,35),(after,34)):
        a=x[BATTLE:BATTLE+88];b=x[BATTLE+88:BATTLE+176]
        check(u16(a,0)==SLOT and a[32:35]==bytes((ABILITY,12,7)) and struct.unpack_from('<4H',a,12)==(MOVE_ID,45,0,0) and a[36]==pp and u16(a,40)==19,'native original Ghost Rowlet startle/ability/HP drift')
        check(u16(b,0)==16 and b[33:35]==bytes((0,2)) and u16(b,40)==16,'actual natural Pidgey normal immunity drift')
    g,s=checked_sections(route,FR_LAYOUT);ng,ns=checked_sections(saved,FR_LAYOUT);a=s[1]+0x38;b=ns[1]+0x38
    check((g,ng)==(2,3) and u32(route,a-4)==u32(saved,b-4)==2,'ordinary native Save generation/party drift')
    old=route[a:a+100];new=saved[b:b+100];p=unpack_record(old)[2];q=unpack_record(new)[2]
    m=bytearray(p['A']);m[8]=34
    check(old[:28]==new[:28] and old[80:]==new[80:] and q=={**p,'A':bytes(m)},'native origin card delta unreviewed')
    check(route[a+100:a+600]==saved[b+100:b+600],'unrelated native party changed')
    check(cold[PARTY_RAM:PARTY_RAM+600]==saved[b:b+600],'fresh native cold Party mismatch')
    return dict(native_save_generation=ng,startle_pp=(35,34),rowlet_hp=19,pidgey_hp=16)
