"""Isolated owner receipts for one actual paired packed Unbound -> Emerald route."""
import argparse
import json
import os
from pathlib import Path
from xgba_joined_guest_owner import _exclusive, flash
from xgba_joined_route_owner import _wire, _read
from xgba_shared_pc_ledger import digest, require, uid
from xgba_guest_live_plan import guest_plan
from xgba_general_ub_od_codec import read as read_ub, capture
from xgba_general_ee_inventory import read_ee
from xgba_r186_home_owner import durable_write
from xgba_paged_pc import stable, _unique

PINS = ("0293a8ebed940aa2d50cb45d42fa782c28dc7771cb0c304bcb3ccc2de9005e54",
        "9917a87cf4bb59ddcd28c4ebd4a4c253a5d358b8cd56d3bf652cf0427a23c058",
        "354b179144f04da245112562f5d7787b3744f31cda11681d959237a12125efd3",
        "80203e8d90e5cc2095a0accfae5c0babf3614534563ff35548c4d0f1aeacf4ff")
R184="465e78d6c2f9c5127c3b947617815e5c5ddf88dea6ee8a2adb184626e7e55493"


def exact_pair(source,target,sa,ta,ub_donor,ub_rom,ee_donor,ee_rom):
    sf,tf=flash(source),flash(target)
    require(tuple(map(digest,(sf,sa,tf,ta)))==PINS,"exact paused source and target mirrors required")
    su,te=(guest_plan(world,donor,runtime,snap,after,expected_before_sha=digest(snap),
                     expected_after_sha=digest(after))
           for world,donor,runtime,snap,after in (("unbound",ub_donor,ub_rom,source,sa),
                                                  ("emerald",ee_donor,ee_rom,target,ta)))
    return su,te


def receipts(prior,source,target,sa,ta,ub_donor,ub_rom,ee_donor,ee_rom,su,te):
    require(digest(prior)==R184,"source identity requires exact prior diagnostic evidence")
    p=_read(prior)
    require(exact_pair(source,target,sa,ta,ub_donor,ub_rom,ee_donor,ee_rom)==(su,te),
            "actual paired native stage differs from independent projection")
    a,b=(read_ub("unbound",ub_donor,x) for x in (flash(source),sa))
    c,d=map(lambda x:read_ee(ee_donor,x),(flash(target),ta))
    key=p["uid"]
    require(uid(a.boxes[0])==key and not any(b.boxes[0]) and a.boxes[1:]==b.boxes[1:] and
            a.party==b.party and a.pockets==b.pockets and capture("unbound",ub_donor,sa)==((),()),
            "source release altered unrelated native custody")
    require(not c.pc.boxed and len(c.party)==2 and uid(c.party[1])==key and d.party==c.party[:1]
            and d.pc.boxed==((49,c.party[1][:80]),) and c.local==d.local and not d.shared,
            "target packed-to-expanded custody differs")
    local_ub={uid(x) for x in (*b.party,*b.boxes) if any(x)}
    require(uid(d.party[0]) not in local_ub and key not in local_ub,"cross-world local custody collision")
    owner=dict(schema="xgba-r188-paired-diagnostic-v1",scope="single reviewed boxed Cyndaquil",
               origin_evidence=digest(prior),canonical=p["canonical"],uid=key,
               local={"unbound":sorted(local_ub),"emerald":[uid(d.party[0])]},
               bag={"unbound":[],"emerald":d.local})
    old=_wire(dict(owner,generation=1,active="unbound",position=["box",0],
                   native={"unbound":flash(source).hex(),"emerald":flash(target).hex()}))
    new=_wire(dict(owner,generation=2,active="emerald",position=["box",49],
                   native={"unbound":sa.hex(),"emerald":ta.hex()},
                   staged={"unbound":digest(su),"emerald":digest(te)}))
    return old,new


def publish(path,old,new):
    path=Path(path);pending=path.with_suffix(".pending")
    require(not path.exists() and not path.is_symlink(),"new isolated owner path only")
    durable_write(path,old);durable_write(pending,new)
    require(path.read_bytes()==old and pending.read_bytes()==new,"isolated receipt changed")
    os.replace(pending,path)
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return digest(new)

def finalized(owner,arrived,saved,cold,departure,dormant,ee_donor,ee_rom):
    require(digest(owner)=="e204924ec581a0f6881e10eec0021daa3e960569d1d28404e116843b0072b9ad",
            "unexpected isolated native route owner")
    d=json.loads(owner,object_pairs_hook=_unique);p=d["payload"]
    require(set(d)=={"payload","sha256"} and d["sha256"]==digest(stable(p)) and
            p["active"]=="emerald" and p["generation"]==2 and p["position"]==["box",49],
            "isolated owner topology differs")
    require(departure==dormant and flash(dormant).hex()==p["native"]["unbound"] and
            flash(arrived).hex()==p["native"]["emerald"], "paired native arrival mirrors changed")
    fs=flash(saved)
    require(flash(cold)==fs and digest(fs)=="9bad7f92f391b3f6d6704ec551830580a8293f862d7e4441015193b7fe9545c6",
            "ordinary save or independent cold result differs")
    a=read_ee(ee_donor,flash(arrived));b=read_ee(ee_donor,fs)
    require((a.generation,b.generation)==(1,2) and a.party==b.party and a.storage==b.storage
            and a.pockets==b.pockets and len(b.pc.boxed)==1 and b.pc.boxed[0][0]==49
            and uid(b.pc.boxed[0][1])==p["uid"],"native ordinary Save changed shared card or unrelated custody")
    for r in (arrived,saved,cold):
        f=flash(r)
        require(guest_plan("emerald",ee_donor,ee_rom,r,f,expected_before_sha=digest(r),
                           expected_after_sha=digest(f))==r,"native party/PC/bag alias check failed")
    return _wire(dict(p,generation=3,native_host_generation=2,previous_receipt=digest(owner),
                      native={**p["native"],"emerald":fs.hex()},cold_snapshot=digest(cold)))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("plan","publish"))
    for label in ("source","target","source_after","target_after","ub_donor","ub_runtime","ee_donor","ee_runtime","first","second"):
        parser.add_argument(label,type=Path)
    parser.add_argument("--prior",type=Path);parser.add_argument("--owner",type=Path)
    args=parser.parse_args()
    inputs=tuple(getattr(args,k).read_bytes() for k in
                  ("source","target","source_after","target_after","ub_donor","ub_runtime","ee_donor","ee_runtime"))
    if args.mode=="plan":
        for file,image in zip((args.first,args.second),exact_pair(*inputs)):
            _exclusive(file,image);print(digest(image))
    else:
        require(args.prior is not None and args.owner is not None,"exact prior and new owner path required")
        a,b=receipts(args.prior.read_bytes(),*inputs,args.first.read_bytes(),args.second.read_bytes())
        print(publish(args.owner,a,b))
