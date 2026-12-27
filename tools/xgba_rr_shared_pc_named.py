"""R105 strict native RR first-box name as *projection* only."""
from dataclasses import replace
from xgba_paged_pc import stage_native,_cache_update,make,MAX_BOXES
from xgba_shared_pc_rr_ghost import RR
from xgba_shared_pc_ledger import read,require,checksum,put16
from xgba_rr_shared_pc_menu import txt
NAME_OFFSET=0x8344
NAME_BYTES=9
DEFAULT_NAME=bytes.fromhex('bce3eca2ff00000000')
NEIGHBOUR_PREFIX=bytes.fromhex('bce3eca2a6ff000000')
NEIGHBOUR_SUFFIX=bytes.fromhex('bce3eca3ff00000000')
def box_name(page):
    require(type(page)==int and 0<=page<MAX_BOXES,'invalid logical box name')
    return txt(f'Box{page+1}$').ljust(NAME_BYTES,b'\0')
def _name(s,profile,prepared,rom,snapshot,*,world=RR,width=58,prefix=NEIGHBOUR_PREFIX,suffix=NEIGHBOUR_SUFFIX):
    require(profile.world==world and profile.slots==30 and profile.width==width,'unreviewed box label profile')
    c=s.cache(world);require(c is not None,'missing native label cache')
    old=snapshot.storage[NAME_OFFSET:NAME_OFFSET+NAME_BYTES]
    require(old==box_name(c.page),'native first box label not expected projection')
    st=snapshot.storage
    require(st[NAME_OFFSET-NAME_BYTES:NAME_OFFSET]==prefix and
            st[NAME_OFFSET+NAME_BYTES:NAME_OFFSET+2*NAME_BYTES]==suffix,'native name neighbours drift')
    want=box_name(prepared.window.page);raw=bytearray(prepared.staged)
    off=0
    for sid in range(5,14):
        n=profile.layout[sid][1]
        if off<=NAME_OFFSET and NAME_OFFSET+NAME_BYTES<=off+n:
            pos=snapshot.sections[sid]+NAME_OFFSET-off
            require(raw[pos:pos+NAME_BYTES]==old,'base projection changed native name')
            raw[pos:pos+NAME_BYTES]=want
            at=snapshot.sections[sid];put16(raw,at+0xff6,checksum(raw[at:at+n]))
            break
        off+=n
    else:raise ValueError('native name spans unexpected sectors')
    after=read(profile,rom,bytes(raw));before=read(profile,rom,prepared.staged)
    require(after.storage==before.storage[:NAME_OFFSET]+want+before.storage[NAME_OFFSET+NAME_BYTES:]
            and after.party==before.party and after.boxed==before.boxed,'native label changed ownership or unrelated metadata')
    return replace(prepared,staged=bytes(raw))
def named_stage(s,profile,page,bindings,rom,snapshot):
    return _name(s,profile,stage_native(s,profile,page,bindings,rom,snapshot),rom,snapshot)
def named_commit(s,profile,prepared,bindings,rom,before,after,*,stage=named_stage):
    require(prepared==stage(s,profile,prepared.window.page,bindings,rom,before),'stale named page prepare')
    require(read(profile,rom,after.flash)==after and after.flash==prepared.staged,'native named page readback differs')
    out=make(profile.world,s.generation+1,s.boxes,s.entries,bindings,s.caches)
    return _cache_update(out,profile,prepared.window,after,prepared.window.native,bindings)
