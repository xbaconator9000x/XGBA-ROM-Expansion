"""Run four offline inventory projections against each exact resident save.

These are named matrix probes, not the four requested gameplay fixture saves.
No seed leaves memory or becomes the live owner.
"""
import argparse,json
from pathlib import Path
from xgba_seven_native_bag import ADAPTERS,capture,stage,after_native_save,digest
from xgba_seven_world_admission import PROFILES
from xgba_joined_guest_owner import flash
from xgba_shared_pc_ledger import require
from regional_bag import RegionalLedger

CASES=(
 ("medicine-and-ball",("firered","emerald","unbound","odyssey","heart-soul","ghost-grey","radical-red"),
  (("item:POKE_BALL","single-use",2),("item:POTION","single-use",3))),
 ("reusable-vs-consumable",("odyssey","radical-red","heart-soul","unbound","firered","ghost-grey","emerald"),
  (("tm:BULLET_SEED","reusable",1),("tm:BULLET_SEED","single-use",2),("tm:GIGA_DRAIN","reusable",1))),
 ("different-ball-family",("ghost-grey","firered","heart-soul","radical-red","emerald","odyssey","unbound"),
  (("item:GREAT_BALL","single-use",4),("item:MASTER_BALL","single-use",1),("item:ULTRA_BALL","single-use",2))),
 ("mixed-escrow",("unbound","emerald","ghost-grey","odyssey","firered","radical-red","heart-soul"),
  (("item:POTION","single-use",7),("item:SUPER_POTION","single-use",4),("tm:GIGA_DRAIN","reusable",1),("tm:GIGA_DRAIN","single-use",2))),
)
# These exact donor/runtime hashes are additionally checked by each adapter.
SUMS={
 "heart-soul":"54a618ea4570483f000bbd15249381d9e0014034324e5feafa5cd4f647dbf0af",
 "ghost-grey":"0cc3300b696d4bee8550cd655a33d37466bab34e54b3f9d5126d36812f342233",
 "radical-red":"8a317168aab0cef65bbc6cd62bbcc1994b807231e01cef0930b5e9df68958d3b",
 "firered":"308844e90daa1b2093c819996fb2ec4f78c7e5b79efc848c2800af02cd40297c",
 "emerald":"c450c11ccdead4e802e2e9b2ddaeeffc3a3b744396b3f1fe79884e95885e54af",
 "unbound":"b105e96ea7e922cacecec95f7788180703797595061f7d2a37318e5b117902e3",
 "odyssey":"8d5a3bfef6c6f1275f88f35ca1cdb30c6c2e46a54eea27d975255401744d30e5",
}

def run(manifest,images,od_later,ee_r188,ee_r189):
    require(set(manifest)==set(PROFILES)==set(ADAPTERS),"missing complete seven-world input")
    inputs={}
    for w,(dp,rp,*_) in manifest.items():
        d,r=Path(dp).read_bytes(),Path(rp).read_bytes()
        image=(images/(w+"-cold.bin")).read_bytes()
        require(digest(image)==SUMS[w],"wrong genuine seven-resident image")
        f=flash(image);inputs[w]=(d,r,f,capture(w,d,r,f))
    local=tuple(sorted((w,x[-1][-1]) for w,x in inputs.items()))
    out=[]
    for i,(name,route,shared) in enumerate(CASES):
        require(set(route)==set(PROFILES) and len(route)==len(PROFILES),"not seven distinct worlds")
        for w in route:
            d,r,f,n=inputs[w]; ledger=RegionalLedger(shared,local,w,i)
            result,visible,escrow=stage(w,d,r,f,ledger,expected_sha=digest(f),expected_generation=n[0])
            require(set(visible)|set(escrow)==set(shared) and not set(visible)&set(escrow),"canonical bag changed or duplicated")
            out.append(dict(case=name,world=w,generation=n[0],visible=visible,escrow=escrow,local_rows=len(n[-1]),changed=result!=f))
    # A separately verified cold diagnostic has its own Odyssey TM Case.
    # Reuse it as a genuine native-readable witness, not as a gameplay route.
    od_later=od_later.read_bytes()
    require(digest(od_later)=="42e239d7147ceb62e106c033ee6d4c733a5440b90175c0c0166d75a6edda7535","wrong Odyssey gate-open native image")
    d,r,_,_=inputs["odyssey"]; f=flash(od_later); n=capture("odyssey",d,r,f)
    require(("keys",364,1) in n[-1],"Odyssey TM Case missing")
    branch_local=tuple((w,n[-1] if w=="odyssey" else rows) for w,rows in local)
    gate_ledger=RegionalLedger(CASES[1][2],branch_local,"odyssey",4)
    result,seen,held=stage("odyssey",d,r,f,gate_ledger,expected_sha=digest(f),expected_generation=n[0])
    require(("tm:BULLET_SEED","reusable",1) in seen and ("tm:BULLET_SEED","single-use",2) in held
            and ("keys",364,1) in capture("odyssey",d,r,result)[-1],"native gate or TM consumption policy mismatch")
    d,r,_,_=inputs["emerald"];a=ee_r188.read_bytes();b=ee_r189.read_bytes()
    require((digest(a),digest(b))==("39e08ba70ef1d6d46e09d22e24707bc026c32bb939f850bc99164fa648d4c5b0",
            "2e2b8d0b33d3fa859003c202910785dcc2f6a7c9d32bc791715b6d14b699414f"),"wrong native Emerald Save/Continue lineage")
    old,new=flash(a),flash(b); n=capture("emerald",d,r,old)
    ee_local=tuple((w,n[-1] if w=="emerald" else rows) for w,rows in local)
    ee_escrow=RegionalLedger((("tm:BULLET_SEED","reusable",1),),ee_local,"emerald",5)
    updated=after_native_save(ee_escrow,d,r,old,new,expected_generation=5,expected_sha=digest(old))
    require(updated.shared==ee_escrow.shared and updated.buckets==ee_local and updated.generation==6,"real native Save lost gated escrow")
    for raw,bad_gen in ((old,5),(new,4)):
        try:after_native_save(ee_escrow,d,r,old,raw,expected_generation=bad_gen,expected_sha=digest(old))
        except ValueError:pass
        else:raise AssertionError("stale/unsaved native state accepted")
    require(all(not row["visible"] for row in out if row["world"]=="odyssey"),"fresh Odyssey wrongly exposed a gated machine")
    return {"open_odyssey_case":seen,"open_odyssey_escrow":held,"ordinary_emerald_save":[2,3],"mode":"offline bag projection; no fixture saves, native owner changes, or travel", "receipts":out}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("registry",type=Path);p.add_argument("images",type=Path)
    for key in ("od_later","ee_r188","ee_r189"):p.add_argument(key,type=Path)
    a=p.parse_args();print(json.dumps(run(json.loads(a.registry.read_bytes()),a.images,a.od_later,a.ee_r188,a.ee_r189),sort_keys=True))
