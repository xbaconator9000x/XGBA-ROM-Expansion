"""Strict 58-byte native UB/RR box representation, not a species converter.

The caller authenticates the exact native party View and owner. Canonical full
party conditions remain authoritative while packed; bytes omitted by the
engine are not reconstructed as canonical data. Actual withdrawal is required
before accepting the engine's restored PP/HP as a new native revision.
"""
from dataclasses import dataclass
from hashlib import sha256
import struct
from xgba_shared_pc_ledger import View,uid

UB='unbound';RR='radical-red'
UB_ORIGINAL='7aa25bbf568f7cfcf6ee1cf2e9e6ff637350b3d0705c2375cabb6baa7d9739f7'
UB_VISUAL='0c5f0a5d4ba6124dd580fbae0011a944a7d692990c421da5e0679bf1b2f3bea6'
RR_ORIGINAL='679d112cdfe699c2793d82c7e7999ac9dfca9e222ad5a85d4f8f1e457cd0283f'
RR_RUNTIME='05155a60c4119d8b9705945d7235d47d736825d5426470212e233bd36ad6e232'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(b):return sha256(b).hexdigest()
@dataclass(frozen=True)
class NativeProfile:
    world:str
    pins:tuple
    code:tuple
    move_table:int
    move_names:int
    move_name_width:int
    move_limit:int
    species_stats:int
    species_names:int
    species_limit:int
    item_table:int
    item_limit:int
    obedient:bool
PROFILES={
 UB:NativeProfile(UB,(UB_ORIGINAL,UB_VISUAL),(
 (0xa0478c,0xa0484c,'0f9a9c0946df60e33ec1656ac6fcef0671431f219a329f22732a5feb1d4d26c8'),
 (0xa049a4,0xa04a78,'bba4dbcad4e57da834030422a81574846cf0fa433f556e6556376753e542bffe'),
 (0x4101c,0x41064,'63029a13b814b414e4ea46678d2b02e3f431f938831965a8353ac745f92b3aa0')),
 0xa769af,0xa40a10,13,766,0x19e0c9c,0x166a98c,1293,0x876200,728,False),
 RR:NativeProfile(RR,(RR_ORIGINAL,RR_RUNTIME),(
 (0x10b6924,0x10b69f4,'a4f4c177a2085ccbf4f5aa0be343c4ee90ff6a190b5298fec9cbceae6788fcdf'),
 (0x10b6b78,0x10b6c4c,'b4f16013199227e4160f96d100d2ba1fceaef001eb4897a150eea018f26d217e'),
 (0x4101c,0x41064,'ae8eda5db489bb8faa3d796f3172d291b97405ace81a70470002094eca8b54a0')),
 0x11521d0,0x10eeedc,17,1023,0x17b98ec,0x14042cc,1375,0x13c0000,749,True),
}
def authenticate(world,rom):
    require(world in PROFILES,'Unreviewed compressed native world');p=PROFILES[world]
    require(len(rom)==32<<20 and digest(rom) in p.pins,'Wrong exact native ROM/runtime')
    for a,z,h in p.code:require(digest(rom[a:z])==h,'Native compression/decompression/PP code drift')
    require(struct.unpack_from('<I',rom,0x4105c)[0]==0x08000000+p.move_table and struct.unpack_from('<I',rom,0x1c8)[0]==0x08000000+p.item_table,'Native registry pointer drift')
    return p

def _valid_name(b):return bool(b) and b[0] not in (0,0xac,0xae,255) and 255 in b
def _species(rom,p,s):
    require(0<s<=p.species_limit,'Native species/form ID outside reviewed registry')
    if p.world==UB:require(not 252<=s<=276 and s!=412,'Reserved native Unbound species')
    stats=rom[p.species_stats+s*28:p.species_stats+s*28+6];name=rom[p.species_names+s*11:p.species_names+(s+1)*11]
    require(all(0<x<255 for x in stats) and _valid_name(name),'Unpopulated or unreviewed native species/form')
def _held(rom,p,item):
    if not item:return
    require(0<item<=p.item_limit,'Unreviewed native held item ID')
    at=p.item_table+44*item;row=rom[at:at+44]
    require(_valid_name(row[:14]) and row[24]==0 and 1<=row[26]<=5,'Invalid native held item row')
def _pp(rom,p,moves,bonuses):
    result=[]
    require(len(moves)==4 and len(set(i for i in moves if i))==sum(bool(i) for i in moves),'Invalid duplicate native move')
    for j,i in enumerate(moves):
        require(type(i)is int and 0<=i<=p.move_limit and i<1024,'Native move cannot fit 10-bit packed field')
        base=rom[p.move_table+i*12+4];bonus=(bonuses>>(2*j))&3
        if i:
            name=rom[p.move_names+i*p.move_name_width:p.move_names+(i+1)*p.move_name_width]
            require(_valid_name(name) and 0<base<=64,'Native move ID is not populated in this exact runtime')
        else:require(not bonus and base==35,'Unknown unused-move or PP bonus behavior')
        result.append(base+base*bonus//5)
    require(any(moves),'Empty occupied native move set')
    return tuple(result)

@dataclass(frozen=True)
class PackedNative:
    native_world:str
    raw:bytes
    identity:str
    species_id:int
    held_item_id:int
    experience_raw:int
    moves:tuple
    pp_bonuses:int
    friendship:int
    pokeball_raw:int
    evs:tuple
    pokerus_raw:int
    met_location_raw:int
    met_info_raw:int
    ivs:tuple
    hidden_ability_bit:int
    native_restored_pp:tuple
    # Expected native BoxPokemon scratch expansion, NOT canonical party.
    # No party level/stats/HP/status or original PP are inferred.
    native_box80:bytes

def decode_box(world,rom,raw):
    p=authenticate(world,rom);raw=bytes(raw);require(len(raw)==58 and any(raw),'Exact occupied 58-byte native box required')
    require(any(raw[:8]) and raw[18:20]==bytes((2,2)),'Unreviewed English non-egg native identity/header')
    species,held,xp=struct.unpack_from('<HHI',raw,28);_species(rom,p,species);_held(rom,p,held)
    require(xp<=0x1fffff,'Unreviewed native experience high bits')
    bits=int.from_bytes(raw[39:44],'little');moves=tuple((bits>>(10*j))&1023 for j in range(4))
    ev=tuple(raw[44:50]);require(all(v<=252 for v in ev) and sum(ev)<=510,'Unreviewed native EV values')
    iv=struct.unpack_from('<I',raw,54)[0];require(not(iv&0x40000000),'Unreviewed egg in compressed record')
    pp=_pp(rom,p,moves,raw[36])
    expanded=bytearray(80);expanded[:28]=raw[:28];expanded[32:43]=raw[28:39];expanded[44:52]=struct.pack('<4H',*moves);expanded[52:56]=bytes(pp);expanded[56:62]=raw[44:50];expanded[68:76]=raw[50:58]
    if p.obedient:expanded[79]=128
    return PackedNative(world,raw,uid(raw),species,held,xp,moves,raw[36],raw[37],raw[38],ev,raw[50],raw[51],
        struct.unpack_from('<H',raw,52)[0],tuple((iv>>(5*j))&31 for j in range(6)),iv>>31,pp,bytes(expanded))

def encode_box(world,rom,party,approved_view):
    """Encode a reviewed existing native 100-byte party appearance.
    The owner registry is external; exact native binding must already exist.
    """
    p=authenticate(world,rom);party=bytes(party)
    require(isinstance(approved_view,View) and approved_view.world==world and party in approved_view.parties,'No exact reviewed native party binding')
    require(len(party)==100 and party[18:20]==bytes((2,2)),'Unreviewed native party/egg')
    require(party[28:32]==bytes(4) and party[43]==0 and not any(party[62:68]),'Native compressed box would drop persistent header/auxiliary/contest fields')
    require(party[76:80] in ((bytes(4),bytes((0,0,0,128))) if p.obedient else (bytes(4),)),'Native compressed box would drop unsupported ribbon/fateful fields')
    require(1<=party[84]<=100 and party[85]==255,'Unreviewed native level/mail')
    hp,mhp,*stats=struct.unpack_from('<7H',party,86)
    require(0<=hp<=mhp and mhp>0 and all(stats),'Invalid native party stats')
    moves=struct.unpack_from('<4H',party,44);pp=_pp(rom,p,moves,party[40])
    require(all(0<=q<=cap for q,cap in zip(party[52:56],pp)),'Native current PP outside exact runtime limit')
    bits=sum(i<<(10*j) for j,i in enumerate(moves))
    packed=party[:28]+party[32:43]+bits.to_bytes(5,'little')+party[56:62]+party[68:76]
    record=decode_box(world,rom,packed)
    require(record.identity==uid(party),'Native packed identity drift')
    if approved_view.boxed is not None:require(approved_view.boxed==packed,'Existing reviewed native box view differs')
    return packed

def verify_deposit(world,rom,party,actual_box,approved_view):
    expected=encode_box(world,rom,party,approved_view)
    require(bytes(actual_box)==expected,'Actual native deposit differs from compressed record encoder')
    return decode_box(world,rom,expected)

def verify_withdrawal(world,rom,prior_party,packed,actual_party,approved_view):
    """Review genuine native withdrawal only, independent of canonical origin.
    The engine heals HP/PP; do not apply this derived state merely while boxed.
    """
    box=verify_deposit(world,rom,prior_party,packed,approved_view)
    require(len(actual_party)==100 and actual_party[:80]==box.native_box80,'Actual native withdrawal changed preserved fields or unexpected omitted fields')
    require(actual_party[80:84]==bytes(4) and actual_party[84:86]==prior_party[84:86],'Native withdrawal condition/level/mail drift')
    require(actual_party[88:100]==prior_party[88:100] and actual_party[86:88]==actual_party[88:90],'Native withdrawal stats/HP restoration differs')
    return bytes(actual_party)
