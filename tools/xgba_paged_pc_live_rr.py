"""R101 narrow paused same-core native RR PC page command.

One exact previously reviewed RR cartridge and PC-facing field snapshot.
The player must close native PC/menu before the trusted host requests page
switch; reopen PC normally to see it. No in-game selector/UI hook yet.
"""
import struct
from dataclasses import dataclass
from xgba_paged_pc import (state_hash,stage_native,commit_page,DurabilityUncertain)
from xgba_shared_pc_ledger import read,digest,require
from xgba_shared_pc_live import Aliases,plan,apply_bytes
from xgba_shared_pc_rr_ghost import RR,profiles
from xgba_paged_pc_accept import RR_CART

FIELD_LCD='8abc47bef9823e378a19c4e76bfce871a193480731a394e17c5a5fb9cf70ad71'
FIELD_CB=bytes.fromhex('35650508b5650508')
FIELD_COORDS=bytes.fromhex('0b0002000504') # Viridian PC-facing x11,y2,map group5/map4
PC_BYTES=33744
RAM_BASE=0x02000000
RAM_BYTES=0x40000

@dataclass(frozen=True)
class Request:
    generation:int
    owner_sha:str
    native_sha:str
    page:int

def issue(s,bindings,page,*,world=RR):
    require(s.active==world and type(page)==int and page>=0,'unsupported PC page request')
    c=s.cache(world);require(c is not None,'missing reviewed native PC cache')
    return Request(s.generation,state_hash(s,bindings),c.flash_sha,page)

class FatalPageCommit(RuntimeError):pass

def field_aliases(session,cartridge,*,cartridge_pin=None):
    """Exact observed native field witness; callback pair *alone* is unsafe.

    PC start-menu dialogue can use the same callback pair. Require the known
    complete stable field LCD as additional evidence, idle input and exact
    PC-facing map/coordinates. Not a generic field detector.
    """
    require(digest(cartridge)==(cartridge_pin or RR_CART) and session.buf.raw[:len(cartridge)]==cartridge,
            'wrong exact resident RR cartridge')
    require(session.key_id==0 and session.ram(0x030030f0,8)==FIELD_CB and session.lcd_hash()==FIELD_LCD,
            'native PC/menu/script not closed at reviewed safe field')
    sb,pc=struct.unpack('<II',session.ram(0x03005008,4)+session.ram(0x03005010,4))
    aliases=Aliases(sb,pc)
    require(session.ram(sb,6)==FIELD_COORDS,'wrong native PC-facing field coordinates')
    return aliases

def _write_flash(session,raw):
    if hasattr(session,"pc_write_flash"):
        session.pc_write_flash(raw);return
    ptr,n=session.lib.retro_get_memory_data(0),session.lib.retro_get_memory_size(0)
    require(ptr and n==len(raw)==0x20000,'resident Flash geometry')
    session.C.memmove(ptr,raw,n)

def _write_ram_changes(session,changes,reverse=False):
    direct=hasattr(session,"pc_compare_byte")
    ptr,n=(None,len(session.ram(RAM_BASE,RAM_BYTES))) if direct else session.memory[RAM_BASE]
    require(n==RAM_BYTES,'resident EWRAM geometry')
    for c in changes:
        require(RAM_BASE<=c.address<RAM_BASE+n,'resident write outside EWRAM')
        expected,want=(c.after,c.before) if reverse else (c.before,c.after)
        at=c.address-RAM_BASE
        # rollback may encounter bytes never written by a partial apply;
        # any unrelated value is an unsafe third-party mutation, not repaired.
        actual=session.ram(c.address,1)[0]
        if reverse and actual==want:continue
        require(actual==expected,'stale/unexplained native PC change')
        if direct:session.pc_compare_byte(c.address,expected,want)
        else:session.C.memmove(ptr+at,bytes([want]),1)

@dataclass(frozen=True)
class PreparedPage:
    aliases: object
    original_flash: bytes
    ram: bytes
    after: object
    live_plan: object
    candidate: bytes
    next_store: object

def prepare_page(s,bindings,request,original_rom,cartridge,session,*,gate=field_aliases,stage=stage_native,commit=commit_page,profile=None):
    """Pure reviewed native page plan. The caller must hold the frozen core."""
    profile=profile or profiles()[RR]
    require(type(request)==Request and request==issue(s,bindings,request.page,world=profile.world),
            'stale/altered PC page request')
    aliases=gate(session,cartridge)
    original_flash=session.flash()
    require(digest(original_flash)==request.native_sha,'unreconciled or stale native Flash')
    before=read(profile,original_rom,original_flash)
    prepared=stage(s,profile,request.page,bindings,original_rom,before)
    after=read(profile,original_rom,prepared.staged)
    require(before.generation==after.generation and before.party==after.party and before.sections==after.sections,
            'page change may not alter party or generation')
    # Guard the entire native party/saveblock section and all unrelated Flash.
    # R77 rewrite permits PC sectors 5..13 plus their own checksums only.
    allowed=set()
    for sid in range(5,14):
        off=before.sections[sid];allowed.update(range(off,off+profile.layout[sid][1]))
        allowed.update((off+0xff6,off+0xff7))
    require(all(x==y or i in allowed for i,(x,y) in enumerate(zip(before.flash,after.flash))),
            'native page Flash write escaped PC sectors')
    ram=session.ram(RAM_BASE,RAM_BYTES)
    lp=plan(before,after,aliases,ram)
    require(all(aliases.pc<=c.address<aliases.pc+PC_BYTES for c in lp.changes),'page change escaped native PC RAM')
    candidate=apply_bytes(lp,ram)
    require(gate(session,cartridge)==aliases and session.flash()==original_flash
            and session.ram(RAM_BASE,RAM_BYTES)==ram,'native page preflight changed')
    next_store=commit(s,profile,prepared,bindings,original_rom,before,after)
    return PreparedPage(aliases,original_flash,ram,after,lp,candidate,next_store)

def execute(s,bindings,request,original_rom,cartridge,session,publish,*,gate=field_aliases,stage=stage_native,commit=commit_page,profile=None,field_witness=FIELD_LCD):
    """Trusted caller stops native execution throughout the transaction.

    Apply only checked PC bytes and native Flash. Verify full exact readback
    before callback publication. On pre-publication failure restore both
    original native memory and Flash; on ambiguous publication stop.
    """
    p=prepare_page(s,bindings,request,original_rom,cartridge,session,
                   gate=gate,stage=stage,commit=commit,profile=profile)
    aliases,original_flash,ram,after,lp,candidate,next_store=(p.aliases,p.original_flash,p.ram,p.after,p.live_plan,p.candidate,p.next_store)
    try:
        _write_flash(session,after.flash)
        _write_ram_changes(session,lp.changes)
        require(session.flash()==after.flash and session.ram(RAM_BASE,RAM_BYTES)==candidate,
                'native page complete readback mismatch')
        require(gate(session,cartridge)==aliases,'native safe boundary changed during commit')
        publish(next_store)  # must publish atomically or raise without commit
    except DurabilityUncertain as e:
        # Store rename already occurred. Rolling back native memory would
        # create a mismatched durable owner. Stop and recover explicitly.
        raise FatalPageCommit('canonical page publication uncertain; stop native core') from e
    except Exception:
        try:
            _write_ram_changes(session,lp.changes,reverse=True)
            _write_flash(session,original_flash)
            require(session.flash()==original_flash and session.ram(RAM_BASE,RAM_BYTES)==ram,
                    'native rollback readback mismatch')
        except Exception as e:raise FatalPageCommit('native page rollback failed; stop native core') from e
        raise
    return next_store,dict(page=request.page,generation=next_store.generation,flash_sha=digest(after.flash),
        whole_ewram_sha=digest(candidate),live_pc_sha=digest(after.storage),native_changes=len(lp.changes),
        native_slots=[i for i,_ in after.boxed],core_restarted=False,field_gate=field_witness)
