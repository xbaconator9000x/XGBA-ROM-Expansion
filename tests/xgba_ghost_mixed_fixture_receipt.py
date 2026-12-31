"""Exact native readback verifier for all four Ghost Grey diagnostic saves."""
import argparse,json,struct
from pathlib import Path
from xgba_ghost_mixed_fixture import fixture
from xgba_shared_pc_ledger import digest,require,uid
from xgba_joined_guest_owner import flash
from xgba_seven_world_admission import RAM,BASE,PROFILES
from xgba_tardis_ghost_bag import slots,FIELDS,KEY

def verify(donor,runtime,baseline,plan,folder):
    out=[]; data=fixture(donor,runtime,baseline,plan);cfg=PROFILES["ghost-grey"]
    for label,(expected,n) in data.items():
        sav=(folder/(label+".sav")).read_bytes();cold=(folder/(label+"-cold.bin")).read_bytes()
        require(expected==sav and flash(cold)==sav,"whole Ghost Grey Flash differs after cold")
        sb1,sb2,pc=struct.unpack_from("<III",cold,RAM+0x5008);s=n.sections
        def ram(ptr,count):
            a=ptr-BASE;require(0<=a<=RAM-count,"Ghost native pointer outside RAM");return cold[a:a+count]
        save_name=sav[s[0]:s[0]+14];live_name=ram(sb2,14)
        require(ram(pc,len(n.storage))==n.storage and live_name[:9]==save_name[:9] and live_name[10:]==save_name[10:]
                and cold[cfg.party_count_ram]==6 and cold[cfg.party_ram:cfg.party_ram+600]==b"".join(n.party)
                and ram(sb1+0x34,604)==sav[s[1]+0x34:s[1]+0x34+604],"all native Ghost party/PC/trainer aliases differ")
        _,_,_,pockets=slots(donor,sav);k=struct.unpack("<H",ram(sb2+KEY,2))[0]
        for name,(a,nq,_) in FIELDS.items():
            require(tuple((i,q^k) for i,q in struct.iter_unpack("<HH",ram(sb1+a,nq*4)))==pockets[name],
                    "Ghost Grey live pocket contents differ under rotated key")
        out.append(dict(fixture=label,save=digest(sav),cold=digest(cold),bank=n.generation,party=[uid(c) for c in n.party],
                        boxes=[(i,uid(c)) for i,c in n.boxed],scope="actual native field Continue, no playthrough travel or new in-game Save"))
    require(len({u for x in out for u in x["party"]})==24,"Ghost fixture party duplicate")
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("donor","runtime","baseline","plan","folder"):p.add_argument(k,type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.donor.read_bytes(),a.runtime.read_bytes(),a.baseline.read_bytes(),a.plan.read_bytes(),a.folder),sort_keys=True))
