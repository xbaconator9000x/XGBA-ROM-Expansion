"""Verify exact native R188 -> Oldale progression and persistent real PC withdrawal."""
import argparse, hashlib, json
from pathlib import Path
from xgba_general_ee_inventory import read_ee,unpack_record
from xgba_guest_live_plan import guest_plan,PROFILES
from xgba_general_ee_inventory import PARTY
from xgba_joined_guest_owner import flash
from xgba_shared_pc_ledger import uid,require

def sha(data):return hashlib.sha256(data).hexdigest()

def verify(donor,runtime,start,withdraw,saved,cold):
    require(sha(start)=="39e08ba70ef1d6d46e09d22e24707bc026c32bb939f850bc99164fa648d4c5b0"
            and sha(withdraw)=="0d75f7d8e6abfa4b7da8be5709f0ef484eb78a447a03d717d2ac835939421340"
            and sha(saved)=="06e797ac5dd4830e78233c44eaf5f653cc222b612e0c3d9a6d5e0b7089b08c73"
            and sha(flash(saved))=="5bda95900372c438c3d2f5a2de02a03a7c79801fbbe445927b5f5f07166dc95f"
            and flash(cold)==flash(saved),"unexpected diagnostic lineage or Flash")
    a,b=map(lambda s:read_ee(donor,flash(s)),(start,saved))
    require((a.generation,b.generation)==(2,3) and len(a.pc.boxed)==1 and a.pc.boxed[0][0]==49
            and not b.pc.boxed and len(a.party)==1 and len(b.party)==3
            and a.pockets==b.pockets and a.local==b.local and a.shared==b.shared,"native storage or unrelated pockets/bank")
    card,p=a.pc.boxed[0][1],b.party[-1]
    x,y=map(unpack_record,(card+bytes(20),p))
    require(uid(card)==uid(p)=="3aa9c76262c01e66" and x[:2]==y[:2]
            and list(i for i,(iold,inew) in enumerate(zip(card,p)) if iold!=inew)==[28,64]
            and x[2]["A"][8]==32 and y[2]["A"][8]==35
            and all(x[2][k]==y[2][k] for k in "GEM")
            and x[2]["A"][:8]+x[2]["A"][9:]==y[2]["A"][:8]+y[2]["A"][9:],
            "native PC must only restore first-move PP and its checksum")
    require(uid(a.party[0])==uid(b.party[0]) and uid(b.party[1])!=uid(p),"fixture local keeper or earned starter lost")
    require(flash(withdraw)==flash(start),"unsaved native PC action modified Flash")
    for s in (start,saved):
        f=flash(s)
        require(guest_plan("emerald",donor,runtime,s,f,expected_before_sha=sha(s),
                           expected_after_sha=sha(f))==s,"party, PC or bag physical alias mismatch")
    # Do not turn this copy into an admissible route: it pins precisely the
    # existing fail-closed guard incompatibility after a real native cold.
    p0=PROFILES["emerald"].party_ram
    flash_party=flash(cold)[b.pc.sections[1]+PARTY:b.pc.sections[1]+PARTY+600]
    native_party=cold[p0:p0+600]
    differences=tuple((i,a,z) for i,(a,z) in enumerate(zip(flash_party,native_party)) if a!=z)
    require(differences==((330,10,0),(430,10,0),(530,10,0)),"unexpected cold-native runtime normalization")
    try:guest_plan("emerald",donor,runtime,cold,flash(cold),expected_before_sha=sha(cold),
                   expected_after_sha=sha(flash(cold)))
    except ValueError as e:require(str(e)=="guest live alias differs","unexpected cold-stage failure")
    else:require(False,"a cold-stage refusal was expected under the present contract")
    verifier_only=cold[:p0]+flash_party+cold[p0+600:]
    require(guest_plan("emerald",donor,runtime,verifier_only,flash(cold),expected_before_sha=sha(verifier_only),
                       expected_after_sha=sha(flash(cold)))==verifier_only,"more than inactive party differed")
    return {"ordinary_bank":[2,3],"flash":sha(flash(saved)),"snapshot_cold":sha(cold),
            "box_label":2,"slot_one_based":20,"linear_slot_zero_based":49,"party_slot_one_based":3,
            "pid":x[0],"ot":x[1],"uid":uid(p),"move_1_pp":[32,35],"bag_pockets_exact":len(b.pockets),"inactive_level_normalizations":differences}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("donor","runtime","start","withdraw","saved","cold"):p.add_argument(key,type=Path)
    a=p.parse_args(); print(json.dumps(verify(*(v.read_bytes() for v in vars(a).values())),sort_keys=True))
