"""Authenticate all four actual native cold fixture readbacks."""
import argparse,json
from pathlib import Path
from xgba_fr_mixed_fixture import fixtures
from xgba_guest_live_plan import guest_plan
from xgba_shared_pc_ledger import digest,require,uid
from xgba_joined_guest_owner import flash
from xgba_tardis_party import unpack_record

def verify(donor,runtime,prior,plan,loc):
    out=[]
    bundle=fixtures(donor,runtime,prior,plan)
    for label,(expected,n) in bundle.items():
        sav=(loc/(label+".sav")).read_bytes();cold=(loc/(label+"-cold.bin")).read_bytes()
        require(expected==sav and flash(cold)==sav,"cold no longer reproduces exact authored native bank")
        require(guest_plan("firered",donor,runtime,cold,sav,expected_before_sha=digest(cold),
                           expected_after_sha=digest(sav))==cold,"real cold live aliases differ")
        entries=[(uid(c),int.from_bytes(unpack_record(c)[2]["G"][:2],"little"),c[84]) for c in n.snapshot.party]
        out.append(dict(fixture=label,save=digest(sav),cold=digest(cold),native_bank=n.generation,
                        party=entries,boxes=[(i,uid(c)) for i,c in n.snapshot.boxed],
                        scope="FireRed only, native field Continue, no travel or ordinary in-game save yet"))
    require(len({loc for x in out for loc,_,_ in x["party"]})==24,"fixture party identities collide")
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for x in ("donor","runtime","baseline","plan","folder"):p.add_argument(x,type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.donor.read_bytes(),a.runtime.read_bytes(),a.baseline.read_bytes(),a.plan.read_bytes(),a.folder),sort_keys=True))
