"""Scoped native player selector -> one-shot authenticated R101 transaction.

Native scratch vars are *not* authority. Host must observe reviewed selector,
bind canonical state and Flash, then observe exact closed field. No writes in
open native menu. The caller must pause the resident core during consume.
"""
import struct
from xgba_rr_shared_pc_menu import PAGES,TOKEN_BASE,TOKEN_RAM,MAGIC
from xgba_paged_pc_live_rr import field_aliases,issue,execute,FIELD_LCD,FIELD_CB,FIELD_COORDS
from xgba_shared_pc_ledger import require,digest
from xgba_paged_pc import state_hash

MENU_CART='8724ad209dac3812a5c702c0166c0f9b64a542e6070b20d2524947b2e17551ce'
SELECTOR_LCD='c615fe46ca00dc76f4e4d6d7aeed6c7793a6077a4ebe330170070b262b46583b'

def gate(session,cart):
    return field_aliases(session,cart,cartridge_pin=MENU_CART)

class Receiver:
    def __init__(self):self._armed=None
    def arm(self,state,bindings,cart,session):
        require(self._armed is None,'selector already armed')
        require(digest(cart)==MENU_CART and session.buf.raw[:len(cart)]==cart,
                'wrong native selector cartridge')
        require(session.key_id==0 and digest(session.image().crop((0,0,71,62)).tobytes())==SELECTOR_LCD and session.ram(0x030030f0,8)==FIELD_CB and
                session.ram(TOKEN_RAM,4)==bytes(4),'native selector not observed')
        sb=struct.unpack('<I',session.ram(0x03005008,4))[0]
        require(session.ram(sb,6)==FIELD_COORDS,'wrong native selector coordinates')
        self._armed=(state_hash(state,bindings),digest(session.flash()))
    def consume(self,state,bindings,original,cart,session,publish):
        require(self._armed is not None,'no live selector interaction')
        gate(session,cart) # still open: no state writes, leave pending
        armed=self._armed;self._armed=None # one shot, including failed commit
        require(armed==(state_hash(state,bindings),digest(session.flash())),
                'stale selector owner/native Flash')
        token,magic=struct.unpack('<HH',session.ram(TOKEN_RAM,4))
        if not token and not magic:return state,None # native cancel
        require(magic==MAGIC and token-TOKEN_BASE in PAGES,'invalid native selector token')
        req=issue(state,bindings,token-TOKEN_BASE)
        return execute(state,bindings,req,original,cart,session,publish,gate=gate)
