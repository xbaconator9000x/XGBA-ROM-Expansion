"""Proof of exact native identity for every corrected seven-world fixture."""
import argparse,json,struct
from pathlib import Path
from xgba_diagnostic_origin_ots import build
from xgba_guest_live_plan import guest_plan
from xgba_shared_pc_ledger import digest,require,uid
from xgba_trainer_identity import from_native,same_owner
from xgba_joined_guest_owner import flash
from xgba_seven_world_admission import PROFILES,RAM,BASE,native_read
import xgba_tardis_hns_bag as hs
import xgba_tardis_rr_bag as rr
import xgba_tardis_ghost_bag as gg
from xgba_rr_boxed_save_guard import require_boxed_departure

def check_pockets(w,donor,raw,cold):
    if w not in ("heart-soul","ghost-grey","radical-red"):
        require(guest_plan(w,donor,PROOF_RUNTIMES[w],cold,raw,expected_before_sha=digest(cold),
                           expected_after_sha=digest(raw))==cold,"full native guest aliases differ")
        return
    def ram(ptr,n):
        a=ptr-BASE;require(0<=a<=RAM-n,"native bucket address out of RAM");return cold[a:a+n]
    if w=="heart-soul":
        hs.require_field(cold); sb2,sb1=struct.unpack_from("<II",cold,RAM+0x41d4)
        _,_,_,pockets=hs.slots(donor,raw); key=struct.unpack("<H",ram(sb2+hs.KEY,2))[0]
        values=((p,sb1+off,n) for p,(off,n,_) in hs.FIELDS.items())
    else:
        sb1,sb2=struct.unpack_from("<II",cold,RAM+0x5008)
        if w=="ghost-grey":
            _,_,_,pockets=gg.slots(donor,raw);key=struct.unpack("<H",ram(sb2+gg.KEY,2))[0]
            values=((p,sb1+off,n) for p,(off,n,_) in gg.FIELDS.items())
        else:
            _,_,_,pockets=rr.slots(donor,raw);key=0;values=rr.POCKETS
            require_boxed_departure(donor,raw,live=cold[:RAM])
    for label,ptr,n in values:
        require(tuple((i,q^key) for i,q in struct.iter_unpack("<HH",ram(ptr,n*4)))==pockets[label],
                "complete live bag alias differs: "+label)

PROOF_RUNTIMES={}
def verify(manifest,plan,folder):
    global PROOF_RUNTIMES
    PROOF_RUNTIMES={w:Path(o["carts"][1]).read_bytes() for w,o in manifest.items()}
    donors={w:Path(o["carts"][0]).read_bytes() for w,o in manifest.items()}
    out=[]
    for w,label,raw,common in build(manifest,plan):
        cold=(folder/(w+"-"+label+"-cold.bin")).read_bytes()
        require((folder/(w+"-"+label+".sav")).read_bytes()==raw==flash(cold),"actual native Flash failed readback")
        cfg=PROFILES[w];d=donors[w];g,s,party,boxes,pc=native_read(cfg,d,raw)
        ptr=struct.unpack_from("<I",cold,RAM+cfg.pc_ptr)[0]-BASE
        pos=cfg.party_ram
        require(len(party)==6 and cold[cfg.party_count_ram]==6 and cold[pos:pos+600]==b"".join(party)
                and 0<=ptr<=RAM-len(pc) and cold[ptr:ptr+len(pc)]==pc,"identity/complete native party/PC alias differs")
        check_pockets(w,d,raw,cold)
        who=from_native(raw[s[0]:s[0]+14]); authorities=[c for c in (*party,*(c for _,c in boxes)) if uid(c) in common.values()]
        require(set(map(uid,authorities))==set(common.values()),"native shared diagnostic roster not populated")
        out.append(dict(world=w,fixture=label,flash=digest(raw),cold=digest(cold),shared=common,
                        owned_by_local_player=sum(same_owner(who,c) for c in authorities),
                        foreign_original_trainers=sum(not same_owner(who,c) for c in authorities)))
    require(len(out)==28 and all(x["owned_by_local_player"] and x["foreign_original_trainers"] for x in out),
            "mixed trainer coverage differs")
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("inputs","plan","folder"):p.add_argument(k,type=Path)
    a=p.parse_args()
    print(json.dumps(verify(json.loads(a.inputs.read_bytes()),a.plan.read_bytes(),a.folder),sort_keys=True))
