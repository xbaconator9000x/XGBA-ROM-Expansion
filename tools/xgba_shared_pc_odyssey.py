"""Exact original Odyssey cartridge common PC ledger profile.

Odyssey uses 80-byte plaintext cards, unlike RR encrypted or Unbound
compressed boxes. Only reviewed canonical card views may cross worlds.
"""
import struct
from xgba_shared_pc_ledger import Profile, Binding, Revision, View, require, uid, digest, read, checked_sections
from xgba_shared_pc_live import Aliases
from xgba_tardis_odyssey_shared import LAYOUT, roster, monid
from xgba_tardis_odyssey_profile_probe import TABLE
from xgba_tardis_mixed_od import od_card, OD, RR

OD_STOCK='44c7e3eafab19c39df7c39d54bafb78a1d9caf7c371244b6f5efb12cfd98d0d0'

def validate_odyssey(rom,raw):
    require(len(rom)==32<<20 and digest(rom)==OD_STOCK,'exact reviewed Odyssey executable required')
    require(tuple(struct.iter_unpack('<HH',rom[TABLE:TABLE+56]))==LAYOUT,'Odyssey sector table drift')
    checked_sections(raw,LAYOUT)
    roster(raw) # also exact native metadata, tails, plaintext identity uniqueness

def profile():
    return Profile(OD,LAYOUT,80,420,33604,validate_odyssey)

def aliases(sb1,pc):
    return Aliases(sb1,pc,0x02024029,0x02024284)

def rr_cyndaquil(rr,actual):
    projected=od_card(rr)
    require(projected==actual,'unreviewed Odyssey Cyndaquil projection')
    monid(actual);monid(actual[:80])
    return Binding(uid(rr),RR,'radical-red.4.1.species.009b',
                   (Revision(0,rr,(View(RR,(rr,),rr[:80]),View(OD,(actual,),actual[:80]))),))

def verify_cycle(rom, initial, baseline, deposited, withdrawn, cold, rr):
    """Verify real native custody after story progression; no invented RR update."""
    from xgba_shared_pc_ledger import initialize, accept_checkpoint, Position
    p=profile()
    o,a,b,c,d=(read(p,rom,x) for x in (initial,baseline,deposited,withdrawn,cold))
    portable=rr_cyndaquil(rr,o.party[2])
    require((o.generation,a.generation,b.generation,c.generation)==(2,3,4,5)
            and c.flash==d.flash,'Odyssey ordinary Save/Continue sequence')
    require(tuple(map(uid,o.party))==tuple(map(uid,a.party)) and len(a.party)==3
            and a.party==c.party and b.party==a.party[:2]
            and not a.boxed and b.boxed==((0,a.party[2][:80]),)
            and not c.boxed,'Odyssey native custody/identity drift')
    require(a.storage==c.storage==b.storage[:4]+bytes(80)+b.storage[84:],
            'Odyssey unrelated PC metadata changed')
    who=lambda s:s.flash[s.sections[0]:s.sections[0]+9]+s.flash[s.sections[0]+10:s.sections[0]+14]
    require(who(o)==who(a)==who(b)==who(c),'Odyssey trainer changed')
    # Single-world audit bindings anchor the actual post-battle records.
    # These are not portable origin declarations and contain no RR view.
    views=tuple(Binding(uid(m),OD,'local-audit-only',
        (Revision(0,m,(View(OD,(m,),m[:80]),)),)) for m in a.party)
    ledger=initialize(OD,(a,),views)
    held=accept_checkpoint(ledger,b,views,ledger.generation,rom)
    returned=accept_checkpoint(held,c,views,held.generation,rom)
    at=lambda l:next(x.position for x in l.owned if x.identity==portable.identity)
    require(at(held)==Position('box',0) and at(returned)==Position('party',2)
            and returned.owned==ledger.owned,'Odyssey canonical slot drift')
    return {'generations':(2,3,4,5),'uid':portable.identity,
            'initial_portable_box_sha':digest(portable.revision(0).view(OD).boxed),
            'native_progressed_box_sha':digest(b.boxed[0][1]),
            'cold_flash_unchanged':True,'progressed_portable':False}
