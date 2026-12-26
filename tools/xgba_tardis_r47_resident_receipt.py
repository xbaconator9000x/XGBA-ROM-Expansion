#!/usr/bin/env python3
"""Private same-mounted Johto-Hoenn-Unbound-Johto native receipt verification."""
from pathlib import Path
from hashlib import sha256
import sys
from xgba_tardis_shared_transition import read_roster,native,stage,global_ids,require
from xgba_tardis_ub_story_gate import escape_checkpoint

def check(D):
    names=['ee-first','ub-first','hns-departure','ee-projected','ee-departure','ub-projected','ub-departure','hns-return'];rows=[(D/(n+'.private.sav')).read_bytes() for n in names]
    e,u,h,ep,ed,up,ud,home=rows
    a,l=stage(None,'heart-soul','emerald',1,h,e,ub_story_gate=True);b,l=stage(l,'emerald','unbound',2,ed,u,ub_story_gate=True);c,l=stage(l,'unbound','heart-soul',3,ud,h,ub_story_gate=True)
    require((a,b,c)==(ep,up,home),'One or more actual native Flash projections differ from independent bridge')
    require(read_roster(h,'hns')==read_roster(home,'hns') and read_roster(ep,'ee')==read_roster(ed,'ee') and read_roster(up,'ub')==read_roster(ud,'ub'),'Native roster/custody changed unexpectedly')
    require(native(h,'hns')[2]==native(ep,'ee')[2]==native(ed,'ee')[2]==native(home,'hns')[2]==(('items',28,1),),'Common Potion not preserved')
    require(native(up,'ub')[2]==native(ud,'ub')[2]==(('items',13,1),),'Native Unbound item ID translation failed')
    require(escape_checkpoint(u)[0:2]==escape_checkpoint(ud)[0:2]==(False,(4,10,3,4)),'Unbound escape flag/location changed')
    require(len(global_ids(l))==1,'Canonical Pokémon count changed')
    require(tuple(native(x,m)[0] for x,m in [(h,'hns'),(ep,'ee'),(ed,'ee'),(up,'ub'),(ud,'ub'),(home,'hns')])==(6,1,2,1,2,6),'Unexpected native Save generations')
    for n,x in zip(names,rows):print(n,sha256(x).hexdigest())
    print('PASS all three joined resident native projections byte-exact; original Johto roster identical, one canonical Pokémon, one Potion translated 28→13→28, Unbound preescape state preserved.')
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('private-receipts-directory')
    check(Path(sys.argv[1]))
