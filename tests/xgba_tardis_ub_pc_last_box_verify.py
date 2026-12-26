"""Exact private native 14th box projection and native last-slot withdrawal."""
import sys
from pathlib import Path
from xgba_tardis_shared_transition import *
h,u,p,n=(Path(x).read_bytes() for x in sys.argv[1:])
e,d=stage(None,'heart-soul','unbound',1,h,u);require(e==p,'Native projected Flash')
initial=read_roster(h,'hns');roster=read_roster(p,'ub')
require([i for i,x in enumerate(roster.boxes) if x!=EMPTY]==[0,1,49,419],'All four cards projected')
r,d=stage(d,'unbound','heart-soul',2,n,h);returned=read_roster(r,'hns')
require(returned.party[:-1]==initial.party and returned.party[-1][:80]==initial.boxes[419] and met_location(returned.party[-1])==HNS_NEW_BARK_MET,'Native exact original withdrawal')
require(returned.boxes[419]==EMPTY and all(returned.boxes[i]==initial.boxes[i] for i in range(419)) and len(validate(decode_state(d)[0]))==9,'All nine identities retained')
print('PASS_NATIVE_UB_PC_BOX14_LAST_SLOT diagnostic slot419_to_party original80 origin63 exact ownership9')
