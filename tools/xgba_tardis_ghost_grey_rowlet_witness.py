"""Read-only exact native Ghost Grey Rowlet witness; NEVER reinterpret raw IDs as stock FR.

This validates the actual candidate and generated natural starter save. It is
not a generic migration, writer, or route registration. No game bytes included.
"""
import argparse,struct
from hashlib import sha256
from pathlib import Path
from xgba_tardis_party import FR_LAYOUT,checked_sections,unpack_record,u16,u32
from xgba_tardis_hoenn_roster import BOX_START,BOX_END

ROM='9d1fc1b401d60913913daa031a6c05fbcf96067492073d3bd7414a39975f08f2'
SAVE='a018123339c6b914097289b30a4598a0bc833e0bc922ed9ba5926922daed2104'
RECORD='1b1cbb3bbe3162128caedbee104c2ba1119df3830164f9dfe1cdc8c7f2851050'
VAC=bytes(85)+b'\xff'+bytes(14)

def require(ok,msg):
    if not ok:raise ValueError(msg)

def read(rom,raw):
    require(sha256(rom).hexdigest()==ROM and len(rom)==33554432,'Exact Ghost candidate required')
    require(sha256(raw).hexdigest()==SAVE and len(raw)==131072,'Exact natural Ghost starter seed required')
    g,s=checked_sections(raw,FR_LAYOUT);b=s[1];z=s[0]
    require(g==2 and struct.unpack_from('<hhbb',raw,b)==(8,5,4,3) and u32(raw,b+0x34)==1,'Ghost native Save geometry')
    m=raw[b+0x38:b+0x38+100]
    require(sha256(m).hexdigest()==RECORD and all(raw[b+0x38+i*100:b+0x38+(i+1)*100]==VAC for i in range(1,6)),'Ghost native owned party mismatch')
    pid,ot,parts=unpack_record(m)
    # Native species 1 is Ghost-type Rowlet, NOT FireRed species 1 Bulbasaur.
    name=rom[0x245ee0+11:0x245ee0+22].split(b'\xff',1)[0]
    require(u16(parts['G'],0)==1 and name==m[8:18].split(b'\xff',1)[0] and name==bytes.fromhex('cce3ebe0d9e8'),'Ghost species identity mismatch')
    require(ot==u32(raw,z+10) and not u16(parts['G'],2),'Ghost native ownership or held item mismatch')
    storage=b''.join(raw[s[i]:s[i]+FR_LAYOUT[i][1]] for i in range(5,14))
    require(len(storage)==33744 and storage[0]<14 and not any(storage[BOX_START:BOX_END]),'Ghost native PC unexpectedly occupied')
    return {'semantic':'ghost-grey:rowlet','native_species':1,'pid':pid,'ot':ot,'level':m[84],
            'moves':struct.unpack_from('<4H',parts['A']),'pp':tuple(parts['A'][8:]),
            'stats':struct.unpack_from('<7H',m,86),'record_sha256':RECORD}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);p.add_argument('save',type=Path);a=p.parse_args()
    print(read(a.rom.read_bytes(),a.save.read_bytes()))
