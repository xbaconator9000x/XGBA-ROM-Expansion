"""Private continuous Ghost Grey→RR native phonebox boarding, fade and exit.
Reuses the exact R61 pair catalogue; no copyrighted donor bytes are bundled.
"""
import argparse,struct
from pathlib import Path
from xgba_rr_resident_showcase import *
from xgba_tardis_radical_red_fixture import build as box
from xgba_tardis_radical_red_return import build as ret,request as ret_req
from xgba_tardis_binary_guest_direct import build as direct,request as direct_req
from xgba_tardis_walk_entry import code,menu
from xgba_rr_foreign_icon import extract_icon,bind_icon

TOWN_SEED='a5c6e5e103e671dd1b079c07653393ece10e8932429d30769dc2fbd150d1c2d2'

def walk(raw,current,x,y,req,static_id,tc):
    out=bytearray(raw);free=0x1fff000;asm,syms=code(tc,0x020370d0,free)
    script=menu(BASE+free+len(asm),syms,current,req,x,y,static_id=static_id)
    check(raw[free:free+len(asm+script)]==b'\xff'*len(asm+script),'boarding tail occupied')
    ep=u32(raw,0x35061c)-BASE;ob=u32(raw,ep+4)-BASE;off=ob+(raw[ep]-1)*24
    check(struct.unpack_from('<hh',raw,off+4)==(x,y-1),'native phonebox coordinate drift')
    struct.pack_into('<I',out,off+16,BASE+free+len(asm));out[free:free+len(asm+script)]=asm+script
    return bytes(out)

def place(raw,rr,target):
    check(digest(raw)==TOWN_SEED,'exact native Pallet seed required')
    _,s=checked_sections(raw,RR_LAYOUT);q=s[1];o=bytearray(raw)
    check(raw[q:q+6]==bytes.fromhex('14000e000300'),'RR native town coordinate drift')
    check(raw[q+0x8e0:q+0x8e0+120]==rr[0x7341d0:0x7341d0+120],'RR five existing object templates drift')
    ep=u32(target,0x35061c)-BASE;obj=u32(target,ep+4)-BASE
    check(target[ep]==6 and raw[q+0x8e0+120]==6,'RR added native object row drift')
    o[q+0x8e0+120:q+0x8e0+144]=target[obj+120:obj+144]
    put16(o,q+0xff6,checksum(o[q:q+RR_LAYOUT[1][1]]));checked_sections(o,RR_LAYOUT)
    return bytes(o)

def build(h,gg,mono,rr,art,ghost_pallet,native,orig,town,decoder,cat,tc,party_icon=False,foreign_return=None):
    if cat.exists():catalogue=cat/'manifest.json'
    elif party_icon:catalogue=build_shared({**ghost_pages(gg),**mono_pages(mono),**extract_icon(gg)},cat)
    else:catalogue=build_catalog(gg,mono,cat)
    b=direct(ret(box(rr,art),ret_req(tc)),'radical-red',direct_req(tc,6))
    m=bytearray(materialize(rr,catalogue,decoder))
    for i,(x,y) in enumerate(zip(rr,b)):
        if x!=y:
            check(m[i]==x,'overlapping native catalogue and phonebox modifications')
            m[i]=y
    target=avatar(h,walk(m,6,20,14,0x09ffc001,65,tc),'rr')
    if party_icon:target=bind_icon(target,catalogue)
    seed=place(town,rr,target)
    _,s=checked_sections(seed,RR_LAYOUT);q=s[1];o=bytearray(seed)
    prior=target_add(native,orig);_,ps=checked_sections(prior,RR_LAYOUT)
    check(u32(seed,q+0x34)==1,'RR native local party count')
    o[q+0x9c:q+0x100]=seed[q+0x38:q+0x9c]
    o[q+0x38:q+0x9c]=prior[ps[1]+0x38:ps[1]+0x9c]
    struct.pack_into('<I',o,q+0x34,2);put16(o,q+0xff6,checksum(o[q:q+RR_LAYOUT[1][1]]));checked_sections(o,RR_LAYOUT)
    g=avatar(h,walk(ghost_direct(gg,art),3,25,14,0x09fd0001,69,tc),'ghost')
    gs=bytearray(ghost_at_box(ghost_pallet,native))
    _,p=checked_sections(gs,FR_LAYOUT);q=p[1];ep=u32(g,0x35061c)-BASE;obj=u32(g,ep+4)-BASE
    check(gs[q+0x8e0+24:q+0x8e0+40]==g[obj+24:obj+40],'Ghost native saved phonebox template')
    gs[q+0x8e0+40:q+0x8e0+44]=g[obj+40:obj+44]
    put16(gs,q+0xff6,checksum(gs[q:q+FR_LAYOUT[1][1]]));checked_sections(gs,FR_LAYOUT)
    images=[('ghost-cartridge',g),('ghost-native-card-at-box',bytes(gs)),('rr-cartridge',target),('rr-native-town-seed',seed),('rr-proposed-party',bytes(o))]
    if foreign_return is not None:
        from xgba_ghost_foreign_cyndaquil import source_pages,bind,project
        fc,rrsave=foreign_return
        check(party_icon,'full reverse diagnostic requires exact icon-enabled R65 source')
        if not fc.exists():build_shared(source_pages(rr),fc)
        mf=fc/'manifest.json'
        images[0]=('ghost-expanded-cartridge',bind(gg,g,mf))
        images.append(('ghost-proposed-two-party-return',project(bytes(gs),rrsave,gg,mf)))
    return images

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('hns','ghost','monomyth','rr','art','ghost_pallet','ghost_acquired','rrseed','rrtown','decoder','catalog','toolchain','probe'):p.add_argument(n,type=Path)
    p.add_argument('--party-icon',action='store_true');p.add_argument('--foreign-catalogue',type=Path);p.add_argument('--rr-return-save',type=Path);a=p.parse_args()
    check(bool(a.foreign_catalogue)==bool(a.rr_return_save),'both private foreign return inputs required')
    images=build(*(getattr(a,n).read_bytes() for n in ('hns','ghost','monomyth','rr')),a.art,*(getattr(a,n).read_bytes() for n in ('ghost_pallet','ghost_acquired','rrseed','rrtown')),a.decoder,a.catalog,a.toolchain,party_icon=a.party_icon,foreign_return=(a.foreign_catalogue,a.rr_return_save.read_bytes()) if a.foreign_catalogue else None)
    raise SystemExit(run_probe(a.probe,images))
