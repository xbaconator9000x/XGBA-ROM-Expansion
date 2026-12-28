"""Trusted native portal handoff for the single RR/Ghost regional owner.

The C observer authenticates the actual guest request, released input,
native boarding/OAM and frozen peers. Python verifies whole native semantic
aliases and owner receipt. No selector token, arbitrary address or user
page index is accepted in this lane.
"""
import ctypes
import struct
from threading import get_ident
from xgba_resident_pc_frozen_plan import Event, _CEvent, PROFILES, SIZE
from xgba_shared_pc_ledger import read, digest, require
from xgba_shared_pc_live import Aliases
from xgba_tardis_pair_bag_live import portal_coords
from xgba_paged_pc_live_rr import FIELD_CB
from xgba_resident_pc_coordinator import RR, GG

PORTAL_READY=8
ROUTES={r:w for w,(r,p) in PROFILES.items()}

def route_worlds(event):
    require(type(event)==Event and event.state==PORTAL_READY and not event.magic and
            type(event.generation)==int and event.generation>0 and
            event.route in ROUTES and event.token in ROUTES and event.route!=event.token and
            PROFILES[ROUTES[event.route]][1]==event.profile,'invalid frozen native portal event')
    return ROUTES[event.route],ROUTES[event.token]

def portal_aliases(owner,world,frozen,*,boarded,selected=0):
    require(world in PROFILES and world in owner.carts,'unknown native portal')
    cart=owner.carts[world];p=owner.profiles[world]
    require(digest(cart.selector)==p.cart_sha and frozen.buf.raw==cart.selector and frozen.key_id==0,
            'wrong paired selector identity')
    x=20 if world==RR else 25
    allowed={bytes(4)}
    if boarded:
        allowed.add(struct.pack('<HH',x,14))
        if selected in ROUTES and selected!=PROFILES[world][0]:allowed.add(struct.pack('<HH',selected,14))
    require(frozen.ram(0x030030f0,8)==FIELD_CB and frozen.ram(0x020370b8,4) in allowed,
            'portal callback or PC token differs')
    sb,pc=struct.unpack('<II',frozen.ram(0x03005008,4)+frozen.ram(0x03005010,4))
    native=read(p.native,cart.original,frozen.flash())
    saved=struct.unpack_from('<hhBB',native.flash,native.sections[1])
    pos=struct.unpack('<hhBB',frozen.ram(sb,6))
    if boarded:portal_coords(world,pos,saved)
    else:
        x=20 if world==RR else 25
        require(pos==saved==(x,14,3,0),'cold source is not outside the reviewed portal')
    return Aliases(sb,pc)

class PortalHandoff:
    def __init__(self,library,session):
        self.library=library;self.session=session;self.thread=get_ident()
        ptr=ctypes.POINTER(ctypes.c_uint8);ep=ctypes.POINTER(_CEvent)
        self.event=library.xgba_visual_pc_event;self.event.argtypes=[ctypes.c_void_p,ep];self.event.restype=ctypes.c_bool
        self.snapshot=library.xgba_resident_pc_portal_snapshot
        self.snapshot.argtypes=[ctypes.c_void_p,ep,ctypes.c_uint,ptr,ctypes.c_size_t];self.snapshot.restype=ctypes.c_bool
        self.stage_native=library.xgba_resident_pc_portal_stage
        self.stage_native.argtypes=[ctypes.c_void_p,ep,ptr,ptr,ptr,ctypes.c_size_t,ctypes.POINTER(ctypes.c_uint64)];self.stage_native.restype=ctypes.c_bool
        self.resolve_native=library.xgba_resident_pc_portal_resolve
        self.resolve_native.argtypes=[ctypes.c_void_p,ep,ctypes.c_uint64,ptr,ptr,ptr,ctypes.c_size_t,ctypes.c_bool];self.resolve_native.restype=ctypes.c_bool
    def _current(self,event):
        route_worlds(event)
        require(get_ident()==self.thread and self.session,'portal owner thread differs')
        ce=_CEvent()
        require(self.event(self.session,ctypes.byref(ce)) and ce.value()==event,'native portal event changed')
        return ce
    def capture(self,event):
        ce=self._current(event);pair=[]
        for route in (event.route,event.token):
            raw=(ctypes.c_uint8*SIZE)()
            require(self.snapshot(self.session,ctypes.byref(ce),route,raw,SIZE),'native portal snapshot refused')
            pair.append(bytes(raw))
        self._current(event)
        return tuple(pair)
    @staticmethod
    def _bytes(*args):
        require(all(type(x)==bytes and len(x)==SIZE for x in args),'invalid portal snapshot size')
        return tuple((ctypes.c_uint8*SIZE).from_buffer_copy(x) for x in args)
    def stage(self,event,source,before,after):
        ce=self._current(event);sid=ctypes.c_uint64()
        require(self.stage_native(self.session,ctypes.byref(ce),*self._bytes(source,before,after),SIZE,ctypes.byref(sid)) and sid.value,
                'native portal destination stage refused')
        return sid.value
    def resolve(self,event,sid,source,before,after,published):
        ce=self._current(event)
        require(type(sid)==int and sid>0 and type(published)==bool,'invalid portal stage receipt')
        require(self.resolve_native(self.session,ctypes.byref(ce),sid,*self._bytes(source,before,after),SIZE,published),
                'native portal resolve refused')
