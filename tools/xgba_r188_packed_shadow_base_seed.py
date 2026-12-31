"""Build an isolated Shadow Base seed from exact historical portal and PC evidence."""
import argparse
from pathlib import Path
from xgba_joined_guest_owner import _exclusive
from xgba_general_ub_od_codec import read, rewrite_pc, capture
from xgba_cfru_box_native_receipt import _flash as packed_flash, _native as packed_native
from xgba_cfru_compressed_box import verify_deposit
from xgba_shared_pc_ledger import View, digest, require

PORTAL="1f921d0b94311525fe93b7817b8fbbadb6aa17f90a7b8a0af24e191221e3a7d2"
PC_SEED="f5f953576693ec9c8e3312694153e8155f4021d657acdc2ca41e389003dec11d"
PC_COLD="5fec2712347913ee66fe6d48c1bb7e2e5b999176cab1f7831b9096c39f0f75ad"

def prepare(portal,seed,cold,donor,runtime):
    require(tuple(map(digest,(portal,seed,cold)))==(PORTAL,PC_SEED,PC_COLD),"exact isolated fixtures required")
    p=read("unbound",donor,portal)
    _,cards,_=packed_flash("unbound",seed)
    sf,g,party,pc=packed_native("unbound",cold)
    require(p.party==(cards[0],) and not any(any(x) for x in p.boxes) and
            g==2 and party==(cards[2],) and capture("unbound",donor,sf)==((),()),
            "isolated portal prior/native PC custody differs")
    actual=(pc[4:62],pc[62:120])
    views=tuple(View("unbound",(card,),box) for card,box in zip(cards[:2],actual))
    for card,box,v in zip(cards,actual,views):
        verify_deposit("unbound",runtime,card,box,v)
    keeper=View("unbound",party,None)
    boxes=actual+tuple(bytes(58) for _ in range(418))
    carried=rewrite_pc("unbound",donor,portal,party,boxes,approved_views=(*views,keeper),
                      expected_sha=digest(portal),expected_generation=p.generation)
    observed=read("unbound",donor,carried)
    require(observed.party==party and observed.boxes==boxes and capture("unbound",donor,carried)==((),()),
            "shadow base fixture projection changed unrelated custody")
    cleared=rewrite_pc("unbound",donor,carried,party,(bytes(58),*boxes[1:]),approved_views=(views[0],),
                      expected_sha=digest(carried),expected_generation=p.generation)
    a=read("unbound",donor,cleared)
    require(a.party==party and a.boxes==(bytes(58),*boxes[1:]) and a.pockets==observed.pockets,
            "source release would alter regional custody")
    return carried,cleared

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("portal","seed","cold","donor","runtime","carry","release"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    result=prepare(*(getattr(a,k).read_bytes() for k in ("portal","seed","cold","donor","runtime")))
    for path,image in zip((a.carry,a.release),result):
        _exclusive(path,image);print(digest(image))
