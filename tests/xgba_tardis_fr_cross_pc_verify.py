"""Verify the actual Kanto native PC withdrawal of the H&S deposited starter."""
from pathlib import Path
import argparse
from xgba_tardis_shared_transition import *
from xgba_tardis_fr_custody import hns_project
p=argparse.ArgumentParser()
for k in ('hns_departure','fr_arrival','fr_departure','hns_deposited','fr_withdrawn'):p.add_argument(k,type=Path)
a=p.parse_args();files=tuple(getattr(a,x) for x in vars(a));raw=tuple(x.read_bytes() for x in files)
h,f,n,dep,w=raw
_,doc=stage(None,'heart-soul','firered',1,h,f);_,doc=stage(doc,'firered','heart-soul',2,n,h)
q,doc=stage(doc,'heart-soul','firered',3,dep,n)
before=read_roster(n,'fr');box=read_roster(q,'fr');after=read_roster(w,'fr')
assert before.party[-1][:80]==box.boxes[2] and after.party[-1]==before.party[-1] and after.boxes==before.boxes
assert len(after.party)==6 and native(w,'fr')[0]>native(q,'fr')[0]
for x,y in zip(before.party,after.party):
    pid,ot,a=unpack_record(x);p2,o2,b=unpack_record(y)
    assert (pid,ot)==(p2,o2) and x[80:]==y[80:] and all(a[k]==b[k] for k in ('A','E','M'))
    assert a['G'][:9]==b['G'][:9] and a['G'][10:]==b['G'][10:] and b['G'][9]-a['G'][9] in (0,1)
r,doc=stage(doc,'firered','heart-soul',4,w,dep)
assert len(global_ids(doc))==10 and read_roster(r,'hns').party[-1]==hns_project(after.party[-1])
assert tuple(x.read_bytes() for x in files)==raw
print('PASS_NATIVE_CROSS_PC H&S_deposit→FR_native_Viridian_withdraw→H&S_reprojection exact_Bulbasaur100 10_owned friendship_preserved')
