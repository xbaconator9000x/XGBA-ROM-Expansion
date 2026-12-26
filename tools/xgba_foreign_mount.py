"""Linux runtime-only host mount of exact source-bound shared sidecar pages.

Sealed anonymous memory, no filesystem cartridge/Flash projection. The guest
executes a materialized target image at mount, not dynamic per-access lookup.
"""
import argparse,fcntl,json,os,subprocess
from dataclasses import dataclass
from pathlib import Path
from xgba_foreign_ghost_rowlet_pages import TARGETS,SOURCE,PREFIX,check,digest
from xgba_resource_sidecar import iter_resource_chunks
from xgba_shared_species_store import load as load_shared
from xgba_foreign_ghost_fr_diagnostic import project,diagnostic_save,battle_fixture
@dataclass(frozen=True)
class Binding:
    canonical:str
    origin_sha:str
    prefix:str
    target:str
    target_sha:str
    species:int
    move:int
    candidate_sha:str
APPROVED=(Binding('ghost-grey:rowlet',SOURCE,PREFIX,'firered-stock',TARGETS['firered-stock'],252,355,'1e00ca8b1c10702dd82f0e5abb855677bbcb175e69c54a795e243485c4a77c85'),)
def registry(bindings=APPROVED):
    out={};occupied=set()
    for b in bindings:
        key=(b.target_sha,b.canonical)
        slots={(b.target_sha,'species',b.species),(b.target_sha,'move',b.move)}
        check(key not in out and not occupied&slots,'conflicting target binding slot')
        check(TARGETS.get(b.target)==b.target_sha,'unreviewed target profile')
        out[key]=b;occupied.update(slots)
    return out
def resolve(rom,manifest,canonical):
    full_id='ghost-grey.1.0.5.species.0001'
    alias='ghost-grey:rowlet' if canonical==full_id else canonical
    b=registry().get((digest(rom),alias));check(b is not None,'unreviewed canonical/target binding')
    m=load_shared(manifest)
    if canonical==full_id:
        d=json.loads(b''.join(iter_resource_chunks(m,full_id+'.definition.json',256)))
        check(d['canonical_id']==full_id and d['origin']['sha256']==b.origin_sha and d['native_species_id']==1,'canonical definition mismatch')
    def read(key):return b''.join(iter_resource_chunks(m,b.prefix+key,256))
    p=json.loads(read('profile.json'))
    check(p['schema']=='xgba-foreign-species-v1' and p['semantic']==b.canonical and p['origin']['sha256']==b.origin_sha,'canonical origin metadata mismatch')
    if canonical==full_id:
        check(d['base_stats_raw']==read('base-stats.raw').hex() and d['name_raw']==read('name.raw').hex(),'canonical native metadata disagrees with reviewed adapter profile')
    for key,expected in p['resource_sha256'].items():check(digest(read(key))==expected,'canonical profile resource mismatch')
    check((b.target,b.species,b.move)==('firered-stock',252,355),'unreviewed native execution ABI')
    image=project(rom,manifest,shared=True)
    check(digest(image)==b.candidate_sha,'native materialization digest mismatch')
    return b,image
def sealed_memory(name,data):
    fd=os.memfd_create(name,os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
    try:
        view=memoryview(data)
        while view:
            sent=os.write(fd,view);check(sent>0,'memory projection write failed');view=view[sent:]
        os.lseek(fd,0,os.SEEK_SET)
        # Linux UAPI constants for older Python builds.
        fcntl.fcntl(fd,getattr(fcntl,'F_ADD_SEALS',1033),0x0f)
        check(fcntl.fcntl(fd,getattr(fcntl,'F_GET_SEALS',1034))&0x0f==0x0f,'memory sealing failed')
        return fd
    except BaseException:
        os.close(fd);raise
def launch(executable,rom,manifest,ghost_save,fr_save,canonical,battle=False):
    b,image=resolve(rom,manifest,canonical);flash=diagnostic_save(ghost_save,fr_save)
    if battle:flash=battle_fixture(flash)
    romfd=sealed_memory('xgba-runtime-cartridge',image)
    try:
        flashfd=sealed_memory('xgba-runtime-flash',flash)
        try:
            print(f'RUNTIME MOUNT canonical={canonical} target_sha={b.target_sha} image_sha={digest(image)} flash_sha={digest(flash)} sealed_memory=2',flush=True)
            return subprocess.run([str(executable),f'/proc/self/fd/{romfd}',f'/proc/self/fd/{flashfd}'],pass_fds=(romfd,flashfd),check=False).returncode
        finally:os.close(flashfd)
    finally:os.close(romfd)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('executable','rom','manifest','ghost_save','fr_save'):p.add_argument(key,type=Path)
    p.add_argument('--canonical',default='ghost-grey:rowlet');p.add_argument('--battle',action='store_true');a=p.parse_args()
    raise SystemExit(launch(a.executable,a.rom.read_bytes(),a.manifest,a.ghost_save.read_bytes(),a.fr_save.read_bytes(),a.canonical,a.battle))
