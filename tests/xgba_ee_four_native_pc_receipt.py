"""Validate four actual native mixed-party PC swaps and independent Saves."""
import argparse,json,struct
from pathlib import Path
from xgba_guest_live_plan import guest_plan
from xgba_general_ee_inventory import read_ee
from xgba_joined_guest_owner import flash
from xgba_shared_pc_ledger import digest,require,uid

CASES={"first-journey":(0,""),"regional-key":(9,"-v2"),"machine-policy":(18,"-v2"),"late-fields":(27,"-v2")}
BASE=0x02000000
RAM=0x40000
def active_storage(s,n):
    off=struct.unpack_from("<I",s,RAM+0x51d8)[0]-BASE
    require(0<=off<=RAM-n,"live native PC pointer escapes established ranges")
    return s[off:off+n]

def verify(donor,runtime,root):
    out=[]
    for k,(slot,suffix) in CASES.items():
        d=root/(k+suffix); names=("first-cold","actual-deposit","actual-withdraw","swap-ordinary-save","swap-cold-final")
        start,deposit,withdraw,saved,cold=((d/(a+".bin")).read_bytes() for a in names)
        original,new=flash(start),flash(saved)
        require(flash(deposit)==flash(withdraw)==original and flash(cold)==new and new==(d/"ember-gen4.sav").read_bytes(),
                "native unsaved UI mutated Flash or genuine new Save/cold differs")
        a,b=(read_ee(donor,s) for s in (original,new))
        require((a.generation,b.generation)==(3,4) and a.pockets==b.pockets and len(a.party)==len(b.party)==6,
                "native save bank/party/bag differs")
        deposited,source=a.party[0],dict(a.pc.boxed)[slot]
        require(uid(source)!=uid(deposited) and b.party[:-1]==a.party[1:] and b.party[-1][:80]==source,
                "native swap changed retained records or withdrew different identity")
        boxes=dict(a.pc.boxed);del boxes[slot]
        added=min(i for i in range(30) if i not in dict(a.pc.boxed))
        require(added not in boxes,"fixture collision");boxes[added]=deposited[:80]
        require(b.pc.boxed==tuple(sorted(boxes.items())),"native PC lost or copied unrelated records")
        repaired=bytearray(a.storage)
        for i,c in ((slot,bytes(80)),(added,deposited[:80])):repaired[4+80*i:4+80*(i+1)]=c
        require(b.storage[1:]==repaired[1:],"real PC operation escaped displayed storage slots")
        wa=active_storage(deposit,len(a.storage));wb=active_storage(withdraw,len(a.storage))
        require(wa[4+80*added:4+80*(added+1)]==deposited[:80]
                and wa[4+80*slot:4+80*(slot+1)]==source
                and wb[4+80*slot:4+80*(slot+1)]==bytes(80),"live PC input receipt differs")
        for s,f in ((saved,new),(cold,new)):
            require(guest_plan("emerald",donor,runtime,s,f,expected_before_sha=digest(s),expected_after_sha=digest(f))==s,
                    "grouped native party/PC/5 bag aliases differ")
        out.append({"fixture":k,"deposited_uid":uid(deposited),"deposit_linear_slot":added,"withdrawn_uid":uid(source),
                    "withdraw_linear_slot":slot,"ordinary_bank":[3,4],"ordinary_flash":digest(new),"fresh_cold":digest(cold)})
    require(len({x["deposited_uid"] for x in out})==len({x["withdrawn_uid"] for x in out})==4,
            "grouped actual native swaps were not distinct")
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("donor","runtime","folder"):p.add_argument(k,type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.donor.read_bytes(),a.runtime.read_bytes(),a.folder),sort_keys=True))
