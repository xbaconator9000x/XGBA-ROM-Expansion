"""Bounded Unbound 2.1.1.1 TARDIS escape gate, based on native script.
No story flags are set or changed by this installer or runtime menu. On the
native first escape, both original branches set FLAG 0x08F9 and plot var 0x5011
=9. The normal branch warps to group3/map66 (Frozen Heights). Shadow Base object
uses that native visibility flag; both route scripts independently check it.
Before escape Frozen Heights is naturally unreachable by the ordinary route;
its interaction additionally refuses if a diagnostic/modified save goes there.
"""
from hashlib import sha256
from pathlib import Path
import argparse,struct
from xgba_tardis_direct_ee import Script,text
BASE=0x08000000; FLAG=0x08F9; FREE=0x1ffb000
PINS={'b5abdfe1f2ee9c98a4793eca9a8fc54ee9f3905fd3481e6d828e3a3e46a36faa','5c9fe88815b8b7b4c79a199257bfb1d6b53c6dff4f2e9b360b0fe633915834c2'}
SITES=((0x731b24,14,False),(0x7738e4,18,True))
def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def require(x,msg):
    if not x:raise ValueError(msg)
def escape_checkpoint(raw,*,require_door=True):
    """Read checked native Flash without setting/clearing any story flag.
    The original 0x08F9 bit lives at SB1 logical offset 0xFFF, section2:0xF.
    """
    from xgba_tardis_unbound_bag_witness import banks
    gen,sections=banks(raw)
    escaped=bool(raw[sections[2]+0xf]&2)
    x,y,group,mapid=struct.unpack_from('<hhBB',raw,sections[1])
    want=(3,66,25,11) if escaped else (4,10,3,3)
    if require_door:
        require((group,mapid)==want[:2] and abs(x-want[2])+abs(y-want[3])==1,
            'Save by the active Unbound phonebox before travelling; escape state determines town or base')
    return escaped,(group,mapid,x,y),gen

def build(rom):
    require(sha256(rom).hexdigest() in PINS,'Exact reviewed prepared Unbound required')
    # Native dialogue immediately preceding both escape writes describes the
    # successful warehouse escape; normal branch warps directly to hometown.
    require(rom[0x1e91142:0x1e91164]==bytes.fromhex('2a1d092a2c0929f90816115009003903420600000000270229f90816115009006b02'),'Native escape script differs')
    require(rom.find(bytes.fromhex('2af908'))<0,'Native escape clearflag was found; review required')
    out=bytearray(rom);pack=bytearray();changed=set()
    for header,local_id,after in SITES:
        event=u32(rom,header+4)-BASE;obj=u32(rom,event+4)-BASE+24*(rom[event]-1)
        require(rom[obj:obj+2]==bytes((local_id,234)) and rom[obj+20:obj+22]==bytes(2),'Native phonebox template drift')
        menu=u32(rom,obj+16)
        s=Script(BASE+FREE+len(pack));s.emit(0x2b);s.half(FLAG)
        # In native script comparison result, checkflag true=1; false=0.
        s.emit(6,int(after));s.pointer(menu)
        s.emit(2)
        struct.pack_into('<I',out,obj+16,s.addr);changed.update(range(obj+16,obj+20))
        if not after:
            struct.pack_into('<H',out,obj+20,FLAG);changed.update(range(obj+20,obj+22))
        pack.extend(s.done())
    require(rom[FREE:FREE+len(pack)]==b'\xff'*len(pack),'Reserved tail span occupied')
    out[FREE:FREE+len(pack)]=pack;changed.update(range(FREE,FREE+len(pack)))
    require(all(a==b or i in changed for i,(a,b) in enumerate(zip(rom,out))),'Unexpected ROM change')
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args();b=build(a.input.read_bytes())
    with a.output.open('xb') as f:f.write(b)
    print(sha256(b).hexdigest())
