"""Restricted modern H&S/EE native party and 14-box projection.

Uses exact pinned layouts, reviewed Johto starter semantics and immutable
snapshots. Not a production ownership ledger or general species converter.
"""
from dataclasses import dataclass
from pathlib import Path
import struct
from xgba_tardis_hoenn_party import (EE_LAYOUT, EE_PARTY_COUNT, EE_PARTY, EE_ROM,
    verify_ee, check_crc, check_changes)
from xgba_tardis_party import (unpack_record,pack_record,HNS_PARTY_COUNT,HNS_PARTY,
    u16,u32,put16,put32,common_chars)
from xgba_tardis_shared_potion import EXPECTED_TABLE,HNS_SHA,checked_sections,digest,identity
HNS_ART='b81f9eeb990bf6152d80807012c1fd73b68dba687485969712147005befba4cc'
BOX_START=4; BOX_COUNT=14; BOX_SLOTS=30; BOX_RECORD=80
BOX_END=BOX_START+BOX_COUNT*BOX_SLOTS*BOX_RECORD
COMMON_SPECIES={152:(13,(33,45)),155:(11,(33,43,52,53)),158:(12,(10,43))}
COMMON_MOVE_PP={10:35,33:35,43:30,45:40,52:25,53:15}
HNS_NEW_BARK_MET=63; EE_PALLET_MET=88; EE_FOREIGN_MET=209 # EE MAPSEC_NONE, not METEOR_FALLS (63)
STORAGE_SIZE=34144; FUSION_START=STORAGE_SIZE-400
HNS_ACCEPTED='59b0e3e29f840a172a64b0b8a07487cbae5858c013087ec999d4e8a568065e03'
EE_ACCEPTED='59105fe3458e1cc1d2c305bb4a4b8ebe47270261615f06dbf21350b3c1f64761'
SCHEMAS={'hns':(EXPECTED_TABLE,HNS_PARTY_COUNT,HNS_PARTY),'ee':(EE_LAYOUT,EE_PARTY_COUNT,EE_PARTY)}

@dataclass(frozen=True)
class Roster:
    party:tuple[bytes,...]
    boxes:tuple[bytes,...]

def validate_mon(raw,boxed=False,*,allow_pallet=False,allow_ee_pallet=False):
    if len(raw)!=(80 if boxed else 100):raise ValueError('Wrong native Pokémon record size')
    pid,ot,b=unpack_record(raw if not boxed else raw+bytes(20))
    g,a,e,m=(b[k] for k in 'GAEM')
    if allow_ee_pallet and u16(g,0)&2047==252:
        from xgba_tardis_ee_custody import treecko_id
        return treecko_id(raw)
    supported=COMMON_SPECIES
    if allow_pallet and m[1]==20:supported={**COMMON_SPECIES,1:(13,(33,45,72,77,202,331))}
    elif allow_ee_pallet and m[1]==EE_PALLET_MET and u16(m,2)&0x7ff==5|(4<<7):supported={**COMMON_SPECIES,1:(13,(33,45,72,77,202,331))}
    elif allow_pallet and m[1]==31 and boxed:supported={**COMMON_SPECIES,16:(1,(33,))}
    common_chars(raw[8:18]);common_chars(raw[20:27])
    # Reviewed common native IDs and packed encoding. Refuse unreviewed
    # species, move, held item, expansion flags, egg, mail, status, ball.
    if raw[18]!=2 or raw[19]!=2 or raw[27]&0xf0 or u16(raw,30)&0xc000 or u16(g,0)&2047 not in supported or u16(g,2) or u32(g,4)>>29 or u16(g,10)&63!=1 or u16(g,10)>>14 or u16(m,2)>>11&15 or u32(m,4)>>30 or u32(m,8)&0x78000000:raise ValueError('Unreviewed Pokémon metadata')
    typ,allowed_moves=supported[u16(g,0)&2047]
    if u16(g,0)>>11!=typ:raise ValueError('Unreviewed tera type ID')
    moves=struct.unpack_from('<4H',a)
    if any(x and x not in allowed_moves for x in moves) or not moves[0] or len({x for x in moves if x})!=sum(bool(x) for x in moves):raise ValueError('Unreviewed moves')
    for i,(move,pp) in enumerate(zip(moves,a[8:])):
        base=COMMON_MOVE_PP.get(move,0);bonus=g[8]>>(2*i)&3
        if move in (72,202,331):
            from xgba_tardis_fr_custody import starter_moves,MEGA_FULL,GIGA_FULL,BULLET_FULL
            if boxed or u16(g,0)&2047!=1 or g[8]:raise ValueError('Unreviewed starter move projection')
            mode='hns' if allow_pallet else 'ee';starter_moves(a,mode,raw[84]);base={72:MEGA_FULL,202:GIGA_FULL,331:BULLET_FULL}[move][mode]
        if move==77:
            from xgba_tardis_fr_custody import starter_moves
            if boxed or u16(g,0)&2047!=1 or g[8]:raise ValueError('Unreviewed Poison Powder projection')
            starter_moves(a,'hns' if allow_pallet else 'ee',raw[84]);base=35
        if pp>base+base*bonus//5 or (not move and bonus):raise ValueError('Unreviewed PP or PP bonus')
    if not boxed:
        hp,maxhp,*_=struct.unpack_from('<7H',raw,86)
        if u32(raw,80) or not 1<=raw[84]<=100 or raw[85]!=255 or not maxhp or hp>maxhp or u16(raw,30)&0x3fff!=maxhp-hp:raise ValueError('Unsupported party condition or HP')
    return pid,ot

def validate_roster(r,*,allow_pallet=False,allow_ee_pallet=False):
    if not 0<=len(r.party)<=6 or len(r.boxes)!=BOX_COUNT*BOX_SLOTS or (not r.party and any(m!=bytes(80) for m in r.boxes)):raise ValueError('Invalid party or storage capacity')
    ids=[validate_mon(m,allow_pallet=allow_pallet,allow_ee_pallet=allow_ee_pallet) for m in r.party]+[validate_mon(m,True,allow_pallet=allow_pallet,allow_ee_pallet=allow_ee_pallet) for m in r.boxes if m!=bytes(80)]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate trainer/personality identity; refuse ambiguous ownership')
    return len(ids)

def read_roster(raw,mode):
    layout,count,party=SCHEMAS[mode];generation,s=checked_sections(raw,layout);b=s[1];n=raw[b+count]
    if not 0<=n<=6:raise ValueError('Invalid native party count')
    storage=b''.join(raw[s[i]:s[i]+layout[i][1]] for i in range(5,14))
    if len(storage)!=STORAGE_SIZE or storage[0]>=BOX_COUNT or any(storage[FUSION_START:]):raise ValueError('Unreviewed fusion storage or geometry')
    # Empty trailing party records may contain engine scratch; they are not
    # projected as owned Pokémon. An occupied flag is ambiguous and refused.
    if any(raw[b+party+100*i+19]&7 for i in range(n,6)):raise ValueError('Occupied record outside party count')
    roster=Roster(tuple(raw[b+party+100*i:b+party+100*(i+1)] for i in range(n)),tuple(storage[i:i+80] for i in range(BOX_START,BOX_END,80)))
    validate_roster(roster,allow_pallet=mode=='hns',allow_ee_pallet=mode=='ee');return roster

def write_roster(raw,mode,expected,replacement):
    # The caller must explicitly authenticate the previous native projection.
    # Never erase a different local party/box roster.
    if read_roster(raw,mode)!=expected:raise ValueError('Unexpected destination ownership; abort')
    validate_roster(replacement,allow_pallet=mode=='hns',allow_ee_pallet=mode=='ee')
    # An exact already-native projection is a no-op. Preserve native empty
    # party scratch/tails and checksums rather than normalizing unrelated bytes.
    if replacement==expected:return raw
    layout,count,party=SCHEMAS[mode];generation,s=checked_sections(raw,layout);b=s[1]
    out=bytearray(raw);out[b+count]=len(replacement.party)
    out[b+party:b+party+600]=b''.join(replacement.party)+bytes(100*(6-len(replacement.party)))
    allowed={b+count,*range(b+party,b+party+600)};changed={1}
    payload=b''.join(replacement.boxes)
    for i in range(5,14):
        start,length=layout[i];lo=max(start,BOX_START);hi=min(start+length,BOX_END)
        if lo<hi:
            p=s[i]+lo-start;out[p:p+hi-lo]=payload[lo-BOX_START:hi-BOX_START]
            allowed.update(range(p,p+hi-lo));changed.add(i)
    check_crc(out,s,layout,changed);check_changes(raw,out,allowed,s,changed)
    if checked_sections(out,layout)[0]!=generation or read_roster(out,mode)!=replacement:raise ValueError('Native roster readback failed')
    return bytes(out)

def project_fixture(hns_rom,ee_rom,hns,ee,replacement):
    if digest(Path(hns_rom).read_bytes()) not in (HNS_SHA,HNS_ART) or digest(hns)!=HNS_ACCEPTED or digest(ee)!=EE_ACCEPTED:raise ValueError('Exact reviewed fictional fixture required')
    verify_ee(ee_rom)
    old=read_roster(hns,'hns')
    if read_roster(ee,'ee')!=old:raise ValueError('Destination native roster differs')
    if len(old.party)!=1 or any(x!=bytes(80) for x in old.boxes):raise ValueError('Fixture must have one native common Pokémon')
    # The replacement is the explicitly authored fictional roster, not a
    # claim that additional Pokémon were caught by the native game.
    return write_roster(hns,'hns',old,replacement),write_roster(ee,'ee',old,project_ee(replacement))

def fictional_roster(origin):
    # Distinct fictional same-species identities with unchanged nature.
    # Retain the true source mon as the first party member.
    base=origin.party[0];pid,ot,blocks=unpack_record(base)
    mons=[base]
    for i in range(1,9):
        header=bytearray(base[:32]);put32(header,0,(pid+25*i)&0xffffffff)
        label=f'TEST{chr(65+i)}'
        header[8:18]=bytes([187+ord(c)-65 for c in label])+bytes([255])*(10-len(label))
        mons.append(pack_record(header,blocks,base[80:]))
    boxes=[bytes(80)]*420
    # Slot 49 spans bytes 3924..4003, crossing a 3968-byte sector boundary.
    for slot,mon in zip((0,49,419),mons[6:]):boxes[slot]=mon[:80]
    result=Roster(tuple(mons[:6]),tuple(boxes));validate_roster(result);return result

VIOLET_FIXTURE='a66043fef077e732d2e4abb6722fa7128ccae8ac88fca287e7db113185c63168'
def stage_violet(hns_rom,ee_rom,source,ee):
    """Explicit fictional PC receipt; real original saves remain immutable."""
    if digest(Path(hns_rom).read_bytes())!=HNS_SHA or digest(source)!=VIOLET_FIXTURE or digest(ee)!=EE_ACCEPTED:raise ValueError('Exact reviewed Violet and Hoenn fixtures required')
    verify_ee(ee_rom)
    hg,hs=checked_sections(source,EXPECTED_TABLE);eg,es=checked_sections(ee,EE_LAYOUT)
    if identity(source,hs[0])!=identity(ee,es[0]):raise ValueError('Different trainer')
    old=read_roster(source,'hns');r=fictional_roster(old)
    prior=read_roster(ee,'ee')
    if len(prior.party)!=1 or any(v!=bytes(80) for v in prior.boxes) or validate_mon(prior.party[0])!=validate_mon(old.party[0]):raise ValueError('Unreviewed destination source Pokémon')
    return write_roster(source,'hns',old,r),write_roster(ee,'ee',prior,project_ee(r))

def reconcile_native_box_move(hns_staged,ee_staged,native_hns):
    """Accept precisely one native slot move; no Pokémon created/deleted."""
    old=read_roster(hns_staged,'hns');dest=read_roster(ee_staged,'ee')
    g,hs=checked_sections(hns_staged,EXPECTED_TABLE);g1,hs1=checked_sections(native_hns,EXPECTED_TABLE)
    if g1!=g+1 or identity(hns_staged,hs[0])!=identity(native_hns,hs1[0]) or project_ee(old)!=dest:raise ValueError('Wrong save generation, trainer or stale projection')
    new=read_roster(native_hns,'hns')
    expect=list(old.boxes)
    if expect[0]==bytes(80) or expect[1]!=bytes(80):raise ValueError('Wrong exact move fixture')
    expect[1],expect[0]=expect[0],bytes(80)
    if new!=Roster(old.party,tuple(expect)):raise ValueError('Native changes not exactly the reviewed box move')
    return write_roster(ee_staged,'ee',dest,project_ee(new))

def ee_pc_witness_fixture(raw,ee_rom):
    """For a disposable PC witness ONLY, use native Continue warp to Oldale.
    Do not modify campaign progress or use the warp in the canonical save.
    """
    verify_ee(ee_rom);g,s=checked_sections(raw,EE_LAYOUT);b=s[1]
    out=bytearray(raw);struct.pack_into('<bbbBhh',out,b+0xc,2,2,-1,0,12,4);out[s[0]+9]|=1
    check_crc(out,s,EE_LAYOUT,[0,1]);check_changes(raw,out,{*range(b+0xc,b+0x14),s[0]+9},s,[0,1])
    if read_roster(out,'ee')!=read_roster(raw,'ee'):raise ValueError('Witness changed roster')
    return bytes(out)

# Both donors were actually generated by the original H&S starter-selection
# event and saved with the native menu, independently from the same pre-choice
# fictional trainer. No claim that all three can be caught in one playthrough.
CHIKORITA_DONOR='9c6f1e9832d784dad22534ebe67788838b95875a79f3c9c44108f533c5b44be2'
TOTODILE_DONOR='8f2906aa89502532ad4f48bab3cc3868933c165cf602d31a9a4872387a7e2896'
def mixed_starter_fixture(hns_rom,ee_rom,hns,ee,chikorita,totodile):
    if digest(chikorita)!=CHIKORITA_DONOR or digest(totodile)!=TOTODILE_DONOR:raise ValueError('Exact native starter donor saves required')
    old=read_roster(hns,'hns');_,hs=checked_sections(hns,EXPECTED_TABLE)
    records=[old.party[0]]
    for raw,sp in [(chikorita,152),(totodile,158)]:
        _,s=checked_sections(raw,EXPECTED_TABLE);r=read_roster(raw,'hns')
        if identity(raw,s[0])!=identity(hns,hs[0]) or len(r.party)!=1 or any(x!=bytes(80) for x in r.boxes):raise ValueError('Unreviewed native donor')
        m=r.party[0];_,_,bl=unpack_record(m)
        if u16(bl['G'],0)&2047!=sp:raise ValueError('Wrong native donor species')
        records.append(m)
    roster=Roster(tuple(records),old.boxes)
    validate_roster(roster)
    return project_fixture(hns_rom,ee_rom,hns,ee,roster)

def met_location(raw):
    _,_,b=unpack_record(raw+bytes(20) if len(raw)==80 else raw)
    return b['M'][1]

def replace_met(raw,expected,replacement):
    _,_,blocks=unpack_record(raw+bytes(20) if len(raw)==80 else raw)
    m=bytearray(blocks['M'])
    if m[1]!=expected:raise ValueError('Unreviewed origin; no silent location translation')
    m[1]=replacement;blocks['M']=bytes(m)
    return pack_record(raw[:32],blocks,raw[80:])

def project_ee(roster):
    """New Bark ID 63 collides with Meteor Falls in EE.
    Preserve exact original H&S record in canonical escrow and explicitly
    use EE's native unknown/foreign location display instead of lying.
    """
    validate_roster(roster)
    return Roster(tuple(replace_met(r,HNS_NEW_BARK_MET,EE_FOREIGN_MET) for r in roster.party),
        tuple(r if r==bytes(80) else replace_met(r,HNS_NEW_BARK_MET,EE_FOREIGN_MET) for r in roster.boxes))

def restore_johto_origins(original,destination):
    """Lossless same-identity provenance restore; no new ownership implied."""
    validate_roster(original);validate_roster(destination)
    def owned(r):return {validate_mon(m,len(m)==80):met_location(m) for m in (*r.party,*r.boxes) if m!=bytes(80)}
    provenance=owned(original)
    if not provenance and not owned(destination):return original
    if set(provenance)!=set(owned(destination)) or set(provenance.values())!={HNS_NEW_BARK_MET} or set(owned(destination).values())!={EE_FOREIGN_MET}:raise ValueError('Unknown or mutated origin or identity')
    return Roster(tuple(replace_met(r,EE_FOREIGN_MET,HNS_NEW_BARK_MET) for r in destination.party),
        tuple(r if r==bytes(80) else replace_met(r,EE_FOREIGN_MET,HNS_NEW_BARK_MET) for r in destination.boxes))
