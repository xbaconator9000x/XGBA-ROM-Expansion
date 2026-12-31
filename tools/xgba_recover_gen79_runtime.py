"""Recover the exact three mounted Gen79 cartridges from authorized local inputs.
No download, no supplied assets, no owner modification, no transfer claim.
"""
import argparse, gzip, hashlib, json, struct, subprocess
from pathlib import Path
from xgba_shared_pc_ledger import digest, require, read

OWNER='ce8ac6405a25ad6a9f893f5b4513f2918427f0fcb997db67ea52a56d6bd2e71f'
DELTA='8edb89f69d39e2b6bce94196e93c4b9526ddd764d7257ee0a417e460459225d3'
ART='867036bd7e2564d8e412ab6283a0761f9e9efb3c95233d789f6fbd2be9732612'
CORE='1ebfd9fe60ead75a5f949b617775a38febffd0cc13ac4f0eef14ab9cc1b6602f'
CARTS={
 'heart-soul': ['cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191','85d31bba501726e953a278b48c5d4902ab73ba3992c6270e510e79e75d88c15f'],
 'ghost-grey': ['2acb9cfc6e31400a6fe254cb2f0f061e9e997849a647c39a77cd0e897b2e965c','0322c48dc6b29981edbe02f631194e4fcc194dc56ae426961888f82377157677'],
 'radical-red': ['679d112cdfe699c2793d82c7e7999ac9dfca9e222ad5a85d4f8f1e457cd0283f','05155a60c4119d8b9705945d7235d47d736825d5426470212e233bd36ad6e232']}

def checked(path,sha):
    raw=Path(path).read_bytes()
    require(digest(raw)==sha, 'exact input mismatch: '+Path(path).name)
    return raw

def owner(path):
    raw=gzip.decompress(Path(path).read_bytes())
    require(digest(raw)==OWNER,'not exact Gen79 authority')
    p=json.loads(raw)['payload']; s=p['store']['payload']
    require(p['carts']==CARTS and s['generation']==79 and s['active']=='heart-soul','owner cartridge/generation drift')
    for c in s['caches']:
        require(digest(bytes.fromhex(p['flashes'][c['world']]))==c['flash_sha'],'cache Flash differs')
    return p

def build(hns,ghost,rr,delta,art,toolchain,decoder,out):
    from xgba_hns_foreign_rowlet import bind,pages,PREPARED_ROM,PREPARED_CANDIDATE
    from xgba_shared_species_store import build as pack
    from xgba_hns_prepared_portal import build as portal,PORTAL_CANDIDATE
    from xgba_common_hns_spiritle_mount import spiritle_pages,materialize_spiritle,HNS_SPIRITLE_MOUNT,SPIRITLE_PACK
    from xgba_hns_sidecar_move_name import materialize_name_repair
    from xgba_r89_joint_pc_profile import build as base_pair
    from xgba_ghost_shared_pc_numeric import build as ghost_numeric
    from xgba_common_ghost_species_mount import source_pages,materialize as common_mount,DECODER_SHA
    from xgba_rr_shared_pc_numeric import build_numeric
    from xgba_common_rr_spiritle_mount import materialize_rr_spiritle
    h=checked(hns,CARTS['heart-soul'][0]); g=checked(ghost,CARTS['ghost-grey'][0]); r=checked(rr,CARTS['radical-red'][0]);checked(delta,DELTA);checked(art,ART);checked(decoder,DECODER_SHA)
    out=Path(out).resolve();out.mkdir(mode=0o700,exist_ok=False)
    prep=out/'hns-prepared.gba'
    subprocess.run(['zstd','-d','--long=27','-D',str(Path(hns).resolve()),str(Path(delta).resolve()),'-o',str(prep)],check=True)
    v=bind(checked(prep,PREPARED_ROM),g,pack(pages(g),out/'ghost-rowlet-pack'),prepared=True)
    require(digest(v)==PREPARED_CANDIDATE,'prepared Rowlet drift')
    w=portal(v,toolchain);require(digest(w)==PORTAL_CANDIDATE,'prepared portal drift')
    sp=pack(spiritle_pages(g),out/'spiritle-pack')
    z,receipt=materialize_spiritle(g,w,sp);require(digest(z)==HNS_SPIRITLE_MOUNT and receipt['manifest_sha']==SPIRITLE_PACK,'Spiritle mount drift')
    h_final=materialize_name_repair(z)
    r_base,g_base=base_pair(h,g,r,Path(art),Path(toolchain),out/'r89-pair')
    cm=pack(source_pages(h),out/'hns-chikorita-pack')
    g_final,_=common_mount(h,g,ghost_numeric(g_base),cm,decoder)
    r_final,_=materialize_rr_spiritle(g,build_numeric(r_base),sp)
    for k,raw in [('heart-soul',h_final),('ghost-grey',g_final),('radical-red',r_final)]:
        require(digest(raw)==CARTS[k][1],'mounted cartridge drift '+k)
        (out/(k+'-gen79.gba')).write_bytes(raw)
    return out

def cold(owner_path,core,originals,runtime,out):
    from xgba_shared_pc_hns_fr import profiles as hprofiles
    from xgba_shared_pc_rr_ghost import profiles as gprofiles
    from xgba_rr_held_xp_battle import NativeSession,BOOT
    p=owner(owner_path);checked(core,CORE)
    profiles={**hprofiles(),**gprofiles()};runtime=Path(runtime);out=Path(out);out.mkdir(mode=0o700,exist_ok=False)
    drives={'heart-soul':'-1000 s8 -90 a8 -180 a8 -200 a8 -240','ghost-grey':'-300 s1 -30 a1 -180 a8 -600 a12 -600 b6 -100','radical-red':BOOT}
    report={}
    for k,pair in CARTS.items():
        original=checked(originals[k],pair[0]); rom=checked(runtime/(k+'-gen79.gba'),pair[1]);flash=bytes.fromhex(p['flashes'][k]);snap=read(profiles[k],original,flash)
        sess=NativeSession(core,rom,flash)
        try:
            sess.drive(drives[k]); hs=k=='heart-soul'; count=sess.ram(0x020342a4 if hs else 0x02024029,1)[0];party=sess.ram(0x02034764 if hs else 0x02024284,count*100)
            pc=struct.unpack('<I',sess.ram(0x030041dc if hs else 0x03005010,4))[0]; storage=sess.ram(pc,len(snap.storage))
            require(count==len(snap.party) and party==b''.join(snap.party) and storage==snap.storage and sess.flash()==flash,'native cold projection mismatch '+k)
            sess.shot(out/(k+'-cold.png'));(out/(k+'-cold.sav')).write_bytes(sess.flash())
            report[k]=dict(original=pair[0],runtime=pair[1],flash=digest(flash),native_generation=snap.generation,party_count=count,native_party=digest(party),storage=digest(storage),boxed_slots=[i for i,_ in snap.boxed],cold_flash_exact=True)
        finally:sess.close()
    (out/'receipt.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('hns','ghost','rr','delta','art','toolchain','decoder','out'):p.add_argument(k,type=Path)
    p.add_argument('--owner',type=Path);p.add_argument('--core',type=Path)
    a=p.parse_args();require(bool(a.owner)==bool(a.core),'owner and core required together')
    if a.owner:owner(a.owner)
    result=build(a.hns,a.ghost,a.rr,a.delta,a.art,a.toolchain,a.decoder,a.out)
    if a.owner:cold(a.owner,a.core,dict(zip(CARTS,[a.hns,a.ghost,a.rr])),result,result/'cold')
