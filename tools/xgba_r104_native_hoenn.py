"""Actual native combined EE cold, gamepad and save witness (no audio)."""
import sys,struct,json
from pathlib import Path
from xgba_rr_held_xp_battle import NativeSession
from xgba_r102_native_matchup import CORE,digest
from xgba_ee_foreign_rowlet_stage import verify
from xgba_tardis_party import unpack_record,u16,u32
ROM='0cfcb55bd5783dd6b07bc4ef736d947e5e95fde2a0e59c1800e6d6886ee9f257'
WALK_ROM='5dff3c78f16bb2784029fb7f623592f343f24b38197bc0b8998b77b4ef1143c3'
FINAL='b9f8783fe78d3df3d9b0aec696088b1145c5f4660ecc25f8805ddc06961e8aca'
ELF='b69f893649e08a6e40a7e00060645a6ff341ad8318639966e2083ff1c490f905'
SEED='1f0cddffff711b53377c0fbdcd48210de2a5137b2d67e506922706a6c4eedfac'
COLD='2e601b12283060711b0438b9bea5b92ee52bc7c05a99e8bc44d2a1c06452852e'
def state(s):
    b=struct.unpack('<I',s.ram(0x030051d4,4))[0]; z=struct.unpack('<I',s.ram(0x030051d0,4))[0]
    n=s.ram(0x02031b54,1)[0]
    party=[]
    for i in range(n):
        r=s.ram(0x02031b64+i*100,100)
        try:
            pid,ot,blocks=unpack_record(r)
            party.append(dict(pid=pid,ot=ot,species=u16(blocks['G'],0)&2047,xp=u32(blocks['G'],4)&0x1fffffff,level=r[84],moves=list(struct.unpack('<4H',blocks['A'][:8])),hp=u16(r,86),maxhp=u16(r,88),card=digest(r)))
        except ValueError:party.append({'invalid-card':True})
    key=struct.unpack('<H',s.ram(z+0xac,2))[0]
    balls=[(i,q^key) for i,q in struct.iter_unpack('<HH',s.ram(b+0x650,64)) if i]
    return dict(xy_map=list(struct.unpack('<hhBB',s.ram(b,6))),trainer=s.ram(z,14).hex(),count=n,party=party,balls=balls,callbacks=list(struct.unpack('<II',s.ram(0x030066d0,8))),flash=digest(s.flash()))
def main():
    _,core,rom,elf,save=sys.argv
    assert digest(Path(core).read_bytes())==CORE
    r=Path(rom).read_bytes();f=Path(save).read_bytes()
    assert digest(r) in (ROM,WALK_ROM) and digest(Path(elf).read_bytes())==ELF and verify(r,Path(elf))==digest(r)
    assert (digest(r)==ROM and digest(f) in (SEED,COLD)) or (digest(r)==WALK_ROM and digest(f)==FINAL)
    s=NativeSession(core,r,f)
    try:
        s.drive('-1000 s1 -100 a1 -150 a1 -150 a1 -600')
        print(json.dumps(state(s)),flush=True)
        for l in sys.stdin:
            cmd,*a=l.split()
            if cmd=='drive':s.drive(' '.join(a));print(json.dumps(state(s)),flush=True)
            elif cmd=='shot':s.shot(a[0])
            elif cmd=='flash':Path(a[0]).write_bytes(s.flash())
            elif cmd=='state':print(json.dumps(state(s)),flush=True)
            elif cmd=='quit':break
    finally:s.close()
if __name__=='__main__':main()
