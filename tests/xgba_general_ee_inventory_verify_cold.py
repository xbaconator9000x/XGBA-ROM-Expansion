"""Verify candidate -> actual ordinary saved Flash -> independent native cold mirror."""
from pathlib import Path
import argparse,struct
import xgba_general_ee_inventory as e
p=argparse.ArgumentParser(description=__doc__)
for key in ('rom','candidate','saved','cold'):p.add_argument(key,type=Path)
a=p.parse_args();rom=a.rom.read_bytes();raw=a.candidate.read_bytes();saved=a.saved.read_bytes();b=a.cold.read_bytes()
pre=e.read_ee(rom,raw);n=e.read_ee(rom,saved)
assert n.generation==pre.generation+1 and n.party==pre.party and n.storage==pre.storage and n.pockets==pre.pockets
assert len(b)==541184 and b[0x48000:0x68000]==saved
sb2,sb1,pc=struct.unpack_from('<III',b,0x40000+0x51d0);sb2-=0x02000000;sb1-=0x02000000;pc-=0x02000000
assert 0<=sb2<=0x40000-0xae and 0<=sb1<=0x40000-0x848 and 0<=pc<=0x40000-len(n.storage)
assert b[0x31b54]==len(n.party) and b[0x31b64:0x31b64+100*len(n.party)]==b''.join(n.party)
assert b[pc:pc+len(n.storage)]==n.storage
key=struct.unpack_from('<H',b,sb2+0xac)[0]
for name,off,count,pid in e.FIELDS:
    rows=tuple((i,q^key) for i,q in struct.iter_unpack('<HH',b[sb1+off:sb1+off+count*4]));assert rows==dict(n.pockets)[name]
print('PASS ordinary native Save and independent cold exact party/PC/pockets, generation',pre.generation,n.generation,'savedSHA',e.digest(saved),'coldSHA',e.digest(b))
