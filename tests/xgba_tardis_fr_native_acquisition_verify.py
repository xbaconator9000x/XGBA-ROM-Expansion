"""Independent reconciliation of a native pre/post-rival FireRed acquisition.
Inputs: private immutable staged H&S save, exact native FR arrival, actual
native FR post-rival save. The native controller run is separately required.
"""
import argparse
from pathlib import Path
from xgba_tardis_shared_transition import *
from xgba_tardis_fr_custody import validate_custody
p=argparse.ArgumentParser()
for k in ('hns','fr_arrival','fr_after'):p.add_argument(k,type=Path)
a=p.parse_args();inputs=(a.hns,a.fr_arrival,a.fr_after);raw=tuple(x.read_bytes() for x in inputs)
h,f,n=raw
projected,doc=stage(None,'heart-soul','firered',1,h,f)
back,doc=stage(doc,'firered','heart-soul',2,n,h)
assert len(global_ids(doc))==10 and len(validate(decode_state(doc)[0]))==9
assert len(read_roster(n,'fr').party)==6
assert validate_custody(doc['firered_custody'])[1]==read_roster(n,'fr').party[-1]
assert read_roster(back,'hns').party[0][84]==9 and read_roster(h,'hns').party[0][84]==8
again,doc=stage(doc,'heart-soul','firered',3,back,n)
assert again==n and len(global_ids(doc))==10 and tuple(x.read_bytes() for x in inputs)==raw
print('PASS_NATIVE_POST_RIVAL_ACQUISITION 10 owned, level8to9, exact full native Flash revisit')
