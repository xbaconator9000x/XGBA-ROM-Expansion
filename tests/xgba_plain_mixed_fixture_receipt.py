"""Independent native cold readback for the three plaintext fixture worlds."""
import argparse,json,struct
from pathlib import Path
from xgba_plain_mixed_fixture import fixture,PIN
from xgba_guest_live_plan import guest_plan
from xgba_shared_pc_ledger import digest,require,uid
from xgba_joined_guest_owner import flash
from xgba_seven_world_admission import BASE,RAM,PROFILES
from xgba_tardis_rr_bag import slots,POCKETS
from xgba_rr_boxed_save_guard import require_boxed_departure

def verify(w,donor,runtime,prior,plan,loc):
    out=[];bundle=fixture(w,donor,runtime,prior,plan)
    for label,(expected,n,retained) in bundle.items():
        sav=(loc/(w+"-"+label+".sav")).read_bytes();cold=(loc/(w+"-"+label+"-cold.bin")).read_bytes()
        require(expected==sav and flash(cold)==sav,"whole authored native Flash differs after cold")
        if w!="radical-red":
            require(guest_plan(w,donor,runtime,cold,sav,expected_before_sha=digest(cold),
                               expected_after_sha=digest(sav))==cold,"real guest party/PC/bag aliases differ")
            boxes=[(i,uid(c)) for i,c in enumerate(n.boxes) if any(c)]
        else:
            cfg=PROFILES[w]; s=n.sections
            sb1,sb2,pc=struct.unpack_from("<III",cold,RAM+0x5008)
            def ram(ptr,count):
                off=ptr-BASE;require(0<=off<=RAM-count,"native RR pointer out of RAM");return cold[off:off+count]
            require(ram(pc,len(n.storage))==n.storage and ram(sb2,9)==sav[s[0]:s[0]+9] and ram(sb2+10,4)==sav[s[0]+10:s[0]+14]
                    and cold[cfg.party_count_ram]==6 and cold[cfg.party_ram:cfg.party_ram+600]==b"".join(n.party)
                    and ram(sb1+0x34,604)==sav[s[1]+0x34:s[1]+0x34+604],"real RR native party/PC/trainer alias differs")
            _,_,_,rows=slots(donor,sav); require(slots(donor,prior)[3]==rows,"RR regional pockets changed")
            for k,a,c in POCKETS:require(tuple(struct.iter_unpack("<HH",ram(a,c*4)))==rows[k],"RR native bag alias differs")
            require_boxed_departure(donor,sav,live=cold[:RAM])
            boxes=[(i,uid(c)) for i,c in n.boxed]
        out.append(dict(fixture=label,world=w,save=digest(sav),cold=digest(cold),native_bank=n.generation,
                        party=[uid(c) for c in n.party],boxes=boxes,unsupported_old_native_keepers_retained_only_in_source=retained,
                        scope="actual native field Continue, no travel or in-game Save yet"))
    require(len({u for x in out for u in x["party"]})==24,"fixture party duplicate")
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("world",choices=PIN)
    for a in ("donor","runtime","baseline","plan","folder"):p.add_argument(a,type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.world,a.donor.read_bytes(),a.runtime.read_bytes(),a.baseline.read_bytes(),a.plan.read_bytes(),a.folder),sort_keys=True))
