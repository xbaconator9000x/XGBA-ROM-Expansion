"""Reviewed Ghost second-native-game PC profile; 30 physical rows only.

Other 390 physical rows must be empty. Any unreviewed native use refuses
rather than silently overwriting. The host owns canonical capacity.
"""
from dataclasses import replace
import struct
from xgba_shared_pc_rr_ghost import GG,profiles
from xgba_shared_pc_ledger import require,digest
from xgba_paged_pc import stage_native,state_hash,MAX_BOXES
from xgba_shared_pc_live import Aliases
from xgba_paged_pc_live_rr import FIELD_CB,issue,execute
from xgba_rr_shared_pc_named import _name,named_commit,NEIGHBOUR_SUFFIX
from xgba_rr_shared_pc_numeric import TOKEN_BASE,TOKEN_RAM,NUM_MAGIC,NEXT,PREVIOUS

CART='0ebb42a3e0b24bfe70a8d3ecbbdcd12c96f7db98c26d77b9c0ba33ac2577b2be'
COORDS=bytes.fromhex('0f000b000504')
LCD='3a8c90eb72cfeb46a9086ce78f229c35e0e6836605942ca6e47b355d460c7b76'
PANEL='0f1eebb11d3815d54c111426295824aeb8d171cd2575bf1b40c443b783446195'
ORIGIN_CART='e5e3f303356d606374a723f75e67e4d112ed01f21ea99f9fd7f81ad6b56a1daf'
ORIGIN_LCD='9f0a2cb33cd89eb9f0626fc059af4e31e7125bfd305e85cd66719f5ae1170458'
ORIGIN_PANEL='7393e64a4a69d7f62ace139bda3d5cfeb76c48e7062cee5f210e9ff506844cb7'
CROP=(0,0,96,86)
PROFILE=replace(profiles()[GG],slots=30)

def _gate(session,cart,pin,lcd):
    require(digest(cart)==pin and session.buf.raw[:len(cart)]==cart,'wrong exact Ghost numeric selector')
    require(session.key_id==0 and session.ram(0x030030f0,8)==FIELD_CB and session.lcd_hash()==lcd,
            'Ghost native PC/menu/script not closed at reviewed safe field')
    sb,pc=struct.unpack('<II',session.ram(0x03005008,4)+session.ram(0x03005010,4))
    require(session.ram(sb,6)==COORDS,'wrong Ghost native hospital coordinates')
    return Aliases(sb,pc)

def gate(session,cart):return _gate(session,cart,CART,LCD)
def origin_gate(session,cart):return _gate(session,cart,ORIGIN_CART,ORIGIN_LCD)

def named_stage(s,profile,page,bindings,rom,snapshot):
    require(profile==PROFILE,'wrong Ghost native PC profile')
    return _name(s,profile,stage_native(s,profile,page,bindings,rom,snapshot),rom,snapshot,
                 world=GG,width=80,prefix=bytes(9),suffix=NEIGHBOUR_SUFFIX)
def commit(s,profile,prepared,bindings,rom,before,after):
    return named_commit(s,profile,prepared,bindings,rom,before,after,stage=named_stage)

def resolve(s,token,magic):
    require(magic==NUM_MAGIC,'invalid native Ghost selector magic')
    c=s.cache(GG);require(c and s.active==GG,'missing current Ghost native box')
    page=c.page+1 if token==NEXT else c.page-1 if token==PREVIOUS else token-TOKEN_BASE-1
    require(0<=page<s.boxes<=MAX_BOXES,'logical box outside canonical capacity')
    return page

class Receiver:
    def __init__(self):self._armed=None
    def pins(self):return CART,LCD,PANEL
    def gate(self,session,cart):return gate(session,cart)
    def arm(self,s,bindings,cart,session):
        require(self._armed is None,'selector already armed')
        cart_pin,_,panel=self.pins()
        require(digest(cart)==cart_pin and session.buf.raw[:len(cart)]==cart,'wrong exact Ghost selector')
        require(session.key_id==0 and digest(session.image().crop(CROP).tobytes())==panel and
                session.ram(0x030030f0,8)==FIELD_CB and session.ram(TOKEN_RAM,4)==bytes(4),'native Ghost selector not observed')
        sb=struct.unpack('<I',session.ram(0x03005008,4))[0]
        require(session.ram(sb,6)==COORDS,'wrong Ghost selector coordinates')
        self._armed=(state_hash(s,bindings),digest(session.flash()))
    def consume(self,s,bindings,original,cart,session,publish):
        require(self._armed is not None,'no live Ghost selector interaction')
        self.gate(session,cart);armed=self._armed;self._armed=None
        require(armed==(state_hash(s,bindings),digest(session.flash())),'stale Ghost selector owner/native Flash')
        token,magic=struct.unpack('<HH',session.ram(TOKEN_RAM,4))
        if not token and not magic:return s,None
        page=resolve(s,token,magic)
        return execute(s,bindings,issue(s,bindings,page,world=GG),original,cart,session,publish,
                       gate=self.gate,stage=named_stage,commit=commit,profile=PROFILE,field_witness=self.pins()[1])

class OriginReceiver(Receiver):
    def pins(self):return ORIGIN_CART,ORIGIN_LCD,ORIGIN_PANEL
    def gate(self,session,cart):return origin_gate(session,cart)
