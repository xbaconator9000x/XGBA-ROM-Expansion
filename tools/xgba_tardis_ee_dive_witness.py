"""Diagnostic local Hoenn HM seed only, never claimed natively acquired.
Original exact native EE arrival stays read-only."""
from pathlib import Path
import argparse
from xgba_tardis_shared_transition import *
from xgba_tardis_hoenn_party import write_pocket,check_changes,check_crc
from xgba_tardis_shared_potion import durable_write
EXPECTED='94f5570f050e7a4dddacfcf95e30960e9d0f5b72dd7aa5feec62c6d53d243749'
def seed(raw):
    if digest(raw)!=EXPECTED:raise ValueError('Unreviewed native Hoenn arrival')
    blank(raw,'ee');g,s,rows=native(raw,'ee')
    if rows or g!=1:raise ValueError('Expected native blank arrival')
    out=bytearray(raw);allow=write_pocket(out,s,EE_TM,((689,1),));check_crc(out,s,EE_LAYOUT,[1]);check_changes(raw,out,allow,s,[1])
    if native(out,'ee')[2]!=(('machines',689,1),):raise ValueError('Local Dive seed failed')
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();r=seed(a.source.read_bytes());durable_write(a.output,r);print(digest(r))
