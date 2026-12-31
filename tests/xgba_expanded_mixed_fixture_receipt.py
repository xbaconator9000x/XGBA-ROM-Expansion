"""Native cold readback for all four H&S and four Emerald diagnostic saves."""
import argparse,json,struct
from pathlib import Path
from xgba_expanded_mixed_fixture import PIN,fixture
from xgba_guest_live_plan import guest_plan
from xgba_shared_pc_ledger import digest,require,uid
from xgba_joined_guest_owner import flash
from xgba_tardis_hns_bag import FIELDS,KEY,require_field,slots,capture as hs_bag
from xgba_shared_pc_hns_fr import hns_aliases
from xgba_shared_pc_live import plan as hs_pc
from xgba_general_ee_inventory import capture as ee_bag
from xgba_seven_world_admission import BASE,RAM,PROFILES

def verify(w,donor,runtime,prior,plan,loc):
    out=[]
    bundle=fixture(w,donor,runtime,prior,plan)
    bag=ee_bag if w=="emerald" else hs_bag
    prior_bag=bag(donor,prior)
    for label,(expected,n) in bundle.items():
        sav=(loc/(w+"-"+label+".sav")).read_bytes()
        cold=(loc/(w+"-"+label+"-cold.bin")).read_bytes()
        require(expected==sav and flash(cold)==sav and bag(donor,sav)==prior_bag,
                "cold Flash or regional bag proof differs")
        if w=="emerald":
            require(guest_plan(w,donor,runtime,cold,sav,expected_before_sha=digest(cold),
                               expected_after_sha=digest(sav))==cold,"real Emerald party/PC/bag aliases differ")
        else:
            # The exact Gen79 visual cart is pinned by fixture() and uses the
            # independently observed short-art R186 field ABI. Older generic
            # H&S helper pins intentionally do not include this runtime.
            require_field(cold); cfg=PROFILES[w]
            sb2,sb1,pc=struct.unpack_from("<III",cold,RAM+0x41d4)
            def ram(ptr,count):
                off=ptr-BASE;require(0<=off<=RAM-count,"native H&S pointer out of RAM");return cold[off:off+count]
            require(0<=sb1+0x238-BASE<=RAM-604 and ram(sb1+0x238,604)==sav[n.sections[1]+0x238:n.sections[1]+0x238+604]
                    and ram(sb2,14)==sav[n.sections[0]:n.sections[0]+14]
                    and cold[cfg.party_count_ram]==len(n.party)
                    and cold[cfg.party_ram:cfg.party_ram+600]==b"".join(n.party)
                    and ram(pc,len(n.storage))==n.storage
                    and not hs_pc(n,n,hns_aliases(sb1,pc),cold[:RAM]).changes,
                    "real H&S trainer/party/PC aliases differ")
            _,_,_,pockets=slots(donor,sav)
            k=struct.unpack("<H",ram(sb2+KEY,2))[0]
            for pocket,(off,count,idx) in FIELDS.items():
                desc=struct.unpack("<IBBH",ram(0x02006dd0+idx*8,8))
                require(desc==(sb1+off,count,idx*4,0)
                        and tuple((i,q^k) for i,q in struct.iter_unpack("<HH",ram(desc[0],count*4)))==pockets[pocket],
                        "real H&S full bag alias differs")
        out.append(dict(fixture=label,world=w,save=digest(sav),cold=digest(cold),native_bank=n.generation,
                        party=[uid(c) for c in n.party],boxes=[(i,uid(c)) for i,c in n.boxed],
                        scope="actual native field Continue, no travel or in-game Save yet"))
    require(len({x for q in out for x in q["party"]})==24,"native diagnostic party UID collision")
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("world",choices=PIN)
    for x in ("donor","runtime","baseline","plan","folder"):p.add_argument(x,type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.world,a.donor.read_bytes(),a.runtime.read_bytes(),a.baseline.read_bytes(),a.plan.read_bytes(),a.folder),sort_keys=True))
