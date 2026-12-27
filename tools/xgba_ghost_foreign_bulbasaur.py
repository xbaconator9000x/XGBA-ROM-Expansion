"""Origin-native stock FireRed Bulbasaur binding to exact Ghost Grey.

Uses prior reviewed append-only Ghost ABI; never aliases native Rowlet.
Level-5 native Tackle/Growl only. No evolution/learning beyond that scope.
"""
import argparse,struct,json
from pathlib import Path
from xgba_shared_dex_extract import FR,graphics,moves,abilities,packed
from xgba_shared_dex_icons import palette,pointer_span
from xgba_ghost_foreign_cyndaquil import PREPARED, SOURCE, BASE, FREE, references,gray
from xgba_foreign_rr_battle_diagnostic import literal_lz,align,enc,check,digest
from xgba_tardis_party import *
from xgba_tardis_fr_custody import starter_id
from xgba_shared_species_store import build,load
from xgba_resource_sidecar import iter_resource_chunks

PREFIX='firered-stock.1.0.species.0001.'
SLOT=440;MOVE=355
def pages(fr):
    check(digest(fr)==FR.sha,'exact stock FR donor')
    p,provenance=graphics(fr,1)
    p['name.raw']=fr[0x245ee0+11:0x245ee0+22]
    p['stats.raw']=fr[0x254784+28:0x254784+56]
    for kind,off in [('front',0x2349cc),('back',0x235e6c)]:
        p[kind+'.coords']=fr[off+4:off+8]
    p['icon.tiles']=pointer_span(fr,u32(fr,0x3d37a0+4),1024,4)
    p['icon.palette']=palette(fr,0x3d4038,fr[0x3d3e80+1],5)[1]
    p['move.0021.raw']=fr[FR.moves+33*12:FR.moves+34*12]
    p['move.0021.name']=fr[FR.names+33*13:FR.names+34*13]
    p['move.002d.raw']=fr[FR.moves+45*12:FR.moves+46*12]
    p['move.002d.name']=fr[FR.names+45*13:FR.names+46*13]
    p['ability.0041.name']=fr[FR.abilities+65*13:FR.abilities+66*13]
    return {PREFIX+k:v for k,v in p.items()}

def bind(ghost,prepared,fr,manifest):
    check(digest(ghost)==SOURCE and digest(prepared)==PREPARED and digest(fr)==FR.sha,'exact reviewed native donors')
    p=pages(fr);m=load(manifest)
    for k,v in p.items():check(b''.join(iter_resource_chunks(m,k,256))==v,'origin sidecar page mismatch')
    def read(k):return p[PREFIX+k]
    check(read('name.raw').startswith(enc('BULBASAUR')) and read('stats.raw')[:8]==bytes((45,49,49,45,65,65,12,3)),'stock native Bulbasaur base drift')
    # Ghost Rowlet has different typing; source data must not overwrite it.
    check(ghost[0x254784+28:0x254784+36]==bytes((45,49,49,45,65,65,12,7)),'native Ghost Rowlet anchor')
    check(read('ability.0041.name').startswith(enc('OVERGROW')) and ghost[0x950000+65*13:0x950000+66*13].startswith(enc('Overgrow')),'native Overgrow mismatch')
    out=bytearray(prepared);cursor=FREE
    def append(data):
        nonlocal cursor
        start=cursor;end=start+len(data)
        check(end<0x1fd0000 and prepared[start:end]==b'\xff'*len(data),'reserved foreign tail occupied')
        out[start:end]=data;cursor=align(end);return BASE+start
    def extend(off,width,count,record,expected,pad=b'\0'):
        refs=references(ghost,off)
        check(len(record)==width and len(refs)==expected and all(u32(prepared,i)==BASE+off for i in refs),'native exact table callers drift')
        prior=ghost[off:off+width*count];check(prepared[off:off+width*count]==prior,'native table bytes drift')
        addr=append(prior+pad*(width*(SLOT-count))+record)
        for i in refs:put32(out,i,addr)
    extend(0x245ee0,11,412,read('name.raw'),40,b'\xff')
    extend(0x254784,28,412,read('stats.raw'),60)
    for kind,tab,rf in [('front',0x2350ac,28),('back',0x23654c,10)]:
        pic=read(kind+'.tiles');check(len(pic)==2048,'native pic geometry')
        extend(tab,8,440,struct.pack('<IHH',append(literal_lz(pic)),2048,SLOT),rf)
    for kind,tab,rf,tag in [('normal',0x23730c,5,SLOT),('shiny',0x2380cc,3,SLOT+500)]:
        extend(tab,8,440,struct.pack('<IHH',append(literal_lz(gray(read(kind+'.palette')))),tag,0),rf)
    for kind,tab in [('front',0x2349cc),('back',0x235e6c)]:
        extend(tab,4,440,read(kind+'.coords'),len(references(ghost,tab)))
    icon=read('icon.tiles');pal=read('icon.palette')
    dest=struct.unpack_from('<16H',ghost,0x3d3740)
    shades=[i for i,v in enumerate(dest) if i and v&31==((v>>5)&31)==((v>>10)&31)]
    mapping={0:0}
    for i,v in enumerate(struct.unpack('<16H',gray(pal))):
        if i:mapping[i]=min(shades,key=lambda k:abs((v&31)-(dest[k]&31)))
    mapped=bytes(mapping[v&15]|mapping[v>>4]<<4 for v in icon)
    extend(0x3d37a0,4,440,struct.pack('<I',append(mapped)),3)
    extend(0x3d3e80,1,440,b'\0',11)
    for at in (0x96e72,0x96f86,0x9700a,0x970a6,0x9713e,0x971d2,0x971fe,
               0x40fda,0xec94,0xed6c,0xf0e4,0xf1b0,0x440fe):
        check(prepared[at:at+2]==b'\xce\x20','native species bound drift');out[at]=220
    extend(0x259754,40,412,bytes(40),7)
    learn=struct.pack('<HHH',(1<<9)|MOVE,(1<<9)|45,0xffff)
    extend(0x25d7b4,4,412,struct.pack('<I',append(learn)),6)
    check(read('move.0021.raw')[:5]==bytes((0,35,0,95,35)) and read('move.002d.raw')[:7]==ghost[0x900000+45*12:0x900000+46*12][:7],'stock moves differ')
    check(prepared[0x900000+MOVE*12:0x900000+(MOVE+1)*12]==bytes(12) and prepared[0x901800+MOVE*13:0x901800+(MOVE+1)*13]==bytes.fromhex('aeffffffffffffff0000000000'),'Tackle slot occupied')
    out[0x900000+MOVE*12:0x900000+(MOVE+1)*12]=read('move.0021.raw')
    out[0x901800+MOVE*13:0x901800+(MOVE+1)*13]=read('move.0021.name')
    from xgba_tardis_direct_ee import text
    put32(out,0x904000+(MOVE-1)*4,append(text('A physical attack.$')))
    check(u32(fr,0x725d0)==BASE+0x1c68f4 and fr[0x1c7492:0x1c74d0]==prepared[0x1c7492:0x1c74d0],'shared native Tackle animation drift')
    check(u32(prepared,0x90336c+MOVE*4)==BASE+0x1c6f34,'reserved native animation drift')
    put32(out,0x90336c+MOVE*4,BASE+0x1c7492)
    return bytes(out)

def project(card):
    starter_id(card);p=unpack_record(card)[2]
    check(card[84] in (5,6) and p['A'][:8]==struct.pack('<4H',33,45,0,0) and 135<=u32(p['G'],4)<236,'reviewed level-5 starter only')
    g=bytearray(p['G']);a=bytearray(p['A']);put16(g,0,SLOT);put16(a,0,MOVE)
    return pack_record(card[:32],{**p,'G':g,'A':a},card[80:])

# Verified native Ghost Grey healing writes the Move(0) fallback PP value
# into empty slots. It does not grant a move. FR canonically stores zero.
# The semantic PP adapter derives the normalization from each native move ID.
GHOST_EMPTY_MOVE_PP=(0,35)
def canonical_move_pp(block):
    q=bytearray(block)
    for i,move in enumerate(struct.unpack_from('<4H',q)):
        if move==0:
            check(q[8+i] in GHOST_EMPTY_MOVE_PP,'unreviewed empty-slot PP')
            q[8+i]=0
    return q

def restore(original,card):
    old=project(original);p=unpack_record(card)[2];expected=unpack_record(old)[2]
    check(card[:28]==old[:28] and card[30:32]==old[30:32] and p['M']==expected['M'],'native origin identity changed')
    check(p['G'][:4]==expected['G'][:4] and p['G'][10:]==expected['G'][10:] and p['A'][:8]==expected['A'][:8] and p['E'][6:]==expected['E'][6:],'unreviewed native move/species metadata mutation')
    # Ghost Grey native starter-heal writes 35 PP into empty slots (move 0).
    # These are not learned moves or usable PP; preserve semantic PP only.
    # Accept only the exact verified empty-slot encodings; never mask real PP.
    normalized=canonical_move_pp(p['A'])
    g=bytearray(p['G']);a=bytearray(normalized);put16(g,0,1);put16(a,0,33)
    canon=pack_record(original[:32],{**p,'G':g,'A':a},card[80:])
    projected=pack_record(card[:32],{**p,'A':normalized},card[80:])
    check(project(canon)==projected,'native return cannot roundtrip after reviewed empty-slot normalization')
    return canon

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('ghost','prepared','fr','catalogue','output'):ap.add_argument(n,type=Path)
    a=ap.parse_args();fr=a.fr.read_bytes()
    if not a.catalogue.exists():build(pages(fr),a.catalogue)
    out=bind(a.ghost.read_bytes(),a.prepared.read_bytes(),fr,a.catalogue/'manifest.json')
    with a.output.open('xb') as f:f.write(out)
    print(digest(out))

