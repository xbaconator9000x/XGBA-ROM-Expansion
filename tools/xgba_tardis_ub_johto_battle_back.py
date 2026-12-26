"""Exact local Unbound guest Gold/Kris native throwing sprites.
Same verified 5-frame native table geometry as stock FR, different original
art. Use local authorized H&S four native poses; preserve 5-step timing by
reusing genuine idle. No embedded image data or protected audio.
"""
from pathlib import Path
from hashlib import sha256
import argparse,struct
from xgba_tardis_fr_johto_avatar import HNS,require,u16,u32,ptr,BASE
from xgba_tardis_fr_johto_battle_back import SHEETS,ORDER,lz_literal
import subprocess,tempfile
UB='22e917206dd9aeb7761863e07c3942d63ddbe18d34527b60b931edb7da25de42'
FREE=0x1ffa000;TEMPLATE=0xa6dbf0;PALETTE=0xa6e514;LOADER=0x9ca188
ACTIVE=((0xb180d0,0xa6e378,0xb1a8d0),(0xb158a8,0xa6e350,0xb180a8))
ORIGINAL_ART=('523859c92b3f6eee538cdfe5cb9d6bcd7d3f6b1d4ff24a1f1bd3653e1eb6e9e9','e5a61176995efe57093d1762017e6c69d395e5ccd0d4f37a383ffe8d6f73eeff')
WRAPPER_SHA='903fd831516791279a579635d362dc1dc88b09de1305eb6c36fc3e0570ce31fb'
def request(tc):
    with tempfile.TemporaryDirectory() as tmp:
        obj=Path(tmp)/'wrapper.o';raw=Path(tmp)/'wrapper.bin'
        subprocess.run([str(tc/'arm-none-eabi-as'),'-mcpu=arm7tdmi','-mthumb','-o',str(obj),str(Path(__file__).with_suffix('.s'))],check=True)
        subprocess.run([str(tc/'arm-none-eabi-objcopy'),'-O','binary','-j','.text',str(obj),str(raw)],check=True)
        return raw.read_bytes()
def build(hns,ub,wrapper):
    require(sha256(hns).hexdigest()==HNS and sha256(ub).hexdigest()==UB,'Exact native H&S and UB guest build required')
    out=bytearray(ub);allowed=set();require(sha256(wrapper).hexdigest()==WRAPPER_SHA and ub[FREE:FREE+80+len(wrapper)]==b'\xff'*(80+len(wrapper)),'Reserved palette/wrapper space or authored wrapper drift')
    require(u32(ub,0x34774)==BASE+PALETTE and u32(ub,0x3f8a0)==BASE+TEMPLATE and ub[LOADER:LOADER+8]==bytes.fromhex('70b50d000400044b'),'Active expanded native battle anchors drift')
    for i,((source,art,pal,_,_,_),(dst,desc,oldpal)) in enumerate(zip(SHEETS,ACTIVE)):
        require(ptr(hns,source)==art and ptr(hns,source+8)==pal and u16(hns,source+4)==2048,'Native H&S source descriptor drift')
        require(ptr(ub,TEMPLATE+i*24+12)==desc,'Native active UB battle template table drift')
        require(sha256(ub[dst:dst+10240]).hexdigest()==ORIGINAL_ART[i] and all(ptr(ub,desc+j*8)==dst+j*2048 and u32(ub,desc+j*8+4)==2048 for j in range(5)),'Native UB frame geometry drift')
        pr=PALETTE+i*8;require(ptr(ub,pr)==oldpal and u32(ub,pr+4)==i and ub[oldpal:oldpal+4]==b'\x10\x20\0\0','Native UB battle palette drift')
        out[dst:dst+10240]=b''.join(hns[art+j*2048:art+(j+1)*2048] for j in ORDER);allowed.update(range(dst,dst+10240))
        enc=lz_literal(hns[pal:pal+32]);require(len(enc)==40,'Palette encoding length');at=FREE+40*i;out[at:at+40]=enc;struct.pack_into('<I',out,pr,BASE+at);allowed.update(range(at,at+40));allowed.update(range(pr,pr+4))
    # Actual active loader bypasses native character customization only for
    # default rows 0/1. Every other outfit retains original decompression and
    # the exact native customization routine.
    at=FREE+80;out[at:at+len(wrapper)]=wrapper;allowed.update(range(at,at+len(wrapper)))
    out[LOADER:LOADER+8]=bytes.fromhex('004b1847')+struct.pack('<I',BASE+at+1);allowed.update(range(LOADER,LOADER+8))
    require(all(x==y or i in allowed for i,(x,y) in enumerate(zip(ub,out))),'Unexpected ROM modification')
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('hns','ub','output','toolchain'):p.add_argument(k,type=Path)
    a=p.parse_args();b=build(a.hns.read_bytes(),a.ub.read_bytes(),request(a.toolchain))
    with a.output.open('xb') as f:f.write(b)
    print(sha256(b).hexdigest())
