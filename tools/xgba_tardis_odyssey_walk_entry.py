"""Exact native Odyssey walk-in/out TARDIS entry on reviewed private cartridge.

Reuse its existing direct seven-row native menu and generic request routine;
only the phonebox script pointer and reviewed erased tail are changed.
"""
from pathlib import Path
import argparse,struct,hashlib
from xgba_tardis_walk_entry import code,menu
PIN='0817decd6f7c8d2876643c47443edc453c1d8365f8e0e556ff0252324db0dfca'
BASE=0x08000000;FREE=0x1fff000

def sha(b):return hashlib.sha256(b).hexdigest()
def u32(b,o):return struct.unpack_from('<I',b,o)[0]
def require(ok,msg):
    if not ok:raise ValueError(msg)
def build(raw,tc):
    require(len(raw)==32<<20 and sha(raw)==PIN,'Exact reviewed local Odyssey avatar donor required')
    require(u32(raw,0x9cb58)==u32(raw,0x9cfd4)==0x09ffc250,'Odyssey native direct menu pointers changed')
    require(sha(raw[0x1ffc250:0x1ffc250+65*8])=='e27e9552c02f07fa428be8f14419b7ed84e4da78bd028cd531730674506d14fb' and raw[0x1ffc250+65*8:0x1ffc250+66*8]==bytes.fromhex('18c2ff0907000000'),'Odyssey native menu rows changed')
    require(u32(raw,0x6e754)==0x020370b8 and u32(raw,0x6e788)==0x020370d0,'Odyssey native script variables changed')
    e=u32(raw,0x3506e0)-BASE;o=u32(raw,e+4)-BASE+20*24
    require(e==0x1fdaa80 and o==0x1fdaa68 and raw[e]==21 and struct.unpack_from('<BBBBhhBB',raw,o)==(21,106,0,0,14,14,3,8) and u32(raw,o+16)==0x09ffc054,'Odyssey phonebox event changed')
    payload,native=code(tc,0x020370d0,FREE);addr=BASE+FREE+len(payload)
    payload+=menu(addr,native,5,0x09ffc001,14,15)
    require(raw[FREE:FREE+len(payload)]==b'\xff'*len(payload),'Odyssey reserved tail occupied')
    out=bytearray(raw);out[FREE:FREE+len(payload)]=payload;struct.pack_into('<I',out,o+16,addr)
    require(all(a==b or FREE<=i<FREE+len(payload) or o+16<=i<o+20 for i,(a,b) in enumerate(zip(raw,out))),'Unexpected Odyssey ROM delta')
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('rom','output','toolchain'):p.add_argument(k,type=Path)
    a=p.parse_args();out=build(a.rom.read_bytes(),a.toolchain);a.output.open('xb').write(out);print(sha(out))
