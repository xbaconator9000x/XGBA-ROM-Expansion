"""One-shot native numeric selector, bounds derived from canonical Store."""
import struct
from xgba_rr_shared_pc_numeric import NEXT,PREVIOUS,NUM_MAGIC,TOKEN_RAM,TOKEN_BASE
from xgba_paged_pc_live_rr import field_aliases,issue,execute,FIELD_CB,FIELD_COORDS
from xgba_shared_pc_ledger import require,digest
from xgba_shared_pc_rr_ghost import RR
from xgba_paged_pc import state_hash,MAX_BOXES
from xgba_rr_shared_pc_named import named_stage,named_commit
NUM_CART='05f36bcaa317cd32ec8eba5294f45ae000400a717ab690466999a9a858c06a1a'
PANEL='612ec22064dc52eb0c34534766f05f39b1414bf37bff8965161fcedd7dd3e8d5'
PANEL_CROP=(0,0,96,86)
def gate(session,cart):return field_aliases(session,cart,cartridge_pin=NUM_CART)
def resolve_page(s,token,magic):
    require(magic==NUM_MAGIC,'invalid native number selector magic')
    c=s.cache(RR);require(c is not None and s.active==RR,'missing current native box')
    page=c.page+1 if token==NEXT else c.page-1 if token==PREVIOUS else token-TOKEN_BASE-1
    require(0<=page<s.boxes<=MAX_BOXES,'logical box outside canonical capacity')
    return page
class Receiver:
    def __init__(self):self._armed=None
    def arm(self,s,bindings,cart,session):
        require(self._armed is None,'selector already armed')
        require(digest(cart)==NUM_CART and session.buf.raw[:len(cart)]==cart,'wrong exact numeric selector')
        require(session.key_id==0 and digest(session.image().crop(PANEL_CROP).tobytes())==PANEL and
            session.ram(0x030030f0,8)==FIELD_CB and session.ram(TOKEN_RAM,4)==bytes(4),'native numeric selector not observed')
        sb=struct.unpack('<I',session.ram(0x03005008,4))[0]
        require(session.ram(sb,6)==FIELD_COORDS,'wrong native selector coordinates')
        self._armed=(state_hash(s,bindings),digest(session.flash()))
    def consume(self,s,bindings,original,cart,session,publish):
        require(self._armed is not None,'no live selector interaction')
        gate(session,cart)
        armed=self._armed;self._armed=None
        require(armed==(state_hash(s,bindings),digest(session.flash())),'stale selector owner/native Flash')
        token,magic=struct.unpack('<HH',session.ram(TOKEN_RAM,4))
        if not token and not magic:return s,None
        page=resolve_page(s,token,magic)
        return execute(s,bindings,issue(s,bindings,page),original,cart,session,publish,gate=gate,stage=named_stage,commit=named_commit)
