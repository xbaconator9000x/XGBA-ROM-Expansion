"""Exact R184 Odyssey -> H&S return receipt, no primary-owner writes."""
from pathlib import Path
import argparse
import struct
import os
import json
from xgba_joined_route_owner import _read, _review_native, _wire, _exclusive
from xgba_guest_live_plan import guest_plan
from xgba_joined_guest_owner import flash
from xgba_shared_pc_ledger import digest, read, require
from xgba_seven_world_admission import BASE, RAM, PROFILES
from xgba_shared_pc_hns_fr import profiles
from xgba_tardis_hns_bag import FIELDS, KEY, require_field, slots, capture
from xgba_paged_pc import stable, _unique

R184 = "465e78d6c2f9c5127c3b947617815e5c5ddf88dea6ee8a2adb184626e7e55493"
OD_SAVED = "a17938a3e3a3861b60ec83fcb4f902af22c9bb1ab4cabeb7419d8343ae5427f1"


def verify_hns(donor, runtime, image, card, keys, *, boarded):
    require(digest(runtime) == PROFILES["heart-soul"].runtime_sha, "exact H&S cart differs")
    f = flash(image)
    require_field(image)
    native = read(profiles()["heart-soul"], donor, f)
    require(native.party == (card,) and not native.boxed and
            capture(donor, f) == ((), tuple(tuple(x) for x in keys)),
            "H&S canonical party, PC or regional keys differ")
    cfg = PROFILES["heart-soul"]
    sb2, sb1, pc = struct.unpack_from("<III", image, RAM + 0x41d4)

    def ram(at, n):
        off = at - BASE
        require(0 <= off <= RAM - n, "H&S alias outside EWRAM")
        return image[off:off+n]

    require(image[cfg.party_count_ram] == 1 and image[cfg.party_ram:cfg.party_ram+100] == card and
            ram(pc, len(native.storage)) == native.storage and
            ram(sb2, 14) == f[native.sections[0]:native.sections[0]+14] and
            ram(sb1+0x238, 104) == f[native.sections[1]+0x238:native.sections[1]+0x238+104],
            "H&S trainer/party/PC alias differs")
    _,_,_,pockets = slots(donor, f)
    key = struct.unpack("<H", ram(sb2+KEY,2))[0]
    for name,(off,count,idx) in FIELDS.items():
        ptr,cap,tag,res = struct.unpack("<IBBH", ram(0x02006dd0+idx*8,8))
        require((ptr,cap,tag,res) == (sb1+off,count,idx*4,0) and
                tuple((i,q^key) for i,q in struct.iter_unpack("<HH",ram(ptr,count*4))) == pockets[name],
                "H&S native pocket alias differs")
    if boarded:
        require(struct.unpack_from("<HH",image,0x1780) == (14,23) and
                struct.unpack("<HHBB",ram(sb1+4,6)) == (23,13,0,0),
                "H&S native boarded position differs")
    return native


def receipt(prior, source, frozen, staged, od_donor, od_runtime, hs_donor, hs_runtime):
    require(digest(prior) == R184 and staged == frozen, "earlier owner or actual native stage differs")
    old = _read(prior)
    require(old["active"] == "odyssey" and old["generation"] == 6, "old owner not Odyssey Gen6")
    card = bytes.fromhex(old["canonical"])
    sf,hf = flash(source),flash(staged)
    require(digest(sf) == OD_SAVED and hf.hex() == old["heart_soul_flash"], "exact prior native mirrors differ")
    od = _review_native("odyssey",od_donor,sf,card,old["local"]["odyssey"])
    oldod = _review_native("odyssey",od_donor,bytes.fromhex(old["flashes"]["odyssey"]),card,old["local"]["odyssey"])
    require((oldod[0],od[0]) == (1,2) and od[2:5] == oldod[2:5],"Ordinary native OD Save differs")
    require(guest_plan("odyssey",od_donor,od_runtime,source,sf,expected_before_sha=digest(source),
                       expected_after_sha=digest(sf)) == source,"OD native aliases differ")
    hs = verify_hns(hs_donor,hs_runtime,staged,card,old["heart_soul_keys"],boarded=True)
    require(hs.generation == 8 and hf[hs.sections[0]:hs.sections[0]+14] == sf[od[1][0]:od[1][0]+14],
            "OD -> H&S shared trainer data differs")
    return _wire(dict(schema="xgba-r186-home-diagnostic-v1",prior=digest(prior),active="heart-soul",
                      generation=7,canonical=old["canonical"],uid=old["uid"],local=old["local"],
                      keys=old["heart_soul_keys"],shared=old["shared"],
                      flashes={**old["flashes"],"odyssey":sf.hex(),"heart-soul":hf.hex()},
                      source_snapshot=digest(source),staged_snapshot=digest(staged)))



def durable_write(path, raw):
    path = Path(path)
    _exclusive(path,raw)
    fd = os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def verify_final(prior,arrived,saved,cold,departure,dormant,donor,runtime):
    d=json.loads(prior,object_pairs_hook=_unique);p=d["payload"]
    require(set(d)=={"payload","sha256"} and digest(stable(p))==d["sha256"] and
            digest(prior)=="a8d02031a6f882d1b14068ce460ee34fe2eb8b51abfda47a7cc45ff644639f40" and
            p["active"]=="heart-soul" and p["generation"]==7,
            "exact R186 native return receipt required")
    require(departure==dormant and flash(departure).hex()==p["flashes"]["odyssey"],
            "dormant Odyssey changed after native H&S arrival")
    require(flash(arrived).hex()==p["flashes"]["heart-soul"] and flash(saved)==flash(cold) and
            digest(flash(saved))=="b712a6490f814c4b888b9d2ead9ca9f8f576eccaa44aea12dae47e0d9360a7fc",
            "native Save/cold Flash differs")
    card=bytes.fromhex(p["canonical"])
    a,b,c=(verify_hns(donor,runtime,image,card,p["keys"],boarded=False)
           for image in (arrived,saved,cold))
    require((a.generation,b.generation,c.generation)==(8,9,9) and
            a.storage==b.storage==c.storage,"native Save/cold party or PC differs")
    result=dict(p,schema="xgba-r186-home-saved-diagnostic-v1",generation=8,
                native_host_generation=7,previous_receipt=digest(prior),cold_snapshot=digest(cold))
    result["flashes"]={**p["flashes"],"heart-soul":flash(saved).hex()}
    return _wire(result)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("prior","source","frozen","staged","od_donor","od_runtime","hs_donor","hs_runtime","output"):
        p.add_argument(field,type=Path)
    a = p.parse_args()
    raw=receipt(*(getattr(a,k).read_bytes() for k in
                  ("prior","source","frozen","staged","od_donor","od_runtime","hs_donor","hs_runtime")))
    durable_write(a.output,raw)
    print(digest(raw))


if __name__ == "__main__":
    main()
