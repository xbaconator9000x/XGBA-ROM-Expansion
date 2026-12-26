"""Verify exact reviewed native PC diagnostic outcomes against canonical owner.
The native diagnostic files are private outputs of actual normal Deposit,
Withdraw and Save; this script never edits them or claims guest travel."""
import sys
from pathlib import Path
from xgba_tardis_shared_transition import *
from xgba_tardis_ub_shared import UB_BOX_SLOTS
h,u,p,d,w=(Path(x).read_bytes() for x in sys.argv[1:])
expected,doc=stage(None,'heart-soul','unbound',1,h,u)
require(expected==p,'Expected exact shared projection')
original=read_roster(h,'hns');initial=read_roster(p,'ub')
require([i for i,x in enumerate(initial.boxes) if x!=EMPTY]==[0,1,49],'Reviewed native initial projection')
require(len(original.party)==5 and len(validate(decode_state(doc)[0]))==9,'Reviewed canonical inventory')
hd,dd=stage(doc,'unbound','heart-soul',2,d,h);deposited=read_roster(hd,'hns')
require(deposited.party==original.party[1:] and deposited.boxes[2]==original.party[0][:80],'Native deposit exact canonical ownership')
require(deposited.boxes[419]==original.boxes[419],'Escrow unchanged')
hw,dw=stage(doc,'unbound','heart-soul',2,w,h);withdrawn=read_roster(hw,'hns')
require(withdrawn.party[:-1]==original.party[1:] and withdrawn.party[-1][:80]==original.boxes[0] and withdrawn.boxes[0]==EMPTY,'Native withdrawal exact canonical ownership')
require(withdrawn.boxes[2]==original.party[0][:80] and withdrawn.boxes[419]==original.boxes[419] and met_location(withdrawn.party[-1])==HNS_NEW_BARK_MET,'Native deposit and origin restored')
require(len(validate(decode_state(dw)[0]))==9 and len(validate(decode_state(dd)[0]))==9,'Nine exact ownership identities')
require(native(d,'ub')[0]==native(p,'ub')[0]+1 and native(w,'ub')[0]==native(d,'ub')[0]+1,'Actual native deposit and withdrawal Save generations')
print('PASS_NATIVE_UB_PC_PROJECTED_TWO_BOX diagnostic party5_to4_to5 original_box_to_party origin63 exact escrow1 ownership9')
