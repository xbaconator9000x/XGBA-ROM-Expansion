"""Exact-source Emerald Expansion PC profile and scoped RR Cyndaquil binding."""
import struct
from xgba_shared_pc_ledger import (
    Profile, Binding, Revision, View, read, initialize, accept_checkpoint, Position,
    checked_sections, digest, require, uid, CARD, MAX_PARTY,
)
from xgba_shared_pc_live import Aliases
from xgba_tardis_hoenn_party import EE_LAYOUT, EE_PARTY_COUNT, EE_PARTY
from xgba_tardis_mixed_ee import EE, ee_card
from xgba_tardis_mixed_hns import RR
from xgba_tardis_hoenn_roster import validate_mon, STORAGE_SIZE, FUSION_START

EE_STOCK = '3ffb4c299ee30996c2e7fac47310e3c01cea3e18c532ce5e193504a0bf4c60fd'
FLASH_TABLE = 0xCA29B0
LIVE_COUNT = 0x02035BE0
LIVE_PARTY = 0x02035BF0
SB1_PTR = 0x03005234
PC_PTR = 0x03005238

def validate_ee(rom, raw):
    require(len(rom)==32<<20 and digest(rom)==EE_STOCK, 'exact reviewed EE executable required')
    require(tuple(struct.iter_unpack('<HH',rom[FLASH_TABLE:FLASH_TABLE+56]))==EE_LAYOUT,
            'EE native Flash table drift')
    _,sec=checked_sections(raw,EE_LAYOUT)
    storage=b''.join(raw[sec[k]:sec[k]+EE_LAYOUT[k][1]] for k in range(5,14))
    require(len(storage)==STORAGE_SIZE and not any(storage[FUSION_START:]),
            'unsupported occupied EE fusion storage')
    count=raw[sec[1]+EE_PARTY_COUNT]
    require(1<=count<=MAX_PARTY, 'invalid EE native party count')
    for i in range(count,MAX_PARTY):
        require(not raw[sec[1]+EE_PARTY+i*CARD+19]&7,'occupied EE party outside active count')

def profile():
    return Profile(EE,EE_LAYOUT,80,420,33604,validate_ee,EE_PARTY_COUNT,EE_PARTY,1,STORAGE_SIZE)

def aliases(sb1,pc):
    return Aliases(sb1,pc,LIVE_COUNT,LIVE_PARTY,EE_PARTY_COUNT,EE_PARTY,STORAGE_SIZE)

def rr_cyndaquil(ordinary_rr, accepted_ee):
    """Accept only the existing exact origin/profile conversion, no guessed IDs."""
    ee=ee_card(ordinary_rr)
    require(ee==accepted_ee,
            'unreviewed RR Cyndaquil EE appearance')
    validate_mon(ee);validate_mon(ee[:80],True)
    return Binding(uid(ordinary_rr),RR,'radical-red.4.1.species.009b',
                   (Revision(0,ordinary_rr,(View(RR,(ordinary_rr,),ordinary_rr[:80]),
                                           View(EE,(ee,),ee[:80]))),))

def verify_cycle(rom, baseline, deposited, withdrawn, rr_card):
    """Validate ordinary native saves and route custody without creating owners."""
    p=profile()
    a,b,c=(read(p,rom,x) for x in (baseline,deposited,withdrawn))
    require(b.generation==a.generation+1 and c.generation==b.generation+1,
            'unexpected native EE save sequence')
    require(len(a.party)==2 and a.party==c.party and b.party==a.party[:1]
            and not a.boxed and b.boxed==((0,a.party[1][:80]),) and not c.boxed,
            'native EE deposit/withdraw ownership drift')
    require(a.storage==c.storage==b.storage[:4]+bytes(80)+b.storage[84:],
            'unrelated EE storage metadata changed')
    who=lambda x:x.flash[x.sections[0]:x.sections[0]+9]+x.flash[x.sections[0]+10:x.sections[0]+14]
    require(who(a)==who(b)==who(c),'native EE trainer identity changed')
    mon=rr_cyndaquil(rr_card,a.party[1])
    local=a.party[0]
    same_world=Binding(uid(local),EE,'local-ee-diagnostic',
        (Revision(0,local,(View(EE,(local,),local[:80]),)),))
    bindings=(same_world,mon)
    ledger=initialize(EE,(a,),bindings)
    held=accept_checkpoint(ledger,b,bindings,ledger.generation,rom)
    returned=accept_checkpoint(held,c,bindings,held.generation,rom)
    where=lambda l:next(x.position for x in l.owned if x.identity==mon.identity)
    require(where(held)==Position('box',0) and where(returned)==Position('party',1)
            and returned.owned==ledger.owned,'canonical EE custody drift')
    return {'generations':(a.generation,b.generation,c.generation),
            'origin_uid':mon.identity,'box_slot':0,
            'ee_box_sha256':digest(mon.revision(0).view(EE).boxed),
            'rr_box_sha256':digest(mon.revision(0).view(RR).boxed)}
