"""Verify native legitimate FR Pidgey catch and actual H&S native boxed Save."""
from pathlib import Path
import argparse,json
from xgba_tardis_shared_transition import *
from xgba_tardis_fr_wild_custody import wild_id,hns_project
p=argparse.ArgumentParser()
for k in ('hns_departure','fr_arrival','fr_departure','hns_deposited','fr_withdrawn','fr_caught','hns_native'):p.add_argument(k,type=Path)
a=p.parse_args();files=tuple(getattr(a,x) for x in vars(a));raw=tuple(x.read_bytes() for x in files)
h,f,n,dep,w,caught,hs=raw
_,d=stage(None,'heart-soul','firered',1,h,f);_,d=stage(d,'firered','heart-soul',2,n,h);_,d=stage(d,'heart-soul','firered',3,dep,n)
b=read_roster(w,'fr');c=read_roster(caught,'fr')
assert len(c.party)==6 and [i for i,(x,y) in enumerate(zip(b.boxes,c.boxes)) if x!=y]==[2]
assert [unpack_record(m)[:2] for m in b.party]==[unpack_record(m)[:2] for m in c.party]
g,s,_=native(caught,'fr')
assert read_pocket(caught,s,(0x430,13),'fr')==((4,4),) # five native Oak balls; one actual throw
original=c.boxes[2];wild_id(original,identity(caught,s[0]))
r,d=stage(d,'firered','heart-soul',4,caught,dep)
assert len(global_ids(d))==11 and read_roster(r,'hns')==read_roster(hs,'hns') and read_roster(hs,'hns').boxes[2]==hns_project(original)
again,d=stage(d,'heart-soul','firered',5,hs,caught)
assert again==caught and len(global_ids(d))==11 and tuple(x.read_bytes() for x in files)==raw
print('PASS_NATIVE_PIDGEY_CAPTURE route1 Lv3 actual_ball_use exact_box80 H&S_native_summary_and_save full_FR_flash_revisit 11_global')
