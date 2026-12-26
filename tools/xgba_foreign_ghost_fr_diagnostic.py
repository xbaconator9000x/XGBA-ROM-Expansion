"""Private volatile-stock-FR foreign Rowlet diagnostic, deliberately nonproduction.

No cartridge source modifications on disk. Runtime test copy only, never import
its save into a canonical campaign. Source ability Scrappy is NOT implemented.
"""
import argparse,struct
from pathlib import Path
from xgba_foreign_ghost_rowlet_pages import TARGETS,PREFIX,digest,check
from xgba_resource_sidecar import load_manifest,iter_resource_chunks
from xgba_tardis_ghost_grey_rowlet_witness import SAVE,RECORD
from xgba_tardis_party import checked_sections,FR_LAYOUT,pack_record,unpack_record,put16,checksum
from xgba_expansion_trainer_pages import private_create

SLOT=252; MOVE=355; BASE=0x08000000; FREE=0xff0000
FR_SAVE='4cdb8445ca1fed5639f5d7ad65795c5fff1867b5d69d35747f4e7a5b5e9fe116'
def align(n):return (n+3)&~3
def literal_lz(page):
    b=bytearray((16,*len(page).to_bytes(3,'little')))
    for i in range(0,len(page),8):b.append(0);b.extend(page[i:i+8])
    return bytes(b)

def project(rom,manifest,*,shared=False):
    check(digest(rom)==TARGETS['firered-stock'],'wrong exact native FR target')
    if shared:
        from xgba_shared_species_store import load
        m=load(manifest)
    else:m=load_manifest(manifest,dict(id='firered-stock',sha256=TARGETS['firered-stock']))
    def read(k):return b''.join(iter_resource_chunks(m,PREFIX+k,256))
    out=bytearray(rom);cursor=FREE
    check(all(x==255 for x in rom[FREE:]),'diagnostic reserved cartridge tail occupied')
    def append(b):
        nonlocal cursor
        start=cursor;end=start+len(b);check(end<=len(out),'diagnostic space exhausted')
        out[start:end]=b;cursor=align(end);return BASE+start
    def table(old,length,new):
        start=BASE+old;ptr=append(rom[old:old+length]+new)
        needle=struct.pack('<I',start)
        refs=[i for i in range(0,0x160000,4) if rom[i:i+4]==needle]
        check(refs,'no verified native table callers')
        for at in refs:struct.pack_into('<I',out,at,ptr)
        return refs
    # Only old-Unown unused placeholder (not a native selectable species).
    at=0x245ee0+SLOT*11
    check(rom[at:at+11]==bytes.fromhex('acff000000000000000000'),'slot occupied')
    out[at:at+11]=read('name.raw')
    at=0x254784+SLOT*28
    stats=bytearray(read('base-stats.raw'))
    # No fake Scrappy. This target cannot execute that ability; neutralize both
    # only for a disposable diagnostic which cannot be returned to source.
    stats[22:24]=b'\0\0';out[at:at+28]=stats
    for k,table_addr in [('front.tiles',0x2350ac),('back.tiles',0x23654c),
                         ('normal.palette',0x23730c),('shiny.palette',0x2380cc)]:
        p=append(literal_lz(read(k)));struct.pack_into('<I',out,table_addr+SLOT*8,p)
    # Dedicated new ID, never change existing Tackle or enemy/native moves.
    refs=table(0x250c04,355*12,read('move.0021.raw'));check(0x1cc in refs,'move ABI drift')
    refs=table(0x247094,355*13,read('move.0021.name'));check(0x148 in refs,'move name ABI drift')
    # Startle uses original Tackle visual animation only; effect/type/power/PP
    # arise from the distinct source-provided move record.
    refs=table(0x1c68f4,355*4,rom[0x1c68f4+33*4:0x1c68f4+34*4]);check(refs==[0x725d0],'animation ABI drift')
    desc=append(b'\xcd\xd5\xe6\xe8\xe0\xd9\xff') # Diagnostic description label.
    refs=table(0x4886e8,354*4,struct.pack('<I',desc));check(refs==[0xe5440,0x137bc8],'description ABI drift')
    return bytes(out)

def diagnostic_save(ghost,fr):
    check(digest(ghost)==SAVE and digest(fr)==FR_SAVE,'wrong source seed inputs')
    _,s=checked_sections(ghost,FR_LAYOUT);raw=ghost[s[1]+0x38:s[1]+0x9c]
    check(digest(raw)==RECORD,'source identity drift')
    _,_,parts=unpack_record(raw)
    g=bytearray(parts['G']);a=bytearray(parts['A']);misc=bytearray(parts['M'])
    put16(g,0,SLOT);put16(a,0,MOVE)
    card=pack_record(raw[:32],dict(G=bytes(g),A=bytes(a),E=parts['E'],M=bytes(misc)),raw[80:])
    _,s=checked_sections(fr,FR_LAYOUT);b=s[1]
    check(fr[b+0x34:b+0x38]==bytes(4),'destination party occupied')
    out=bytearray(fr);out[b+0x34]=1;out[b+0x38:b+0x9c]=card
    flag=0xee0+0x828//8;sid=1+flag//3968;out[s[sid]+flag%3968]|=1<<(0x828%8)
    for i in {1,sid}:put16(out,s[i]+0xff6,checksum(out[s[i]:s[i]+FR_LAYOUT[i][1]]))
    checked_sections(out,FR_LAYOUT)
    return bytes(out)
def battle_fixture(summary):
    """Diagnostic-only skip of Oak's Pallet gate; no native story completion claim."""
    check(digest(summary)=='15a40c97a8743552fe85f29eb5130bd3809bd0133df4c2702a87450f3a72de94','wrong diagnostic summary seed')
    out=bytearray(summary);_,s=checked_sections(summary,FR_LAYOUT)
    # VAR_MAP_SCENE_PALLET_TOWN_OAK (0x4050), native SaveBlock1 vars at 0x1080.
    sid=2;position=s[sid]+0x120
    check(out[position:position+2]==bytes(2),'Pallet gate already set')
    put16(out,position,1)
    put16(out,s[sid]+0xff6,checksum(out[s[sid]:s[sid]+FR_LAYOUT[sid][1]]))
    checked_sections(out,FR_LAYOUT)
    check(digest(out)=='1fcff18bf1326c2dd50b8ffe195e124ce21105240e70bbc64e3ed1ff960a1447','battle fixture drift')
    return bytes(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('fr','manifest','ghost_save','fr_save','out_rom','out_save'):p.add_argument(name,type=Path)
    p.add_argument('--battle-diagnostic',action='store_true')
    a=p.parse_args()
    save=diagnostic_save(a.ghost_save.read_bytes(),a.fr_save.read_bytes())
    if a.battle_diagnostic:save=battle_fixture(save)
    for path,data in [(a.out_rom,project(a.fr.read_bytes(),a.manifest)),(a.out_save,save)]:
        with private_create(path) as f:f.write(data)
        print(path,digest(data))
