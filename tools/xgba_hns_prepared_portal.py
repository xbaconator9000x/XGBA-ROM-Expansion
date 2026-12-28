"""Explicit native H&S prepared diagnostic portal script, no new art.

The old prepared H&S image already has its approved phonebox object.
Install the existing native walk/route protocol on the existing object at
(23,13), leaving its art, coordinates and all other objects untouched.
No D asset, no full resident handoff, no production admission.
"""
from pathlib import Path
import struct
from xgba_hns_foreign_rowlet import PREPARED_CANDIDATE
from xgba_tardis_walk_entry import BASE,FREE,code,menu,u32
from xgba_shared_pc_ledger import digest,require

PORTAL_CANDIDATE="b0df9f6e6739dc107c42821218169a7f28b0e4949e2a519a7f23750dfa131213"

def build(raw,toolchain):
    require(digest(raw)==PREPARED_CANDIDATE,'exact prepared foreign candidate required')
    events=u32(raw,0x12da6ac)-BASE;obj=u32(raw,events+4)-BASE
    require((events,obj,raw[events])==(0x11a4154,0x11a3f7c,10),'native prepared event table differs')
    row=obj+24*9
    require(raw[row]==10 and struct.unpack_from('<Hhh',raw,row+1)[0]==548 and
            struct.unpack_from('<hh',raw,row+4)==(23,13) and u32(raw,row+16)==0x0838e826,
            'native prepared phonebox object differs')
    native,symbols=code(Path(toolchain),0x0200176a,FREE)
    script=menu(BASE+FREE+len(native),symbols,7,0x0824ce5d,23,14)
    payload=native+script
    require(raw[FREE:FREE+len(payload)]==b'\xff'*len(payload),'prepared diagnostic tail occupied')
    out=bytearray(raw);struct.pack_into('<I',out,row+16,BASE+FREE+len(native))
    out[FREE:FREE+len(payload)]=payload
    require(all(a==b or row+16<=i<row+20 or FREE<=i<FREE+len(payload)
                for i,(a,b) in enumerate(zip(raw,out))),'diagnostic modified art or unrelated data')
    require(digest(out)==PORTAL_CANDIDATE,"prepared portal candidate differs")
    return bytes(out)


def verify_diagnostic_request(rom,approach,boarded,*,route,generation,source_sha,inside,consumed_once):
    """Bind the real one-use native guest request to the exact prepared
    diagnostic approach and frozen source; not third-world owner admission.
    No target cartridge is mounted in this witness, no native travel writes.
    """
    from xgba_tardis_hns_bag import require_field,RAM,IWRAM,FLASH
    from xgba_tardis_party import checked_sections,EXPECTED_TABLE
    require(digest(rom)==PORTAL_CANDIDATE and source_sha==PORTAL_CANDIDATE
            and route==3 and generation==1 and inside is True and consumed_once is True,
            'reviewed native diagnostic route receipt differs')
    require_field(approach);require_field(boarded)
    flash=approach[RAM+IWRAM:RAM+IWRAM+FLASH]
    require(digest(flash)=='a64d6810fbd647698a38a2b0b0242fb5aba53950ee089f95958fa77348821fd0'
            and boarded[RAM+IWRAM:RAM+IWRAM+FLASH]==flash,
            'prepared H&S native diagnostic source Flash changed')
    _,sec=checked_sections(flash,EXPECTED_TABLE)
    require(struct.unpack_from('<hhBB',flash,sec[1]+4)==(20,12,0,0),'source diagnostic seed map differs')
    for snap,y in ((approach,14),(boarded,13)):
        sb1=struct.unpack_from('<I',snap,RAM+0x41d8)[0]-0x02000000
        require(0<=sb1<=RAM-0x3d00 and sb1%4==0 and struct.unpack_from('<hhBB',snap,sb1+4)==(23,y,0,0)
                and snap[sb1+0x238]==snap[0x342a4]==0,'native prepared phonebox position/count differs')
        require(struct.unpack_from('<I',snap,0x1d10)[0]==0x091a4154,'native New Bark object events differ')
        objects=[snap[0x17f4+i*36:0x17f4+(i+1)*36] for i in range(16)]
        found=[o for o in objects if o[0]&1 and o[8]==10 and struct.unpack_from('<H',o,4)[0]==548]
        require(len(found)==1 and struct.unpack_from('<hh',found[0],16)==(30,20),'native prepared phonebox object differs')
    require(struct.unpack_from('<HH',approach,0x1780)==(0,0) and
            struct.unpack_from('<HH',boarded,0x1780)==(14,3),'native route scratch or previous position differs')
    return {'source':7,'target':route,'generation':generation,'source_sha':source_sha,
            'native_flash_sha':digest(flash),'frozen_source_sha':digest(boarded)}
