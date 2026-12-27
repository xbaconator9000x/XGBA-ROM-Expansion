"""Derive the exact disposable R111 origin-only native handoff test inputs."""
import argparse
from pathlib import Path
from zipfile import ZipFile
from xgba_ghost_shared_pc_numeric import build
from xgba_shared_pc_ledger import Binding,Revision,View,Owned,Position,uid,digest,read,rewrite
from xgba_ghost_shared_pc_request import PROFILE,ORIGIN_CART
from xgba_tardis_party import unpack_record

def prepare(original, archive, out):
    raw=original.read_bytes()
    with ZipFile(archive) as z: old=z.read('ghost-withdrawn-normal.sav')
    if digest(old)!='7cfffa5ef5e38d2ecae63263587e848fa1378bfdbaa19abf7034f0913b006152':
        raise ValueError('wrong exact prior R76 receipt')
    cart=build(raw)
    if digest(cart)!=ORIGIN_CART:raise ValueError('wrong origin selector')
    s=read(PROFILE,raw,old);q,row=s.party
    if s.boxed or unpack_record(row)[2]['G'][:2]!=b'\1\0' or unpack_record(q)[2]['G'][:2]!=b'\xb9\1':
        raise ValueError('fixture ownership or native layout drift')
    b=Binding(uid(row),'ghost-grey','ghost-grey.1.0.5.species.0001',(Revision(0,row,(View('ghost-grey',(row,),row[:80]),)),))
    seed=rewrite(s,(Owned(b.identity,0,Position('party',0)),),(b,))
    if digest(seed)!='43259cf1c1ebc6a08576f91c4ebacbab5abb4906876896562b50c9bb19046a57':
        raise ValueError('wrong diagnostic origin-only Flash')
    out.mkdir(mode=0o700,exist_ok=False)
    for name,value in [('origin-selector.private.gba',cart),('origin-seed.private.sav',seed)]:
        with (out/name).open('xb') as f:f.write(value)
        print(name,digest(value))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('original',type=Path);p.add_argument('archive',type=Path);p.add_argument('private_out',type=Path)
    a=p.parse_args();prepare(a.original,a.archive,a.private_out)
