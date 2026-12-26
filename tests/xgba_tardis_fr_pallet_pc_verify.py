"""Verify actual native H&S PC deposit/cold-withdraw and both FR projections.
No ROM/save bytes in this source-only test; controller trace remains private.
"""
from pathlib import Path
import argparse
from xgba_tardis_shared_transition import *
from xgba_tardis_fr_custody import hns_project
p=argparse.ArgumentParser()
for k in ('hns_departure','fr_arrival','fr_departure','violet_before','violet_deposited','violet_withdrawn'):p.add_argument(k,type=Path)
a=p.parse_args();files=tuple(getattr(a,x) for x in vars(a));raw=tuple(x.read_bytes() for x in files)
h,f,n,v,dep,wd=raw
_,doc=stage(None,'heart-soul','firered',1,h,f);r,doc=stage(doc,'firered','heart-soul',2,n,h)
b=read_roster(v,'hns');d=read_roster(dep,'hns');w=read_roster(wd,'hns')
assert len(b.party)==6 and d.party==b.party[:-1] and b==w
assert [i for i,(x,y) in enumerate(zip(b.boxes,d.boxes)) if x!=y]==[2]
assert d.boxes[2]==b.party[-1][:80] and native(dep,'hns')[0]+1==native(wd,'hns')[0]
q,qd=stage(doc,'heart-soul','firered',3,dep,n);old=read_roster(n,'fr');projected=read_roster(q,'fr')
assert projected.party==old.party[:-1] and projected.boxes[2]==old.party[-1][:80] and qd['firered_custody']['boxed'] and len(global_ids(qd))==10
again,ad=stage(doc,'heart-soul','firered',3,wd,n)
assert again==n and len(global_ids(ad))==10 and tuple(x.read_bytes() for x in files)==raw
print('PASS_NATIVE_PALLET_PC_DEPOSIT_COLD_WITHDRAW sole_slot2 exact_raw80 full_raw100 FR_revisit_exact_131072B')
