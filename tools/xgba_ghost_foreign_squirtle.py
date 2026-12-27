"""Additional stock FireRed Squirtle binding beside existing Bulbasaur.

Exact reviewed native profiles only. Native Ghost Grey Bubble is Water,
same effect/accuracy/PP; its normal local 30-power balance is retained
(stock FR Bubble is 20 power). No move granted: only authenticated native
level 7–9 learned Bubble and original native stats/card may enter.
"""
import argparse,struct
from pathlib import Path
from xgba_ghost_foreign_bulbasaur import *
from xgba_shared_dex_extract import graphics,FR
from xgba_shared_species_store import build,load
from xgba_resource_sidecar import iter_resource_chunks
from xgba_ghost_foreign_cyndaquil import references,gray
from xgba_foreign_rr_battle_diagnostic import literal_lz,align,enc,check,digest

BULBA_ROM='9510f535f4f892bbf31d318957d9b126bb44a587b55999e1497136b881562807'
SQUIRTLE_SLOT=442
SQUIRTLE_PREFIX='firered-stock.1.0.species.0007.'
SQUIRTLE_FREE=0x1fb0000
SQUIRTLE_LIMIT=0x1fc0000
def pages_squirtle(fr):
    check(digest(fr)==FR.sha,'exact stock FR donor')
    species=7
    p,_=graphics(fr,species)
    p['name.raw']=fr[0x245ee0+species*11:0x245ee0+(species+1)*11]
    p['stats.raw']=fr[0x254784+species*28:0x254784+(species+1)*28]
    for kind,off in [('front',0x2349cc),('back',0x235e6c)]:
        p[kind+'.coords']=fr[off+species*4:off+(species+1)*4]
    p['icon.tiles']=pointer_span(fr,u32(fr,0x3d37a0+species*4),1024,4)
    p['icon.palette']=palette(fr,0x3d4038,fr[0x3d3e80+species],5)[1]
    for move in (33,39,145):
        p[f'move.{move:04x}.raw']=fr[FR.moves+move*12:FR.moves+(move+1)*12]
        p[f'move.{move:04x}.name']=fr[FR.names+move*13:FR.names+(move+1)*13]
    p['ability.0043.name']=fr[FR.abilities+67*13:FR.abilities+68*13]
    return {SQUIRTLE_PREFIX+k:v for k,v in p.items()}

def bind_squirtle(ghost,prepared,fr,manifest):
    check(digest(ghost)==SOURCE and digest(prepared)==BULBA_ROM and digest(fr)==FR.sha,'exact reviewed donor/both-species predecessor')
    p=pages_squirtle(fr);m=load(manifest)
    for k,v in p.items():check(b''.join(iter_resource_chunks(m,k,256))==v,'origin Squirtle sidecar page mismatch')
    def read(k):return p[SQUIRTLE_PREFIX+k]
    check(read('name.raw').startswith(enc('SQUIRTLE')) and read('stats.raw')[:8]==bytes((44,48,65,43,50,64,11,11)),'stock Squirtle native stats drift')
    check(read('ability.0043.name').startswith(enc('TORRENT')) and ghost[0x950000+67*13:0x950000+68*13].startswith(enc('Torrent')),'native Torrent mismatch')
    check(read('move.0091.raw')[:7]==bytes((70,20,11,100,30,10,8)) and ghost[0x900000+145*12:0x900000+146*12][:7]==bytes((70,30,11,100,30,10,8)),'native Bubble semantics drift')
    check(read('move.0027.raw')[:9]==ghost[0x900000+39*12:0x900000+40*12][:9],'native Tail Whip drift')
    out=bytearray(prepared);cursor=SQUIRTLE_FREE
    def append(data):
        nonlocal cursor
        start=cursor;end=start+len(data)
        check(end<SQUIRTLE_LIMIT and prepared[start:end]==b'\xff'*len(data),'reserved Squirtle tail occupied')
        out[start:end]=data;cursor=align(end);return BASE+start
    def extend(off,width,record,pad=b'\0'):
        refs=references(ghost,off);ptrs={u32(prepared,i) for i in refs}
        check(len(record)==width and len(ptrs)==1,'native prior relocated table drift')
        old=ptrs.pop()-BASE
        check(0x1fc0000<=old<0x1fd0000,'prior Bulbasaur table not preserved')
        prior=prepared[old:old+width*441]
        addr=append(prior+pad*width+record)
        for i in refs:put32(out,i,addr)
    extend(0x245ee0,11,read('name.raw'),b'\xff')
    extend(0x254784,28,read('stats.raw'))
    for kind,tab in [('front',0x2350ac),('back',0x23654c)]:
        pic=read(kind+'.tiles');check(len(pic)==2048,'native pic geometry')
        extend(tab,8,struct.pack('<IHH',append(literal_lz(pic)),2048,SQUIRTLE_SLOT))
    for kind,tab,tag in [('normal',0x23730c,SQUIRTLE_SLOT),('shiny',0x2380cc,SQUIRTLE_SLOT+500)]:
        extend(tab,8,struct.pack('<IHH',append(literal_lz(gray(read(kind+'.palette')))),tag,0))
    for kind,tab in [('front',0x2349cc),('back',0x235e6c)]:
        extend(tab,4,read(kind+'.coords'))
    icon=read('icon.tiles');pal=read('icon.palette')
    dest=struct.unpack_from('<16H',ghost,0x3d3740)
    shades=[i for i,v in enumerate(dest) if i and v&31==((v>>5)&31)==((v>>10)&31)]
    mapping={0:0}
    for i,v in enumerate(struct.unpack('<16H',gray(pal))):
        if i:mapping[i]=min(shades,key=lambda k:abs((v&31)-(dest[k]&31)))
    mapped=bytes(mapping[v&15]|mapping[v>>4]<<4 for v in icon)
    extend(0x3d37a0,4,struct.pack('<I',append(mapped)))
    extend(0x3d3e80,1,b'\0')
    for at in (0x96e72,0x96f86,0x9700a,0x970a6,0x9713e,0x971d2,0x971fe,
               0x40fda,0xec94,0xed6c,0xf0e4,0xf1b0,0x440fe):
        check(prepared[at:at+2]==b'\xdc\x20','native Bulbasaur species bound drift');out[at]=221
    extend(0x259754,40,bytes(40))
    learn=struct.pack('<4H',(1<<9)|355,(4<<9)|39,(7<<9)|145,0xffff)
    extend(0x25d7b4,4,struct.pack('<I',append(learn)))
    return bytes(out)

def squirtle_id(card,who=None):
    pid,ot,p=unpack_record(card);g,a,e,m=(p[k] for k in 'GAEM')
    check(len(card)==100 and card[18:20]==b'\x02\x02' and card[27]&0xf0==0 and not u16(card,30),'native Kanto Squirtle header')
    check((u16(g,0),u16(g,2),u16(g,10),m[1],u16(m,2)&0x7fff,u32(m,4)>>30)==(7,0,0,88,5|(4<<7)|(4<<11),0),'native Kanto Squirtle provenance drift')
    check(not g[8] and not u32(m,8) and not u32(card,80) and card[85]==255 and 0<u16(card,88) and u16(card,86)<=u16(card,88),'native Squirtle unsupported state')
    check(card[84] in (7,8,9) and 236<=u32(g,4)<560,'native Squirtle not naturally level 7+')
    check(a[:8]==struct.pack('<4H',33,39,145,0) and a[8]<=35 and a[9]<=30 and 0<=a[10]<=30 and a[11]==0,'native Squirtle Bubble not learned or PP drift')
    if who is not None:check(ot==int.from_bytes(who.trainer_id,'little') and card[20:27]==who.name[:7] and u16(m,2)>>15==who.gender,'Kanto Squirtle OT mismatch')
    return pid,ot

def project_squirtle(card):
    squirtle_id(card);p=unpack_record(card)[2]
    g=bytearray(p['G']);a=bytearray(p['A']);put16(g,0,SQUIRTLE_SLOT);put16(a,0,355)
    return pack_record(card[:32],{**p,'G':g,'A':a},card[80:])

def restore_squirtle(original,card):
    old=project_squirtle(original);p=unpack_record(card)[2];expected=unpack_record(old)[2]
    check(card[:28]==old[:28] and card[30:32]==old[30:32] and p['M']==expected['M'],'Squirtle origin identity changed')
    check(p['G'][:4]==expected['G'][:4] and p['G'][10:]==expected['G'][10:] and p['A'][:8]==expected['A'][:8] and p['E'][6:]==expected['E'][6:],'unreviewed Squirtle native mutation')
    normalized=canonical_move_pp(p['A'])
    g=bytearray(p['G']);a=bytearray(normalized);put16(g,0,7);put16(a,0,33)
    canon=pack_record(original[:32],{**p,'G':g,'A':a},card[80:])
    norm=pack_record(card[:32],{**p,'A':normalized},card[80:])
    check(project_squirtle(canon)==norm,'Squirtle native roundtrip mismatch')
    return canon

def main():
    q=argparse.ArgumentParser(description=__doc__)
    for n in ('ghost','prepared','fr','catalogue','output'):q.add_argument(n,type=Path)
    a=q.parse_args();fr=a.fr.read_bytes()
    if not a.catalogue.exists():build(pages_squirtle(fr),a.catalogue)
    out=bind_squirtle(a.ghost.read_bytes(),a.prepared.read_bytes(),fr,a.catalogue/'manifest.json')
    with a.output.open('xb') as f:f.write(out)
    print(digest(out))
if __name__=='__main__':main()
