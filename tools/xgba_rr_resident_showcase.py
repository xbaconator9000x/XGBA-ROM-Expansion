"""Private same-process native Ghost→RR resident transfer showcase.
Authentic source Rowlet standing at reviewed Pallet fixture; target prewarmed
laboratory with a local native test starter held separately in second slot.
Source exact originals are never replaced. Not generalized campaign transfer.
"""
import argparse,struct,subprocess,tempfile,os
from pathlib import Path
from xgba_foreign_rr_battle_diagnostic import *
from xgba_tardis_ghost_grey_direct_mono import build as ghost_direct
from xgba_rr_resident_avatar import avatar

PALLET='0eb8e50081a6b04b3ce2ca5d2b404dc51c259b8f2106a5f0c83e58fc5aec5a5f'
def ghost_at_box(pallet,acquired):
    check(digest(pallet)==PALLET and digest(acquired)==GHOST_SAVE,'exact native Ghost seeds required')
    _,p=checked_sections(pallet,FR_LAYOUT);_,g=checked_sections(acquired,FR_LAYOUT)
    check(pallet[p[0]+10:p[0]+14]==acquired[g[0]+10:g[0]+14],'trainer identity drift')
    check(pallet[p[1]:p[1]+6]==bytes.fromhex('19000e000300') and u32(pallet,p[1]+0x34)==0,'Pallet seed mismatch')
    source=acquired[g[1]+0x38:g[1]+0x9c];check(digest(source)==RECORD,'native Rowlet identity mismatch')
    out=bytearray(pallet);struct.pack_into('<I',out,p[1]+0x34,1);out[p[1]+0x38:p[1]+0x9c]=source
    flag=0xee0+0x828//8;i=1+flag//3968;q=flag%3968
    check(not pallet[p[i]+q]&1 and acquired[g[i]+q]&1,'starter flag mismatch')
    out[p[i]+q]|=1
    for s in (1,i):put16(out,p[s]+0xff6,checksum(out[p[s]:p[s]+FR_LAYOUT[s][1]]))
    checked_sections(out,FR_LAYOUT);return bytes(out)

def target_add(source,rr):
    staged=project_flash(source,rr)
    _,s=checked_sections(rr,RR_LAYOUT);at=s[1]+0x38
    check(rr[at+100:at+200]==bytes(85)+b'\xff'+bytes(14),'fixture second party slot not empty')
    out=bytearray(staged);out[at+100:at+200]=rr[at:at+100];struct.pack_into('<I',out,s[1]+0x34,2)
    put16(out,s[1]+0xff6,checksum(out[s[1]:s[1]+RR_LAYOUT[1][1]]));checked_sections(out,RR_LAYOUT)
    return bytes(out)

def run_probe(probe,images):
    fds=[]
    try:
        for name,data in images:
            fds.append(sealed_memory(name,data))
        cmd=[str(probe),*[f'/proc/self/fd/{f}' for f in fds],*[digest(d) for _,d in images]]
        print('SEALED RESIDENT INPUTS',*[digest(d) for _,d in images],flush=True)
        return subprocess.run(cmd,pass_fds=fds).returncode
    finally:
        for f in fds:os.close(f)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('hns','ghost','monomyth','rr','art','ghost_pallet','ghost_acquired','rrseed','decoder','catalog','probe'):p.add_argument(n,type=Path)
    a=p.parse_args()
    gg=a.ghost.read_bytes();rr=a.rr.read_bytes();hns=a.hns.read_bytes();native=a.ghost_acquired.read_bytes();seed=a.rrseed.read_bytes()
    catalogue=build_catalog(gg,a.monomyth.read_bytes(),a.catalog) if not a.catalog.exists() else a.catalog/'manifest.json'
    ghost_image=avatar(hns,ghost_direct(gg,a.art),'ghost')
    target_image=avatar(hns,materialize(rr,catalogue,a.decoder),'rr')
    raise SystemExit(run_probe(a.probe,[('ghost-cartridge',ghost_image),('ghost-native-rowlet-at-box',ghost_at_box(a.ghost_pallet.read_bytes(),native)),('rr-cartridge',target_image),('rr-native-seed',seed),('rr-proposed-party',target_add(native,seed))]))
