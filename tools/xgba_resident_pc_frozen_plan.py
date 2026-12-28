"""Trusted C resident handoff → shared canonical owner, prepare-only.

No native writes or resume. The C snapshot event and the canonical CAS
must both match the arm; origin-only profile cannot be used with MultiOwner.
"""
from dataclasses import dataclass
from types import SimpleNamespace
import struct
import ctypes
from threading import get_ident
from xgba_resident_pc_multi_owner import MultiOwner, RR, GG
from xgba_resident_pc_coordinator import rr, gg
from xgba_paged_pc_live_rr import issue, prepare_page
from xgba_shared_pc_ledger import RAM, FLASH, BASE, digest, require
from xgba_paged_pc import DurabilityUncertain, reconcile_native
from xgba_shared_pc_ledger import read
from xgba_shared_pc_live import plan as live_plan

IWRAM=0x8000
LCD=240*160*3
SIZE=RAM+IWRAM+FLASH+LCD
ARMED=2
READY=3
SAVE_READY=6
RECOVERY_READY=7
PROFILES={RR:(6,1), GG:(3,2)}

@dataclass(frozen=True)
class Event:
    state:int
    route:int
    profile:int
    generation:int
    token:int
    magic:int

@dataclass(frozen=True)
class Arm:
    event:Event
    world:str
    owner_sha:str

@dataclass(frozen=True)
class FrozenPlan:
    event:Event
    owner_sha:str
    snapshot_sha:str
    page:int
    prepared:object

@dataclass(frozen=True)
class FrozenSave:
    event:Event
    owner_sha:str
    snapshot_sha:str
    next_store:object
    flash:bytes

class FrozenSnapshot:
    """Same exact gate interface as a paused native core, immutable copies."""
    def __init__(self,raw,cart):
        require(type(raw)==bytes and len(raw)==SIZE,'bad resident snapshot geometry')
        self._ew=raw[:RAM]
        self._iw=raw[RAM:RAM+IWRAM]
        self._flash=raw[RAM+IWRAM:RAM+IWRAM+FLASH]
        self._lcd=raw[-LCD:]
        self.buf=SimpleNamespace(raw=cart)
        self.key_id=0
    def ram(self,addr,size):
        for base,data in ((BASE,self._ew),(0x03000000,self._iw)):
            if base<=addr and type(size)==int and 0<=size<=len(data) and addr-base+size<=len(data):
                return data[addr-base:addr-base+size]
        raise ValueError('snapshot address outside observed RAM')
    def flash(self):return self._flash
    def lcd_hash(self):return digest(self._lcd)

def _route(s,event):
    require(type(event)==Event and type(event.generation)==int and event.generation>=0 and
            PROFILES.get(s.active)==(event.route,event.profile),'wrong resident selector route/profile')
    return s.active

def arm(owner,event):
    """Only the trusted C ARMED event, with zero token, may pin the owner."""
    require(isinstance(owner,MultiOwner),'multi-world canonical owner required')
    s,_,sha=owner.recover()
    world=_route(s,event)
    require(event.state==ARMED and not event.token and not event.magic,'selector is not armed')
    return Arm(event,world,sha)

def prepare(owner,armed,event,raw):
    """Prepare the exact page from one C READY snapshot; no publication.

    The trusted coordinator must acquire snapshot via xgba_visual_pc_snapshot
    using this event, and later reverify generation and raw snapshot before
    transaction apply. A stale owner or altered snapshot fails closed.
    """
    require(isinstance(owner,MultiOwner) and type(armed)==Arm and armed.event.state==ARMED and not armed.event.token and not armed.event.magic,'missing multi-world selector arm')
    s,flashes,sha=owner.recover()
    world=_route(s,event)
    require(world==armed.world and sha==armed.owner_sha,'stale armed canonical owner')
    require(event.state==READY and (event.route,event.profile,event.generation)==
            (armed.event.route,armed.event.profile,armed.event.generation),'stale or unready native event')
    require(event.magic==0xc105 and (0xb001<=event.token<=0xb3e8 or event.token in (0xbe01,0xbe02)),'invalid native token')
    c=owner.carts[world];p=owner.profiles[world]
    frozen=FrozenSnapshot(raw,c.selector)
    require(frozen.flash()==flashes[world],'unreconciled or changed native Flash')
    owner.verify_bag_snapshot(world,raw)
    require(frozen.ram(0x020370b8,4)==struct.pack('<HH',event.token,event.magic),'snapshot token differs from native event')
    page=(rr.resolve_page if world==RR else gg.resolve)(s,event.token,event.magic)
    stage,commit=(rr.named_stage,rr.named_commit) if world==RR else (gg.named_stage,gg.commit)
    plan=prepare_page(s,owner.bindings,issue(s,owner.bindings,page,world=world),
                      c.original,c.selector,frozen,gate=p.gate,stage=stage,commit=commit,profile=p.native)
    require(plan.next_store.entries==s.entries and plan.next_store.generation==s.generation+1,'page plan changed canonical ownership')
    return FrozenPlan(event,sha,digest(raw),page,plan)


def save_field_aliases(frozen,c,p,current):
    """No-write Save witness for a paired portal-mode session only.

    The fixed PC selector still needs its exact field LCD and coordinates.
    A normal Save can be reconciled elsewhere because its *actual newer*
    native bank is the location authority, and all live aliases are read
    back before canonical publication.
    """
    from xgba_paged_pc_live_rr import FIELD_CB
    from xgba_shared_pc_live import Aliases
    require(digest(c.selector)==p.cart_sha and frozen.buf.raw==c.selector and frozen.key_id==0,
            'wrong paired native Save cartridge')
    require(frozen.ram(0x030030f0,8)==FIELD_CB,'native Save callbacks differ')
    sb,pc=struct.unpack('<II',frozen.ram(0x03005008,4)+frozen.ram(0x03005010,4))
    saved=current.flash[current.sections[1]:current.sections[1]+6]
    x,y,g,num=struct.unpack('<hhBB',saved)
    require(x>=0 and y>=0 and g!=255 and num!=255 and frozen.ram(sb,6)==saved,
            'native Save field position/map differs')
    return Aliases(sb,pc)


def prepare_save(owner,event,raw,expected_sha,*,portal_mode=False):
    """A genuine settled native Save changes the owner, not native bytes."""
    require(isinstance(owner,MultiOwner),'multi-world canonical owner required')
    s,flashes,sha=owner.recover();world=_route(s,event)
    require(sha==expected_sha,'stale native Save owner')
    require(event.state==SAVE_READY and not event.token and not event.magic,
            'native Save is not settled')
    c=owner.carts[world];p=owner.profiles[world];frozen=FrozenSnapshot(raw,c.selector)
    scratch=frozen.ram(0x020370b8,4)
    if portal_mode:
        allowed=(bytes(4),struct.pack('<HH',20 if world==RR else 25,14),struct.pack('<HH',3 if world==RR else 6,14))
        require(scratch in allowed,'native Save overlaps selector token')
    else:require(scratch==bytes(4),'native Save overlaps selector token')
    require(frozen.flash()!=flashes[world],'native Save has no new Flash bytes')
    owner.verify_bag_snapshot(world,raw)
    current=read(p.native,c.original,frozen.flash())
    require(current.generation>s.cache(world).native_generation,'stale native Save generation')
    require(type(portal_mode)==bool and (not portal_mode or owner.shared_bag),
            'paired portal Save requires one joint owner')
    aliases=save_field_aliases(frozen,c,p,current) if portal_mode else p.gate(frozen,c.selector)
    live_plan(current,current,aliases,frozen.ram(BASE,RAM))
    candidate=reconcile_native(s,p.native,owner.bindings,c.original,current,s.generation)
    return FrozenSave(event,sha,digest(raw),candidate,current.flash)

class _CEvent(ctypes.Structure):
    _fields_=[("state",ctypes.c_uint),("route",ctypes.c_uint),("profile",ctypes.c_uint),
              ("generation",ctypes.c_uint64),("token",ctypes.c_uint16),("magic",ctypes.c_uint16)]
    def value(self):return Event(*(getattr(self,k) for k,_ in self._fields_))

class ResidentHandoff:
    """R112 production read-only C ABI on the same session-owning thread.

    The session must already exist; this adapter neither opens cores nor
    steps frames. Poll ARMED to pin ownership, then prepare on READY.
    """
    def __init__(self,library,session,owner):
        require(isinstance(owner,MultiOwner) and session,'live C session and canonical owner required')
        self._thread=get_ident()
        self._session=session
        self._library=library
        self._prepared=None
        self._owner=owner
        self._event=library.xgba_visual_pc_event
        self._snapshot=library.xgba_visual_pc_snapshot
        self._event.argtypes=[ctypes.c_void_p,ctypes.POINTER(_CEvent)]
        self._event.restype=ctypes.c_bool
        self._snapshot.argtypes=[ctypes.c_void_p,ctypes.POINTER(_CEvent),ctypes.POINTER(ctypes.c_uint8),ctypes.c_size_t]
        self._snapshot.restype=ctypes.c_bool
        self._arm=None
        self._last_owner_sha=None
        self._owned_session=False
        self._fault=False
        self._portal_mode=False
        self._portal_departure=None
    @classmethod
    def open_recovered(cls,library,owner,*,portal=False):
        """Cold-mount both exact mirrors from a single durable owner.

        No path is supplied to C and no private save is exported. The
        native boot can refuse unsupported saved locations. Both peers
        stay frozen until the host has re-read their entire snapshots.
        """
        require(isinstance(owner,MultiOwner),'multi-world canonical owner required')
        state,flashes,sha=owner.recover()
        require(type(portal)==bool and (not portal or owner.shared_bag),'portal requires one shared bag owner')
        op=library.xgba_resident_pc_open_portal if portal else library.xgba_resident_pc_open
        close=library.xgba_visual_close
        op.argtypes=[ctypes.c_char_p,ctypes.c_size_t]*4+[ctypes.c_uint,ctypes.c_char_p,ctypes.c_size_t]
        op.restype=ctypes.c_void_p
        close.argtypes=[ctypes.c_void_p];close.restype=None
        r,g=owner.carts[RR].selector,owner.carts[GG].selector
        error=ctypes.create_string_buffer(256)
        session=op(r,len(r),g,len(g),flashes[RR],len(flashes[RR]),flashes[GG],len(flashes[GG]),
                   PROFILES[state.active][0],error,len(error))
        require(session,'paired native cold open refused: '+error.value.decode(errors='replace'))
        try:
            host=cls(library,session,owner)
            host._portal_mode=portal
            host.recover_pair(sha)
            host._owned_session=True
            return host
        except BaseException:
            close(session)
            raise

    def recover_pair(self,expected_sha):
        """Verify the frozen native cold pair, then acknowledge once.

        The lock prevents a second owner publisher from changing the
        receipt during validation and acknowledgement.
        """
        require(get_ident()==self._thread and self._arm is None and self._prepared is None
                and self._last_owner_sha is None,'resident already initialized or wrong thread')
        ce=self._current();event=ce.value()
        require(event.state==RECOVERY_READY and not event.token and not event.magic,'native cold pair not frozen')
        snap=self._library.xgba_resident_pc_recovery_snapshot
        ack=self._library.xgba_resident_pc_recovery_ack
        ptr=ctypes.POINTER(ctypes.c_uint8);ep=ctypes.POINTER(_CEvent)
        snap.argtypes=[ctypes.c_void_p,ep,ctypes.c_uint,ptr,ctypes.c_size_t];snap.restype=ctypes.c_bool
        ack.argtypes=[ctypes.c_void_p,ep,ptr,ptr,ctypes.c_size_t];ack.restype=ctypes.c_bool
        with self._owner._lock():
            state,flashes,sha=self._owner._read()
            require(sha==expected_sha,'stale cold canonical owner')
            _route(state,event)
            pair={}
            for world in (RR,GG):
                c=self._owner.carts[world];p=self._owner.profiles[world]
                raw=(ctypes.c_uint8*SIZE)()
                require(snap(self._session,ctypes.byref(ce),PROFILES[world][0],raw,SIZE)
                        and self._current().value()==event,'cold native snapshot refused or changed')
                frozen=FrozenSnapshot(bytes(raw),c.selector)
                require(frozen.flash()==flashes[world],'cold native mirror differs from owner')
                if not self._portal_mode:require(frozen.ram(0x020370b8,4)==bytes(4),'cold native selector token present')
                native=read(p.native,c.original,frozen.flash())
                if self._portal_mode:
                    from xgba_resident_pc_portal import portal_aliases
                    boarded=world!=state.active
                    self._owner.verify_bag_snapshot(world,bytes(raw),portal=boarded)
                    if boarded:
                        aliases=portal_aliases(self._owner,world,frozen,boarded=True)
                    else:
                        require(frozen.ram(0x020370b8,4)==bytes(4),'cold active native selector scratch present')
                        aliases=save_field_aliases(frozen,c,p,native)
                else:
                    self._owner.verify_bag_snapshot(world,bytes(raw))
                    aliases=p.gate(frozen,c.selector)
                live_plan(native,native,aliases,frozen.ram(BASE,RAM))
                pair[world]=raw
            require(self._current().value()==event and
                    ack(self._session,ctypes.byref(ce),pair[RR],pair[GG],SIZE),
                    'cold pair acknowledgement refused; do not resume')
            self._last_owner_sha=sha
            return sha

    def step_recovered(self,keys=0,frames=1):
        """Drive only through the trusted owner, polling each released frame.

        Stop the batch at a committed PC/Save event so held input cannot
        cross it. A fault never silently advances native state again.
        Returns the latest native ARGB framebuffer, frame count and receipt.
        """
        require(get_ident()==self._thread and self._owned_session and self._session
                and not self._fault,'cold resident host closed, faulted or wrong thread')
        require(type(keys)==int and 0<=keys<=0x3ff and type(frames)==int and 1<=frames<=3600,'invalid native input')
        step=self._library.xgba_visual_step
        step.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_uint,ctypes.POINTER(ctypes.c_uint32),ctypes.c_char_p,ctypes.c_size_t]
        step.restype=ctypes.c_int
        pixels=(ctypes.c_uint32*(240*160))();error=ctypes.create_string_buffer(256)
        try:
            for i in range(frames):
                route=step(self._session,keys,1,pixels,error,len(error))
                require(route==self._current().route and route in (3,6),'native frame refused: '+error.value.decode(errors='replace'))
                if self._portal_mode and self._current().state==8:
                    from xgba_resident_pc_portal import PortalHandoff,record_departure
                    event=self._current().value()
                    _,_,receipt=self._owner.travel_portal(self._last_owner_sha,event,PortalHandoff(self._library,self._session),
                                                         previous_departure=self._portal_departure)
                    self._portal_departure=record_departure(self._owner,event,receipt)
                    self._last_owner_sha=receipt
                    return bytes(pixels),i+1,receipt
                p=self.poll()
                if p is not None:return bytes(pixels),i+1,self.commit(p)
            return bytes(pixels),frames,None
        except BaseException:
            self._fault=True
            raise

    def close_recovered(self):
        require(get_ident()==self._thread and self._owned_session,'not an owned cold resident session')
        if self._session:
            self._library.xgba_visual_close(self._session)
            self._session=None

    def _current(self):
        require(get_ident()==self._thread and self._session,'closed or wrong resident owner thread')
        event=_CEvent()
        require(self._event(self._session,ctypes.byref(event)),'native event unavailable')
        return event
    def poll(self):
        """None until READY; never accept an orphan or stale ready event."""
        ce=self._current();event=ce.value()
        if event.state==ARMED:
            if self._arm is None:
                self._prepared=None
                self._arm=arm(self._owner,event)
                require(self._last_owner_sha is None or self._arm.owner_sha==self._last_owner_sha,"canonical owner changed before arming")
            else:require(self._arm.event==event,'native arm changed')
            return None
        if event.state==SAVE_READY:
            require(self._arm is None and self._last_owner_sha is not None,
                    "native Save without an acknowledged canonical owner")
            raw=(ctypes.c_uint8*SIZE)()
            require(self._snapshot(self._session,ctypes.byref(ce),raw,SIZE) and self._current().value()==event,
                    "native Save snapshot refused or changed")
            self._prepared=prepare_save(self._owner,event,bytes(raw),self._last_owner_sha,portal_mode=self._portal_mode)
            return self._prepared
        if event.state!=READY:
            self._arm=None
            self._prepared=None
            require(event.state in (0,1,5),'native selector refused or unknown; stop resident session')
            return None
        require(self._arm is not None,'native ready event without observed arm')
        saved,self._arm=self._arm,None
        raw=(ctypes.c_uint8*SIZE)()
        require(self._snapshot(self._session,ctypes.byref(ce),raw,SIZE),'native snapshot refused')
        require(self._current().value()==event,'native event changed while copying')
        self._prepared=prepare(self._owner,saved,event,bytes(raw))
        return self._prepared


    def commit(self,plan):
        """Trusted owner stage/readback, durable CAS, then one-use native ack.

        If durable publication is ambiguous, do not resolve the stage. If
        it fails before replacing the owner, demand byte-exact rollback.
        Any failed acknowledgment after publication requires cold recovery.
        """
        require(get_ident()==self._thread and plan is self._prepared and plan is not None,
                'missing or stale prepared resident request')
        self._prepared=None
        if type(plan)==FrozenSave:return self._commit_save(plan)
        frozen=self._current()
        require(frozen.value()==plan.event,'native event changed before stage')
        state,_,sha=self._owner.recover()
        require(sha==plan.owner_sha,'canonical owner changed before stage')
        buf=(ctypes.c_uint8*SIZE)()
        require(self._snapshot(self._session,ctypes.byref(frozen),buf,SIZE) and
                self._current().value()==plan.event,'native snapshot changed before stage')
        raw=bytes(buf);p=plan.prepared
        require(digest(raw)==plan.snapshot_sha and raw[:RAM]==p.ram and
                raw[RAM+IWRAM:RAM+IWRAM+FLASH]==p.original_flash,'stale complete native snapshot')
        projected=p.candidate+raw[RAM:RAM+IWRAM]+p.after.flash+raw[-LCD:]
        target=(ctypes.c_uint8*SIZE).from_buffer_copy(projected)
        stage=self._library.xgba_visual_pc_stage
        resolve=self._library.xgba_visual_pc_resolve
        ptr=ctypes.POINTER(ctypes.c_uint8);event_ptr=ctypes.POINTER(_CEvent)
        stage.argtypes=[ctypes.c_void_p,event_ptr,ptr,ptr,ctypes.c_size_t,ctypes.POINTER(ctypes.c_uint64)]
        stage.restype=ctypes.c_bool
        resolve.argtypes=[ctypes.c_void_p,event_ptr,ctypes.c_uint64,ptr,ptr,ctypes.c_size_t,ctypes.c_bool]
        resolve.restype=ctypes.c_bool
        nonce=ctypes.c_uint64()
        require(stage(self._session,ctypes.byref(frozen),buf,target,SIZE,ctypes.byref(nonce)) and nonce.value,
                'native stage refused; do not resume')
        def finish(published):
            return resolve(self._session,ctypes.byref(frozen),nonce.value,buf,target,SIZE,published)
        try:
            check=(ctypes.c_uint8*SIZE)()
            require(self._snapshot(self._session,ctypes.byref(frozen),check,SIZE) and bytes(check)==projected and
                    self._current().value()==plan.event,'native staged readback changed')
            receipt=self._owner.view(state.active).publish(p.next_store,p.after.flash,expected_sha=sha,bag_snapshot=projected)
        except DurabilityUncertain as exc:
            raise RuntimeError('canonical PC publication uncertain; leave native stage frozen and cold recover') from exc
        except Exception:
            if not finish(False):raise RuntimeError('native rollback refused; leave session frozen')
            raise
        if not finish(True):raise RuntimeError('canonical PC published but native acknowledgment refused; cold recover')
        if self._portal_mode and self._portal_departure is not None:
            from xgba_resident_pc_portal import advance_departure
            self._portal_departure=advance_departure(self._owner,self._portal_departure,plan.event,sha,receipt)
        self._last_owner_sha=receipt
        return receipt


    def _commit_save(self,plan):
        frozen=self._current()
        require(frozen.value()==plan.event,'native Save event changed before commit')
        state,_,sha=self._owner.recover()
        require(sha==plan.owner_sha==self._last_owner_sha,'canonical owner changed before Save')
        buf=(ctypes.c_uint8*SIZE)()
        require(self._snapshot(self._session,ctypes.byref(frozen),buf,SIZE) and
                self._current().value()==plan.event and digest(bytes(buf))==plan.snapshot_sha,
                'native Save snapshot changed before publication')
        # Do not roll back a genuinely executed native Save on a failed
        # host publication. Leave both cores frozen; cold recovery selects
        # the last durable owner containing all its paired mirrors.
        try:
            receipt=self._owner.view(state.active).publish(plan.next_store,plan.flash,expected_sha=sha,bag_snapshot=bytes(buf))
        except DurabilityUncertain as exc:
            raise RuntimeError('canonical native Save uncertain; cold recover both mirrors') from exc
        ack=self._library.xgba_visual_pc_save_ack
        ack.argtypes=[ctypes.c_void_p,ctypes.POINTER(_CEvent),ctypes.POINTER(ctypes.c_uint8),ctypes.c_size_t]
        ack.restype=ctypes.c_bool
        if not ack(self._session,ctypes.byref(frozen),buf,SIZE):
            raise RuntimeError('canonical native Save published but acknowledgment refused; cold recover')
        if self._portal_mode and self._portal_departure is not None:
            from xgba_resident_pc_portal import advance_departure
            self._portal_departure=advance_departure(self._owner,self._portal_departure,plan.event,sha,receipt)
        self._last_owner_sha=receipt
        return receipt
