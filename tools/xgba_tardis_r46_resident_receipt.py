#!/usr/bin/env python3
"""Verify actual joined R46 native receipt files, never distribute Flash."""
from pathlib import Path
from hashlib import sha256
import sys
from xgba_tardis_shared_transition import read_roster,native,stage,require

def check(D):
    names=['ee-first','hns-departure','ee-projected','ee-departure','hns-return']
    rows=[(D/(n+'.private.sav')).read_bytes() for n in names]
    first,hns,proj,dep,home=rows
    expected,ledger=stage(None,'heart-soul','emerald',1,hns,first)
    require(expected==proj,'Actual Hoenn projection differs from independent bridge')
    expected2,_=stage(ledger,'emerald','heart-soul',2,dep,hns)
    require(expected2==home,'Actual Johto return differs from independent bridge')
    A,B,C,R=[read_roster(x,m) for x,m in [(hns,'hns'),(proj,'ee'),(dep,'ee'),(home,'hns')]]
    require(len(A.party)==len(B.party)==len(C.party)==len(R.party)==1,'Lost actual party')
    require(native(hns,'hns')[2]==native(proj,'ee')[2]==(('items',28,1),),'Missing source/imported Potion')
    require(native(dep,'ee')[2]==native(home,'hns')[2]==(),'Potion consumed or return state incorrect')
    exact=[(30,6,0),(86,14,20)]
    require([(i,x,y) for i,(x,y) in enumerate(zip(B.party[0],C.party[0])) if x!=y]==exact,'Unexpected native Hoenn mutation')
    require([(i,x,y) for i,(x,y) in enumerate(zip(A.party[0],R.party[0])) if x!=y]==exact,'Unexpected native Johto return mutation')
    require(A.boxes==B.boxes==C.boxes==R.boxes,'PC contents changed during journey')
    require((native(hns,'hns')[0],native(proj,'ee')[0],native(dep,'ee')[0],native(home,'hns')[0])==(6,1,2,6),'Unexpected ordinary/projected generations')
    for n,b in zip(names,rows):print(n,sha256(b).hexdigest())
    print('PASS independent exact native resident receipts: HP14→20, hpLost6→0, Potion 1→0, all other record bytes and PC unchanged.')
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('private-receipts-directory')
    check(Path(sys.argv[1]))
