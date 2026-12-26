#!/usr/bin/env python3
"""Independent private native-Flash verification for R45; no raw outputs."""
from pathlib import Path
from hashlib import sha256
import sys
from xgba_tardis_shared_transition import read_roster,native,stage,require

def check(seed, first, projected, saved):
    require(sha256(seed).hexdigest()=='bfe458abb9ea12a05bd264e3af4a94de8b1ff322458ac928a50c55a71ea813e1','Exact native source seed required')
    expected,ledger=stage(None,'heart-soul','emerald',1,seed,first)
    require(projected==expected,'Actual mounted projection differs from independent canonical bridge')
    a,b,c=read_roster(seed,'hns'),read_roster(projected,'ee'),read_roster(saved,'ee')
    require(len(a.party)==len(b.party)==len(c.party)==1,'Missing imported native party')
    require(native(seed,'hns')[2]==native(projected,'ee')[2]==(('items',28,1),) and native(saved,'ee')[0]==2 and native(saved,'ee')[2]==(),'Native Potion consumption failed')
    require([(i,x,y) for i,(x,y) in enumerate(zip(b.party[0],c.party[0])) if x!=y]==[(30,6,0),(86,14,20)],'Unexpected native record mutation')
    require(a.boxes==b.boxes==c.boxes,'Box mutation')
    returned,_=stage(ledger,'emerald','heart-soul',2,saved,seed)
    r=read_roster(returned,'hns')
    require(native(returned,'hns')[2]==() and [(i,x,y) for i,(x,y) in enumerate(zip(a.party[0],r.party[0])) if x!=y]==[(30,6,0),(86,14,20)] and r.boxes==a.boxes,'Canonical return retained wrong condition/items')
    print('PASS native Hoenn Save gen2: exact Cyndaquil identity/record except HP and hpLost, 14 -> 20 HP, one Potion -> zero, PC unchanged; H&S canonical return projection retains consumption (not mounted)')

if __name__=='__main__':
    if len(sys.argv)!=5: raise SystemExit('seed first-native-save projected-save second-native-save')
    check(*(Path(x).read_bytes() for x in sys.argv[1:]))
