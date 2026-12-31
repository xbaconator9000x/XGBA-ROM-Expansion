"""Exact diagnostic FR→UB transfer evidence for a six-party mixed fixture."""
from pathlib import Path
import argparse,json,os,struct
from xgba_general_fr_codec import read_fr
from xgba_general_ub_od_codec import read as read_ub
from xgba_guest_live_plan import guest_plan
from xgba_joined_guest_owner import flash
from xgba_seven_native_bag import stage as bag_stage,capture
from xgba_shared_pc_ledger import digest,require,uid,checksum,put16
from xgba_tardis_fr_roster import FR_LAYOUT
from xgba_cfru_compressed_box import decode_box
from regional_bag import RegionalLedger
from xgba_paged_pc import stable
from xgba_fr_mixed_fixture import write_once
from xgba_seven_world_admission import PROFILES

FR="firered";UB="unbound";FIXTURE="first-journey"
FR_PIN="cdeed307a5146fa439367a4b087a704e6dcd78c8f92c2e3f10a16827380382d9"
UB_PIN="718e5a6ddac3c4c604db04ac0c695fdd38c9ccbc3f061dcee4fa06665c7531e7"
CANON=(("item:POKE_BALL","single-use",2),("item:POTION","single-use",2))
BOXED_UID="1900006c62c01e66"

def inputs(manifest,stash):
    carts={};raws={};buckets={}
    for w,o in manifest.items():
        d,r=(Path(z).read_bytes() for z in o["carts"])
        f=(stash/(w+"-"+FIXTURE+".sav")).read_bytes()
        carts[w]=(d,r);raws[w]=f
        buckets[w]=capture(w,d,r,f)[-1]
    require(set(carts)==set(PROFILES) and digest(raws[FR])==FR_PIN and digest(raws[UB])==UB_PIN,
            "wrong exact new origin-OT fixture")
    return carts,raws,tuple(sorted(buckets.items()))

def seed(carts,raws,buckets):
    f=raws[FR];d,r=carts[FR]
    n=read_fr(d,f)
    a,v,e=bag_stage(FR,d,r,f,RegionalLedger(CANON,buckets,FR,1),
                    expected_sha=digest(f),expected_generation=n.generation)
    require(v==CANON and not e and a!=f,"exact synthetic source bag seed required")
    return a

def calculate(carts,raws,buckets,src,dst):
    df,rf=carts[FR];du,ru=carts[UB]
    fs,fu=map(flash,(src,dst))
    require(fs==seed(carts,raws,buckets) and fu==raws[UB],"actual native source/target bank lineage differs")
    a=read_fr(df,fs);b=read_ub(UB,du,fu)
    require(len(a.snapshot.party)==len(b.party)==6 and tuple(map(uid,a.snapshot.party))==tuple(map(uid,b.party)),
            "mixed six-member native roster identities disagree")
    src_box=dict(a.snapshot.boxed);aa=src_box[0];bb=b.boxes[0]
    require(uid(aa)==uid(bb)==BOXED_UID and decode_box(UB,du,bb).identity==BOXED_UID,
            "exact native target 58-byte box view identity differs")
    k=a.snapshot.sections[5];out=bytearray(fs)
    require(out[k+4:k+84]==aa,"source native box alias not at physical slot zero")
    out[k+4:k+84]=bytes(80);put16(out,k+0xff6,checksum(out[k:k+FR_LAYOUT[5][1]]))
    f2=bytes(out);e=read_fr(df,f2)
    require(e.snapshot.party==a.snapshot.party and e.pockets==a.pockets and e.generation==a.generation and
            e.snapshot.boxed==tuple((i,c) for i,c in a.snapshot.boxed if i) and
            e.snapshot.storage[:4]+e.snapshot.storage[84:]==a.snapshot.storage[:4]+a.snapshot.storage[84:],
            "source native boxed departure changed unrelated custodies")
    u2,vis,esc=bag_stage(UB,du,ru,fu,RegionalLedger(CANON,buckets,UB,2),
                         expected_sha=digest(fu),expected_generation=b.generation)
    require(vis==(("item:POTION","single-use",2),) and esc==(("item:POKE_BALL","single-use",2),),
            "target Potion projection or Ball escrow differs")
    sp=guest_plan(FR,df,rf,src,f2,expected_before_sha=digest(src),expected_after_sha=digest(f2))
    tp=guest_plan(UB,du,ru,dst,u2,expected_before_sha=digest(dst),expected_after_sha=digest(u2))
    return sp,tp,{"mode":"isolated-fixture-only","active":UB,"generation":2,
                  "source_runtime":digest(rf),"target_runtime":digest(ru),"source_original_snapshot":digest(src),
                  "target_original_snapshot":digest(dst),"source_stage":digest(sp),"target_stage":digest(tp),
                  "source_flash":digest(f2),"target_flash":digest(u2),"party_uids":tuple(map(uid,b.party)),
                  "portable_box_uid":BOXED_UID,"native_visible":vis,"escrow":esc,"regional":buckets}

def line_receipt(carts,raws,buckets,folder):
    names=("fr-request","ub-frozen","fr-staged","ub-staged","fr-departure","fr-dormant",
           "ub-arrival","unbound-native-after-save","unbound-fresh-cold")
    src,dst,ss,ts,depart,dormant,arrive,saved,cold=((folder/(n+".bin")).read_bytes() for n in names)
    s,t,w=calculate(carts,raws,buckets,src,dst)
    owner=(folder/"isolated-owner-receipt.json").read_bytes()
    receipt=json.loads(owner)
    require(ss==s and ts==t and depart==dormant and flash(depart)==flash(ss) and flash(arrive)==flash(ts)
            and receipt=={"payload":json.loads(stable(w)),"sha256":digest(stable(w))},
            "paired native guard, resident departure, or actual isolated owner receipt differs")
    du,ru=carts[UB]; fu=flash(arrive); fs=flash(saved)
    before=read_ub(UB,du,fu); after=read_ub(UB,du,fs)
    require(digest(fs)=="65d62365d4f8a1e72cb752a77fbec7b1483ffc341294e23ce2cc3351a18a492b"
            and fs==flash(cold)==(folder/"unbound-gen2.sav").read_bytes()
            and (before.generation,after.generation)==(1,2) and before.party==after.party
            and before.boxes==after.boxes and before.pockets==after.pockets,"ordinary Unbound Save/Continue differs")
    for snap in (arrive,saved,cold):
        f=flash(snap)
        require(guest_plan(UB,du,ru,snap,f,expected_before_sha=digest(snap),
                           expected_after_sha=digest(f))==snap,"full native native aliases differ after mixed route")
    return dict(route="firered->unbound",owner=digest(owner),party=w["party_uids"],
                native_box=w["portable_box_uid"],ordinary_native_bank=[1,2],saved_flash=digest(fs),
                cold=digest(cold),visible=w["native_visible"],escrow=w["escrow"],
                scope="actual one mixed native route; no all-world owner or gameplay itinerary claim")

def main(a):
    c,r,b=inputs(json.loads(a.manifest.read_bytes()),a.stash); p=a.folder
    if a.mode=="verify":
        print(json.dumps(line_receipt(c,r,b,p),sort_keys=True));return
    if a.mode=="seed":
        write_once(p/"fr-diagnostic-seeded.sav",seed(c,r,b));return
    src,dst=((p/name).read_bytes() for name in ("fr-request.bin","ub-frozen.bin"))
    s,t,receipt=calculate(c,r,b,src,dst)
    if a.mode=="stage":
        write_once(p/"fr-projection.bin",s);write_once(p/"ub-projection.bin",t)
        return
    require((p/"fr-staged.bin").read_bytes()==s and (p/"ub-staged.bin").read_bytes()==t,
            "independent native stage readback differs")
    require(not (p/"isolated-owner-receipt.json").exists(),"receipt already committed")
    payload=stable(receipt);data=stable({"payload":receipt,"sha256":digest(payload)})+b"\n"
    write_once(p/"isolated-owner-receipt.json",data)
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    print(digest(data))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("seed","stage","publish","verify"))
    for x in ("manifest","stash","folder"):p.add_argument(x,type=Path)
    main(p.parse_args())
