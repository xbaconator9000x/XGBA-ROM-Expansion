#!/usr/bin/env python3
"""Recompute all four actual native projections independently from private receipts."""
from pathlib import Path
from hashlib import sha256
import sys
from xgba_tardis_shared_transition import read_roster,native,stage,global_ids,require
from xgba_tardis_ub_story_gate import escape_checkpoint
from xgba_tardis_odyssey_shared import rawid,NATURAL_CUSTODY_R50_SHA

def check(d):
    names=['ee-first','ub-first','od-first','hns-departure','ee-projected','ee-departure','ub-projected','ub-departure','od-projected','od-departure','hns-return']
    r={n:(d/(n+'.private.sav')).read_bytes() for n in names}
    e,u,o,h,ep,ed,up,ud,op,od,home=[r[n] for n in names]
    p,l=stage(None,'heart-soul','emerald',1,h,e,ub_story_gate=True);q,l=stage(l,'emerald','unbound',2,ed,u,ub_story_gate=True)
    z,l=stage(l,'unbound','odyssey',3,ud,o,ub_story_gate=True);back,l=stage(l,'odyssey','heart-soul',4,od,h,ub_story_gate=True)
    require((p,q,z,back)==(ep,up,op,home),'Actual native projection differs from independent canonical stage')
    require(read_roster(ep,'ee')==read_roster(ed,'ee') and read_roster(up,'ub')==read_roster(ud,'ub'),'Resident earlier roster changed')
    require(read_roster(h,'hns')==read_roster(home,'hns'),'Original Johto roster changed')
    old=read_roster(o,'od');projected=read_roster(op,'od');departed=read_roster(od,'od')
    require(len(old.party)==2 and len(projected.party)==3 and projected==departed,'Native Odyssey local/cross-world party not retained')
    require(tuple(sha256(x).hexdigest() for x in old.party)==NATURAL_CUSTODY_R50_SHA,'Native local first-arrival records drift')
    require(projected.party[:2]==old.party and len({rawid(x) for x in projected.party})==3,'Local native pair changed or duplicated')
    require(native(h,'hns')[2]==native(ep,'ee')[2]==native(ed,'ee')[2]==native(home,'hns')[2]==(('items',28,1),),'Shared Potion not restored')
    require(native(up,'ub')[2]==native(ud,'ub')[2]==(('items',13,1),),'Unbound item mapping drift')
    require(native(o,'od')[2]==native(op,'od')[2]==native(od,'od')[2],'Odyssey local items should remain unchanged; Potion in escrow')
    require(escape_checkpoint(u)[0:2]==escape_checkpoint(ud)[0:2]==(False,(4,10,3,4)),'Unbound escape flag or location changed')
    require(len(global_ids(l))==3,'Expected original canonical one plus two Odyssey native custodial owners')
    require(tuple(native(x,m)[0] for x,m in [(h,'hns'),(ep,'ee'),(ed,'ee'),(up,'ub'),(ud,'ub'),(op,'od'),(od,'od'),(home,'hns')])==(6,1,2,1,2,1,2,6),'Unexpected native generation sequence')
    for n in names:print(n,sha256(r[n]).hexdigest())
    print('PASS all four actual resident projections byte-exact; original Johto Pokémon + two local native starter owners; common Potion escrow and return; preescape UB safe.')
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('private receipts directory')
    check(Path(sys.argv[1]))
