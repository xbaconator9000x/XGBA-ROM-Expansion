"""Exact local Gold/Kris native FireRed throwing graphics import.
Uses original user-owned H&S donor 4-frame native assets; no embedded pixels.
Preserves original five-frame animation timing. Fifth pose reuses genuine
Johto idle rather than inventing a missing frame. Native palette table only.
"""
from hashlib import sha256
from pathlib import Path
import argparse,struct
from xgba_tardis_fr_johto_avatar import HNS,require,u32,u16,ptr,BASE
FR='0251e560d500708d4e52a298dfbd69abc7074053799eb40be2b2f7ee7977018f'
SHEETS=((0x712434,0x71a068,0x713fc8,0xe69ebc,0x234718,0xe76ebc),
        (0x71244c,0x718068,0x713fa8,0xe6c6bc,0x234740,0xe76ee4))
TEMPLATE=0x25df5c;TABLE=0x239fa4;FREE=0xfff200
ORDER=(3,0,1,2,3)
def lz_literal(raw):
    return b'\x10'+len(raw).to_bytes(3,'little')+b''.join(b'\0'+raw[i:i+8] for i in range(0,len(raw),8))
def build(hns,fr):
    require(sha256(hns).hexdigest()==HNS and sha256(fr).hexdigest()==FR,'Exact native H&S + FR overworld avatar builds required')
    out=bytearray(fr);allowed=set();require(fr[FREE:FREE+80]==b'\xff'*80,'Palette allocation occupied')
    for i,(source,art,pal,dst,desc,oldpal) in enumerate(SHEETS):
        require(ptr(hns,source)==art and ptr(hns,source+8)==pal and u16(hns,source+4)==2048,'H&S battle frame descriptor drift')
        require(ptr(fr,TEMPLATE+i*24)==desc and ptr(fr,TABLE+i*8)==dst and u16(fr,TABLE+i*8+4)==5*2048 and u16(fr,TABLE+i*8+6)==i,'FR native 5-frame table drift')
        require(all(ptr(fr,desc+j*8)==dst+j*2048 and u32(fr,desc+j*8+4)==2048 for j in range(5)),'FR native frame descriptors drift')
        pr=TABLE+(6+i)*8;require(ptr(fr,pr)==oldpal and u32(fr,pr+4)==i and fr[oldpal:oldpal+4]==b'\x10\x20\0\0','FR battle palette table drift')
        out[dst:dst+5*2048]=b''.join(hns[art+j*2048:art+(j+1)*2048] for j in ORDER);allowed.update(range(dst,dst+5*2048))
        raw=lz_literal(hns[pal:pal+32]);require(len(raw)==40,'Palette length')
        at=FREE+40*i;out[at:at+40]=raw;struct.pack_into('<I',out,pr,BASE+at);allowed.update(range(at,at+40));allowed.update(range(pr,pr+4))
    require(all(a==b or i in allowed for i,(a,b) in enumerate(zip(out,fr))),'Unexpected ROM mutation')
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('hns','fr','output'):p.add_argument(k,type=Path)
    a=p.parse_args();b=build(a.hns.read_bytes(),a.fr.read_bytes())
    with a.output.open('xb') as f:f.write(b)
    print(sha256(b).hexdigest())
