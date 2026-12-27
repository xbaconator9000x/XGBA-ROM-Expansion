"""Exact owner-input-only Rowlet PC/bag resident pair for the R89 witness.

Uses only the verified Ghost Rowlet origin, original RR donor, H&S Gold and
approved phonebox artwork. No Monomyth dependency, no changed stock rival,
no replacement for the existing full R80 candidate or its pin.
"""
import argparse
from pathlib import Path
from xgba_rr_resident_town import (ghost_pages,extract_icon,build_shared,materialize,direct,ret,box,ret_req,direct_req,avatar,walk,ghost_direct,check,digest)
from xgba_rr_foreign_icon import bind_icon,ROWLET_ONLY_TARGET
from xgba_ghost_foreign_cyndaquil import source_pages,bind
from xgba_ghost_foreign_evolution import evolution_pages,bind_evolution
from xgba_tardis_pair_bag_live import RR_ROWLET_ONLY_ROM

def build(hns,ghost,rr,art,toolchain,out):
    out.mkdir(mode=0o700,exist_ok=False)
    catalogue=build_shared({**ghost_pages(ghost),**extract_icon(ghost)},out/'rowlet-catalogue')
    rows=bytearray(materialize(rr,catalogue,None,include_monomyth=False))
    native=direct(ret(box(rr,art),ret_req(toolchain)),'radical-red',direct_req(toolchain,6))
    for i,(a,b) in enumerate(zip(rr,native)):
        if a!=b:
            check(rows[i]==a,'Rowlet and native phonebox allocation overlap')
            rows[i]=b
    target=avatar(hns,walk(rows,6,20,14,0x09ffc001,65,toolchain),'rr')
    check(digest(target)==ROWLET_ONLY_TARGET,'Scoped RR pre-icon build drift')
    target=bind_icon(target,catalogue)
    check(digest(target)==RR_ROWLET_ONLY_ROM,'Scoped RR final exact build drift')
    g=avatar(hns,walk(ghost_direct(ghost,art),3,25,14,0x09fd0001,69,toolchain),'ghost')
    g=bind(ghost,g,build_shared(source_pages(rr),out/'cyndaquil-catalogue'))
    g=bind_evolution(ghost,g,build_shared(evolution_pages(rr),out/'evolution-catalogue'))
    check(digest(g)=='3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4','Existing guarded Ghost build drift')
    for name,data in (('rr-scoped.gba',target),('gg-guarded.gba',g)):
        with (out/name).open('xb') as f:f.write(data)
        print(name,digest(data))
    return target,g

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('hns','ghost','rr','art','toolchain','out'):p.add_argument(k,type=Path)
    a=p.parse_args();build(a.hns.read_bytes(),a.ghost.read_bytes(),a.rr.read_bytes(),a.art,a.toolchain,a.out)
