"""R97 exact EE native consumption -> acquired reusable restore gate.

No resident integration, general bag writes or arbitrary recipients.
The physical EE TM row is restored only after verified normal native teaching
of the one explicitly selected projected entitlement.
"""
import struct
from xgba_tm_acquired_policy import begin, Ticket, SEMANTIC, MOVE, require
from xgba_tardis_machine_bag import _ledger,_ledger_rows
from xgba_tardis_party import decode,unpack_record,pack_record,u16
from xgba_tardis_hoenn_party import EE_LAYOUT,EE_PARTY,EE_PARTY_COUNT,EE_TM,pocket
from xgba_tardis_shared_potion import checked_sections,digest
from xgba_shared_item_catalogue import EE_ID,PROFILES
from xgba_item_compatibility import HNS_ID,RR_ID

EE_SHA=PROFILES[EE_ID][0]
TM_ID=616
EE_PARTY_RAM=0x02035bf0
EE_COUNT_RAM=0x02035be0
EE_SB_PTRS=0x03005230
TM_COUNT=64
TM_OFFSET=0x690

def expected_learn(before,*,friendship_gain=1):
    """Only exact supported common Cyndaquil with empty third move slot."""
    mon=decode(before,True)
    require(friendship_gain in (1,2) and mon.friendship<=255-friendship_gain,'friendship ceiling unsupported')
    _,_,blocks=unpack_record(before)
    g=bytearray(blocks['G']);g[9]+=friendship_gain;blocks['G']=bytes(g)
    a=bytearray(blocks['A']);struct.pack_into('<H',a,4,MOVE);a[10]=15;blocks['A']=bytes(a)
    return pack_record(before[:32],blocks,before[80:])

def settle_reverse(ticket,ledger,generation,before_card,after_card,before_rows,after_rows,*,completed):
    require(type(ticket)==Ticket and type(completed)==bool,'invalid reverse transaction')
    require(ticket==begin(ledger,generation,origin=ticket.origin,source_slot=ticket.source_slot,
                         donor_sha=ticket.donor_sha,source_pin=ticket.source_pin),'stale reverse ticket')
    require(before_rows==((TM_ID,1),),'ambiguous selected native projection')
    if not completed:
        require(before_card==after_card and after_rows==before_rows,'cancel changed native state')
        return ticket.initial_ledger,before_rows,generation+1
    require(after_card==expected_learn(before_card),'native learning did not exactly complete')
    require(after_rows==(),'native consumable was not removed exactly')
    rows=_ledger(ledger)
    k=(ticket.semantic,ticket.policy)
    if ticket.policy=='single-use':
        rows[k]-=1
        if not rows[k]:del rows[k]
    return _ledger_rows(rows),before_rows if ticket.policy=='reusable' else (),generation+1

def live_pocket(session,rom):
    require(digest(rom)==EE_SHA and session.buf.raw[:len(rom)]==rom,'wrong reviewed EE original')
    require(struct.unpack_from('<II',rom,0xc80c3c)==(EE_COUNT_RAM,EE_PARTY_RAM),'native party literals changed')
    sb2,sb1=struct.unpack('<II',session.ram(EE_SB_PTRS,8))
    require(0x02000000<=sb1<=0x02040000-0x800 and 0x02000000<=sb2<=0x02040000-0xae,'invalid native save pointers')
    require(session.ram(EE_COUNT_RAM,1)==b'\1','one reviewed native recipient required')
    key=u16(session.ram(sb2+0xac,2),0)
    addr=sb1+TM_OFFSET
    raw=session.ram(addr,TM_COUNT*4)
    plain=tuple((i,q^key) for i,q in struct.iter_unpack('<HH',raw))
    require(plain in (((TM_ID,1),)+((0,0),)*(TM_COUNT-1),((0,0),)*TM_COUNT),'unreviewed native TM pocket collision')
    return addr,key,tuple(row for row in plain if row[0])

def settle_native_reverse(session,rom,ticket,ledger,generation,before_card,*,completed):
    addr,key,rows=live_pocket(session,rom)
    result,want,newgen=settle_reverse(ticket,ledger,generation,before_card,session.ram(EE_PARTY_RAM,100),((TM_ID,1),),rows,completed=completed)
    if want!=rows:
        require(not rows and want==((TM_ID,1),),'unsafe native projected restore')
        ptr,size=session.memory[addr&0xff000000];at=addr&0x00ffffff
        require(0<=at<=size-4,'native row out of range')
        session.C.memmove(ptr+at,struct.pack('<HH',TM_ID,key^1),4)
        require(live_pocket(session,rom)[2]==want,'post-restore native readback')
    return result,newgen
