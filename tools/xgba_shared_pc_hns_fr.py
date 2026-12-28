"""Reviewed H&S native PC geometry and common Johto Cyndaquil box projection.

Foreign/unknown cards require separate origin bindings. This module never
claims that a native H&S Rowlet is a stock FireRed species; it does not create
a destination or publish a whole-roster transfer.
"""
from xgba_shared_pc_ledger import *
from xgba_shared_pc_live import Aliases,plan,_slices
from xgba_whole_hns_profile import HNS_SHA,TABLE,EXPECTED_TABLE
from xgba_tardis_shared_potion import FR_SHA,FR_TABLE,FR_LAYOUT
from xgba_tardis_fr_roster import project_fr_mon,restore_fr_mon,fr_id
from xgba_tardis_hoenn_roster import validate_mon
from xgba_hns_foreign_rowlet import CANDIDATE,PREPARED_CANDIDATE

HNS='heart-soul';FR='fire-red'
HNS_COUNT=0x238;HNS_PARTY=0x23c;HNS_STORAGE=34144;FUSION=33744
HNS_COUNT_RAM=0x020342a4;HNS_PARTY_RAM=0x02034764

def validate_hns(rom,raw):
    require(len(rom)==32<<20 and digest(rom) in (HNS_SHA,CANDIDATE,PREPARED_CANDIDATE),'exact reviewed H&S executable required')
    at=TABLE if digest(rom)==HNS_SHA else 0xd5df38
    require(tuple(struct.iter_unpack('<HH',rom[at:at+56]))==EXPECTED_TABLE,'H&S native Flash table drift')
    _,sec=checked_sections(raw,EXPECTED_TABLE)
    require(u32(raw,sec[1])==5,'unknown H&S save-block revision')
    storage=b''.join(raw[sec[k]:sec[k]+EXPECTED_TABLE[k][1]] for k in range(5,14))
    require(len(storage)==HNS_STORAGE and not any(storage[FUSION:]),'unsupported occupied H&S fusion storage')
    for i in range(raw[sec[1]+HNS_COUNT],MAX_PARTY):
        require(not raw[sec[1]+HNS_PARTY+i*CARD+19]&7,'occupied H&S party outside active count')

def validate_fr(rom,raw):
    require(len(rom)==16<<20 and digest(rom)==FR_SHA,'exact original FireRed donor required')
    require(tuple(struct.iter_unpack('<HH',rom[FR_TABLE:FR_TABLE+56]))==FR_LAYOUT,'FireRed native Flash table drift')
    _,sec=checked_sections(raw,FR_LAYOUT)
    for i in range(raw[sec[1]+COUNT],MAX_PARTY):
        require(not raw[sec[1]+PARTY+i*CARD+19]&7,'occupied FireRed party outside active count')

def profiles():
    return {HNS:Profile(HNS,EXPECTED_TABLE,80,420,33604,validate_hns,HNS_COUNT,HNS_PARTY,1,HNS_STORAGE),
            FR:Profile(FR,FR_LAYOUT,80,420,33604,validate_fr)}

def hns_aliases(sb1,pc):
    """Addresses from live IWRAM pointers 030041d8 and 030041dc, not fixed."""
    return Aliases(sb1,pc,HNS_COUNT_RAM,HNS_PARTY_RAM,HNS_COUNT,HNS_PARTY,HNS_STORAGE)

def cyndaquil_binding(card):
    require(len(card)==100,'exact native origin party record required')
    pid=validate_mon(card)
    projected=project_fr_mon(card);box=project_fr_mon(card[:80])
    require(fr_id(projected)==pid and fr_id(box)==pid and restore_fr_mon(card,projected)==card
            and restore_fr_mon(card[:80],box)==card[:80] and projected[:80]==box,'lossy native boxed projection')
    return Binding(uid(card),HNS,'heart-soul.2.0.6.species.009b',
                   (Revision(0,card,(View(HNS,(card,),card[:80]),View(FR,(projected,),box))),))

def verify_native_cycle(rom,baseline,deposited,withdrawn,ram_observations):
    """Actual native local move cycle. All unrelated cards/metadata stay exact."""
    p=profiles()[HNS];a,b,c=(read(p,rom,x) for x in (baseline,deposited,withdrawn))
    require((a.generation,b.generation,c.generation)==(7,8,9),'unexpected native save cycle')
    require(len(a.party)==len(c.party)==2 and a.party==c.party and len(b.party)==1
            and b.party==a.party[:1] and not a.boxed and b.boxed==((0,a.party[1][:80]),)
            and not c.boxed,'native deposit/withdraw ownership drift')
    require(a.storage==c.storage and a.storage[:4]==b.storage[:4]
            and a.storage[84:]==b.storage[84:],'unrelated native PC metadata changed')
    binding=cyndaquil_binding(a.party[1])
    snaps={'baseline':a,'deposited':b,'deposit-cold':b,'withdrawn':c,'withdraw-cold':c}
    require(set(ram_observations)==set(snaps),'native live/cold receipt set incomplete')
    for k,(ram,sb1,pc) in ram_observations.items():
        aliases=hns_aliases(sb1,pc)
        if k=='deposit-cold':
            # On a cold one-member load the engine zeroes four unused header
            # scratch halfwords in the global party tail. Never treat these
            # as extra records or accept the mismatch for live writes.
            require(len(ram)==RAM,'complete native cold RAM required')
            spans=_slices(snaps[k],aliases)
            for address,raw in spans:
                now=ram[address-BASE:address-BASE+len(raw)]
                delta=tuple((i,x,y) for i,(x,y) in enumerate(zip(raw,now)) if x!=y)
                expected=((230,10,0),(330,10,0),(430,10,0),(530,10,0)) if address==aliases.native_party else ()
                require(delta==expected,'unreviewed cold native scratch normalization')
        else:
            require(not plan(snaps[k],snaps[k],aliases,ram).changes,'native alias mismatch')
    return {'generations':(a.generation,b.generation,c.generation),'origin_uid':binding.identity,
            'slot':0,'native_box_sha':digest(binding.revision(0).view(HNS).boxed),
            'fr_box_sha':digest(binding.revision(0).view(FR).boxed),'exact_roundtrip':True}
