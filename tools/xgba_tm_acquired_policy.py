"""R96 isolated, reviewed TM35 acquisition-policy transaction.

A native RR learning screen is not a portable-policy engine. The host must
own the transaction and stop execution between observed success and debit.
This module deliberately does not enable the resident host or auto-convert
the native RR reusable slot to a shared consumable.
"""
from dataclasses import dataclass
from hashlib import sha256
import struct
from xgba_item_compatibility import Index
from xgba_tardis_rr_tm import validate_rom, ITEM, MOVE, SEMANTIC
from xgba_tardis_machine_bag import _ledger, _ledger_rows

PARTY=0x02024284
MACHINE_FIRST=0x0203c41c
MACHINE_BYTES=4
EMPTY=bytes(4)
PHYSICAL=struct.pack('<HH',ITEM,1)

def require(ok,msg):
    if not ok: raise ValueError(msg)

@dataclass(frozen=True)
class Ticket:
    origin: str
    source_pin: str
    donor_sha: str
    source_slot: int
    semantic: str
    policy: str
    generation: int
    initial_ledger: tuple

def begin(ledger, generation, *, origin, source_slot, donor_sha, source_pin):
    """Select one exact reviewed acquired entitlement, not a raw item ID.
    Other policy class remains in canonical escrow. Caller owns generation.
    """
    require(type(generation)==int and generation>=0,'bad ledger generation')
    binding=Index().refs.get((origin,source_slot))
    require(binding is not None and binding.semantic==SEMANTIC and binding.category=='tm'
            and binding.scope=='shared' and binding.source_pin==source_pin and binding.donor_sha256==donor_sha,
            'unreviewed acquired TM identity')
    require(binding.policy in ('single-use','reusable'),'unsupported policy')
    rows=_ledger(ledger)
    require(rows.get(binding.key,0)>0,'no acquired entitlement')
    return Ticket(origin,source_pin,donor_sha,source_slot,binding.semantic,binding.policy,generation,_ledger_rows(rows))

def settle(ticket, ledger, generation, before_card, after_card, before_row, after_row, *, completed):
    """Return next canonical ledger and exact native row after verified result.
    Scoped first empty move slot/native Cyndaquil fixture. No overwrite move,
    arbitrary mon mutation, cancellation charge, or repeated settlement.
    """
    require(type(ticket)==Ticket and type(completed)==bool,'invalid transaction')
    require(ticket==begin(ledger,generation,origin=ticket.origin,source_slot=ticket.source_slot,
                         donor_sha=ticket.donor_sha,source_pin=ticket.source_pin),'stale ticket or changed ledger')
    require(before_row==after_row==PHYSICAL,'ambiguous native machine projection')
    require(len(before_card)==len(after_card)==100,'bad party record')
    require(struct.unpack_from('<H',before_card,32)[0]==155,'unreviewed recipient')
    require(struct.unpack_from('<4H',before_card,44)==(33,43,0,0),'unreviewed initial moves')
    if not completed:
        require(before_card==after_card,'cancelled teaching changed party')
        return ticket.initial_ledger,PHYSICAL,generation+1
    expected=bytearray(before_card)
    require(expected[41]<255,'friendship ceiling unsupported')
    expected[41]+=1
    struct.pack_into('<H',expected,48,MOVE)
    expected[54]=15
    require(bytes(expected)==after_card,'native learning result not exact')
    rows=_ledger(ledger)
    key=(ticket.semantic,ticket.policy)
    if ticket.policy=='single-use':
        rows[key]-=1
        if not rows[key]:del rows[key]
    return _ledger_rows(rows),EMPTY if ticket.policy=='single-use' else PHYSICAL,generation+1

def settle_native(session, rom, ticket, ledger, generation, before_card, *, completed):
    """Host transaction gate for exact private original RR, first and sole TM.
    No save is published by this function; native Save must follow. This
    is intentionally not an unconstrained runtime callback.
    """
    validate_rom(rom)
    require(session.buf.raw[:len(rom)]==rom,'native session donor mismatch')
    # Whole machine pocket must be exactly one projected row, no hidden local
    # machines or need for slot compaction. RR reviewed extended RAM geometry.
    from xgba_tardis_unbound_bag_witness import POCKETS
    address,count=next((addr,n) for name,addr,n in POCKETS if name=='machines')
    require(address==MACHINE_FIRST,'native machine start mismatch')
    old=session.ram(address,count*4)
    require(old==PHYSICAL+bytes((count-1)*4),'unreviewed machine pocket collision')
    result,row,new_generation=settle(ticket,ledger,generation,before_card,session.ram(PARTY,100),
                                    PHYSICAL,old[:4],completed=completed)
    if row!=PHYSICAL:
        ptr,size=session.memory[address&0xff000000]
        off=address&0x00ffffff
        require(0<=off<=size-4,'native row outside RAM')
        session.C.memmove(ptr+off,row,4)
        require(session.ram(address,count*4)==row+bytes((count-1)*4),'native debit readback')
    return result,new_generation
