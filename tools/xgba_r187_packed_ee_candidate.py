"""Stage a reviewed R184 UB packed native witness into an actual EE diagnostic destination.

No source write, ledger promotion, or live transition. Exact owner remains
authoritative. Only the proven common Cyndaquil binding passes this lane.
"""
from pathlib import Path
import argparse
from xgba_cfru_compressed_box import verify_deposit
from xgba_cfru_box_native_receipt import _flash as packed_flash, _native as packed_native
from xgba_general_ee_inventory import read_ee, rewrite_bound_pc, rewrite_shared
from xgba_general_ub_od_codec import capture as ub_capture
from xgba_joined_route_owner import _read, _project
from xgba_shared_pc_ledger import Binding, Owned, Position, Revision, View, digest, require, uid
from xgba_tardis_hoenn_roster import Roster, fictional_roster, read_roster, write_roster
from xgba_joined_guest_owner import _exclusive
from regional_bag import RegionalLedger

OWNER = "465e78d6c2f9c5127c3b947617815e5c5ddf88dea6ee8a2adb184626e7e55493"
UB_INITIAL = "f5f953576693ec9c8e3312694153e8155f4021d657acdc2ca41e389003dec11d"
UB_BOXED_COLD = "5fec2712347913ee66fe6d48c1bb7e2e5b999176cab1f7831b9096c39f0f75ad"
EE_BASE = "1d1acc6cc64cae81ed6d1cf7dd8351391d86e21c94bd4d813f11ba58c5bb8c4b"


def stage(owner,ub_seed,ub_cold,ee_seed,ub_donor,ub_runtime,ee_donor):
    require(tuple(map(digest,(owner,ub_seed,ub_cold,ee_seed))) == (OWNER,UB_INITIAL,UB_BOXED_COLD,EE_BASE),
            "exact reviewed isolated donor receipts required")
    o=_read(owner)
    require(o["generation"]==6 and not o["shared"],"unreviewed owner or bag state")
    canonical=bytes.fromhex(o["canonical"]);ident=uid(canonical)
    ub_party=_project("unbound",canonical);ee_party=_project("emerald",canonical)
    g,seed_party,old_pc=packed_flash("unbound",ub_seed)
    flash,gb,active,pc=packed_native("unbound",ub_cold)
    require((g,gb)==(1,2) and seed_party[0]==ub_party and active==(seed_party[2],),
            "actual native packed source custody differs")
    require(ub_capture("unbound",ub_donor,ub_seed)==ub_capture("unbound",ub_donor,flash)==((),()),
            "unreviewed source bag or regional bucket changed")
    actual=pc[4:62]
    view=View("unbound",(ub_party,),None)
    face=verify_deposit("unbound",ub_runtime,ub_party,actual,view)
    require(face.identity==ident and pc[62:120] and uid(pc[62:120])==uid(seed_party[1]),
            "packed local box binding differs")
    require(not any(old_pc[4:120]) and pc[:4]==old_pc[:4] and pc[120:]==old_pc[120:],
            "unrelated packed source storage changed")
    binding=Binding(ident,"heart-soul","reviewed-common-cyndaquil",(
        Revision(0,canonical,(View("heart-soul",(canonical,),canonical[:80]),
            View("unbound",(ub_party,),actual),View("emerald",(ee_party,),ee_party[:80]))),))
    original=read_ee(ee_donor,ee_seed)
    prior=read_roster(ee_seed,"ee")
    require(original.party==prior.party and original.party[1]==ee_party and
            not original.pc.boxed and len(prior.party)==2,"reviewed EE keeper baseline differs")
    # The existing independently constructed EE fixture and UB compression
    # fixture reuse one synthetic PID. Replace the EE-only fixture keeper
    # with a separately labelled and unique diagnostic during seeding.
    local=fictional_roster(Roster((ee_party,),prior.boxes)).party[3]
    require(uid(local) not in {uid(x) for x in seed_party},"EE/UB fixture local custody collision")
    fixed=write_roster(ee_seed,"ee",prior,Roster((local,ee_party),prior.boxes))
    target=read_ee(ee_donor,fixed)
    require(target.local==original.local and target.pockets==original.pockets,
            "fixture seeding unexpectedly changed native inventory")
    bag=RegionalLedger((),(("emerald",target.local),),"emerald",o["generation"])
    candidate=rewrite_shared(ee_donor,fixed,bag,expected_sha=target.sha,
                             expected_generation=target.generation,compact_shared=True)
    start=read_ee(ee_donor,candidate)
    candidate=rewrite_bound_pc(ee_donor,candidate,(Owned(ident,0,Position("box",49)),),(binding,),
        expected_sha=start.sha,expected_generation=start.generation)
    result=read_ee(ee_donor,candidate)
    require(result.party==(local,) and result.pc.boxed==((49,ee_party[:80]),)
            and result.local==target.local and not result.shared and result.pockets==start.pockets
            and binding.revision(0).canonical==canonical,"packed -> 80-byte destination projection failed")
    return fixed,candidate,binding


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("owner","ub_seed","ub_cold","ee_seed","ub_donor","ub_runtime","ee_donor","candidate"):
        p.add_argument(name,type=Path)
    p.add_argument("--baseline",type=Path)
    a=p.parse_args()
    fixed,candidate,b=stage(*(getattr(a,k).read_bytes() for k in
                     ("owner","ub_seed","ub_cold","ee_seed","ub_donor","ub_runtime","ee_donor")))
    if a.baseline:
        _exclusive(a.baseline,fixed)
    _exclusive(a.candidate,candidate)
    print(digest(candidate))
