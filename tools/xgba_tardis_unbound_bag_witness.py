"""Exact Unbound v2.1.1.1 read-only native Potion and freshness witness.

This is deliberately not a writer. Unbound has distinct native signature
and standalone extended storage outside ordinary bank checksum coverage.
"""
from hashlib import sha256
from dataclasses import dataclass
from pathlib import Path
import argparse,json,struct
ROM_SHA='7aa25bbf568f7cfcf6ee1cf2e9e6ff637350b3d0705c2375cabb6baa7d9739f7'
CORE_SHA='1ebfd9fe60ead75a5f949b617775a38febffd0cc13ac4f0eef14ab9cc1b6602f'
ARRANGEMENT=0xa6ba08
SECTOR_TABLE=0xa6cd88
SIGNATURE=0x01121999
LAYOUT=((0,3876),(0,4080),(4080,4080),(8160,4080),(12240,3480),*((i*4080,4080) for i in range(8)),(32640,1104))
EXT_BASE=0x0203b174
POCKETS=(('items',0x0203bb20,450),('keys',0x0203c228,75),('balls',0x0203c354,50),('machines',0x0203c41c,128),('berries',0x0203c61c,75))
TAILS=((0,0xf24,0xff0),(4,0xd98,0xff0),(13,0x450,0xff0))
def digest(b):return sha256(b).hexdigest()
def checksum(data):
    n=sum(x for x, in struct.iter_unpack('<I',data))&0xffffffff
    return ((n>>16)+(n&0xffff))&0xffff
def exact_rom(data):
    if len(data)!=32<<20 or digest(data)!=ROM_SHA:raise ValueError('Wrong exact Unbound donor')
    if tuple(struct.iter_unpack('<II',data[ARRANGEMENT:ARRANGEMENT+40]))!=tuple((a,n) for _,a,n in POCKETS):raise ValueError('Native pocket descriptor mismatch')
    if tuple(struct.iter_unpack('<HH',data[SECTOR_TABLE:SECTOR_TABLE+56]))!=LAYOUT:raise ValueError('Native bank descriptor mismatch')
def banks(raw):
    if len(raw)!=131072:raise ValueError('Unbound requires 128KiB native Flash')
    observed=[];valid=[]
    for base in (0,0xe000):
        sections={};bad=False
        for at in range(base,base+0xe000,4096):
            sid,cs,sig,g=struct.unpack_from('<HHII',raw,at+0xff4)
            if sig!=SIGNATURE or sid>=14:bad=True;continue
            observed.append(g)
            if sid in sections or checksum(raw[at:at+LAYOUT[sid][1]])!=cs:bad=True
            sections[sid]=(at,g)
        if not bad and len(sections)==14 and len({g for _,g in sections.values()})==1:
            valid.append((sections[0][1],{i:at for i,(at,_) in sections.items()}))
    if not valid or (len(valid)==2 and valid[0][0]==valid[1][0]):raise ValueError('No unique valid Unbound bank')
    g,s=max(valid,key=lambda x:x[0])
    if any(x>g for x in observed):raise ValueError('Newer corrupt bank refused')
    return g,s
@dataclass(frozen=True)
class Freshness:
    generation:int
    active:tuple
    tails:tuple
    extra:tuple
    entire:str
def capture(rom,raw):
    raw=bytes(raw);exact_rom(rom);g,s=banks(raw)
    return Freshness(g,tuple(sorted(s.items())),tuple((i,digest(raw[s[i]+a:s[i]+z])) for i,a,z in TAILS),tuple((i,digest(raw[i*4096:(i+1)*4096])) for i in (30,31)),digest(raw))
def require_fresh(rom,raw,expected):
    actual=capture(rom,raw)
    if actual!=expected:raise ValueError('Stale or changed complete Unbound native snapshot')
    return actual
def extension(raw,s):
    return b''.join(raw[s[i]+a:s[i]+z] for i,a,z in TAILS)+b''.join(raw[i*4096:i*4096+0xff0] for i in (30,31))
def potion_only_pockets(ext):
    seen=False
    for pocket,address,count in POCKETS:
        at=address-EXT_BASE;slots=ext[at:at+count*4]
        if len(slots)!=count*4:raise ValueError('Truncated native pocket')
        for i,(item,qty) in enumerate(struct.iter_unpack('<HH',slots)):
            if (item,qty)==(0,0):continue
            if (pocket,i,item,qty)!=('items',0,13,1) or seen:raise ValueError('Unreviewed native item, non-single fixture quantity, wrong pocket or duplicate')
            seen=True
    return (((('item:POTION','single-use'),1),) if seen else ())
def read(rom,raw,expected=None):
    raw=bytes(raw);f=capture(rom,raw) if expected is None else require_fresh(rom,raw,expected)
    s=dict(f.active);bag=potion_only_pockets(extension(raw,s))
    pos=struct.unpack_from('<hhbb',raw,s[1])
    return {'generation':f.generation,'position':pos,'bag':bag,'flash_sha':f.entire,'freshness':f,
        'native_write':False,'machine_mapping_verified':False,'held_scope':'unreviewed'}
def verify_acquire(rom,before,after,cold):
    a,b=read(rom,before),read(rom,after)
    if a['bag'] or b['bag']!=((('item:POTION','single-use'),1),) or b['generation']!=a['generation']+1:raise ValueError('Expected native one-Potion acquisition and new save generation')
    if after!=cold:raise ValueError('Cold native Flash changed')
    return b
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);p.add_argument('save',type=Path);a=p.parse_args()
    r=read(a.rom.read_bytes(),a.save.read_bytes());r.pop('freshness');print(json.dumps(r,indent=2))
