"""Reversible native party bridge for the reviewed Ghost-origin Rowlet binding.

Only exact R69/R78/R79 bound builds. Native ID equality is never used to
identify a species or move across games. Do not register an unbound cart.
"""
from dataclasses import dataclass
import struct

from xgba_tardis_party import (checksum, checked_sections, digest,
    EXPECTED_TABLE, FR_LAYOUT, HNS_PARTY, pack_record, put16, put32, u16,
    u32, unpack_record)
from xgba_tardis_rr_party_witness import RR_LAYOUT
from xgba_tardis_hoenn_party import EE_LAYOUT,EE_PARTY

ROWLET = 'ghost-grey.1.0.5.species.0001'
STARTLE = 'ghost-grey.1.0.5.move.0021'
GROWL = 'shared.move.growl'
SCRAPPY = 'shared.ability.scrappy'
IV_MASK = (1 << 30) - 1

@dataclass(frozen=True)
class Binding:
    world: str
    rom_sha: str
    species: int
    moves: tuple
    ability: int
    xp5: int
    layout: tuple
    party: int

PROFILES = {
    'ee': Binding('ee','ba3a141d2fd02b5cebc83031732da143e924d46c52eb0c542ee94f930d77fc9b',
                  1573,(848,45,0,0),113,135,EE_LAYOUT,EE_PARTY),
    'rr': Binding('rr','26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140',
                  252,(821,829,0,0),83,134,RR_LAYOUT,0x38),
    'hns': Binding('hns','e11c5089c0503636da272701bdd71c70ce4c0612fa4b568223ea042582fa3152',
                   1524,(935,45,0,0),113,135,EXPECTED_TABLE,HNS_PARTY),
    'fr': Binding('fr','7fb42227eaac9f64b4f080be0e6f5b59c3f2be75f6c40d072247a53983f6c0c7',
                  440,(355,45,0,0),78,135,FR_LAYOUT,0x38),
}

def require(valid, error):
    if not valid:
        raise ValueError(error)

def bound_profile(rom):
    sig = digest(rom)
    require(len(rom)==32<<20, 'unexpected bound cartridge size')
    for b in PROFILES.values():
        if b.rom_sha == sig:
            return b
    raise ValueError('unreviewed bound cartridge fingerprint')

@dataclass(frozen=True)
class State:
    pid: int
    ot: int
    species: str
    moves: tuple
    ability: str
    catch_ball: int
    catch_game: int
    catch_location: int
    catch_level: int
    ot_gender: int
    progress: int
    pp: tuple
    pp_ups: int
    friendship: int
    evs: bytes
    ivs: int
    hp: int
    stats: tuple

def original(raw):
    """The complete Ghost binary record remains escrowed, including catch data."""
    pid,ot,p=unpack_record(raw)
    g,a,e,m=(p[k] for k in 'GAEM')
    require(raw[18:20]==b'\x02\x02' and u16(g,0)==1 and u16(g,2)==0
            and a[:8]==struct.pack('<4H',33,45,0,0)
            and u32(m,4)>>30==2 and m[8:]==bytes(4)
            and pid&1 and raw[84:86]==b'\x05\xff', 'unreviewed Ghost-origin card')
    met=u16(m,2)
    require(135<=u32(g,4)<179 and met&127==5,'unreviewed Ghost XP/catch level')
    return State(pid,ot,ROWLET,(STARTLE,GROWL),SCRAPPY,(met>>11)&15,(met>>7)&15,
                 m[1],met&127,met>>15,u32(g,4)-135,(a[8],a[9]),g[8],g[9],
                 e[:6],u32(m,4)&IV_MASK,u16(raw,86),struct.unpack_from('<6H',raw,88))

def _parts(raw,b):
    if b.world=='rr':
        require(len(raw)==100 and raw[18:20]==b'\x02\x02','invalid RR party header')
        g,a,e,m=raw[32:44],raw[44:56],raw[56:68],raw[68:80]
    else:
        _,_,p=unpack_record(raw)
        g,a,e,m=(p[k] for k in 'GAEM')
    headers=(u16(g,0)&2047 if b.world in ('hns','ee') else u16(g,0),u16(g,2),a[:8])
    require(headers==(b.species,0,struct.pack('<4H',*b.moves)),'species/held/move binding mismatch')
    iv=u32(m,4)
    if b.world=='rr':
        require(iv>>30==0 and u32(raw,0)&1 and g[10:12]==b'\x03\x00',
                'RR must use second regular ability, not hidden ability')
    elif b.world in ('hns','ee'):
        require(iv>>30==0 and u32(m,8)>>29&3==1 and u16(raw,30)&0x3fff==u16(raw,88)-u16(raw,86),
                'H&S Scrappy selector or cached HP mismatch')
    else:
        require(iv>>30==2,'FireRed second regular ability selector mismatch')
    return g,a,e,m

def _dynamic(raw, b):
    g,a,e,m=_parts(raw,b)
    base=b.xp5
    hp,*stats=struct.unpack_from('<7H',raw,86)
    progress=u32(g,4)-base
    pp=(a[8],a[9]);ups=g[8];max_pp=(35,40)
    require(raw[80:86]==b'\0\0\0\0\x05\xff' and 0<=progress<44
            and 0<=hp<=stats[0] and all(stats)
            and ups<16 and all(cur<=limit+limit*((ups>>(2*i))&3)//5
                               for i,(cur,limit) in enumerate(zip(pp,max_pp)))
            and sum(e[:6])<=510, 'unreviewed native party battle state')
    require(a[10:12] in ((b'\0\0',b'\x23\x23') if b.world not in ('hns','ee') else (b'\0\0',)),
            'unreviewed empty-slot PP residue')
    return dict(progress=progress,pp=pp,pp_ups=ups,friendship=g[9],
                evs=e[:6],ivs=u32(m,4)&IV_MASK,hp=hp,stats=tuple(stats))

def _fixed(raw,b):
    g,a,e,m=_parts(raw,b)
    # Only observed non-semantic empty-slot/ribbon normalizations may differ.
    ribbons=u32(m,8)
    require(ribbons in ((0,0x80000000) if b.world=='rr' else
                        (0x20000000,) if b.world in ('hns','ee') else (0,)),
            'unreviewed native ribbons')
    return (raw[:28],raw[28:32] if b.world=='rr' else
            (u16(raw,30)&0xc000 if b.world in ('hns','ee') else u16(raw,30)),
            g[:4],g[10:12],e[6:],m[:4],u32(m,4)&~IV_MASK)

def _replace(raw, b, state):
    g,a,e,m=(bytearray(x) for x in _parts(raw,b))
    put32(g,4,b.xp5+state.progress)
    g[8:10]=bytes((state.pp_ups,state.friendship))
    a[8:10]=bytes(state.pp)
    e[:6]=state.evs
    put32(m,4,(u32(m,4)&~IV_MASK)|state.ivs)
    tail=raw[80:86]+struct.pack('<7H',state.hp,*state.stats)
    if b.world=='rr':
        return raw[:32]+bytes(g+a+e+m)+tail
    header=bytearray(raw[:32])
    if b.world in ('hns','ee'):
        put16(header,30,(u16(header,30)&0xc000)|(state.stats[0]-state.hp))
    return pack_record(header,dict(G=g,A=a,E=e,M=m),tail)

def _template(origin, template, b):
    o=original(origin)
    g,a,e,m=_parts(template,b)
    require(template[:8]==origin[:8] and template[18:28]==origin[18:28]
            and template[8:18].split(b'\xff',1)[0]==origin[8:18].split(b'\xff',1)[0],
            'native view is not the same Trainer/PID/nickname')
    # A destination may present a different location or ball marker. Its
    # validated display marker must not be mistaken for newly captured data.
    _,_,src=unpack_record(origin)
    om=src['M']
    expected=om[:4] if b.world=='fr' else (
        bytes((om[0],0xd1 if b.world=='ee' else 0xd7 if b.world=='hns' else om[1]))+
        struct.pack('<H',u16(om,2)&~0x7800))
    require(m[:4]==expected,'native catch projection mismatch')
    _dynamic(template,b)
    return o

def project(origin, template, b):
    """Write an origin card into the exact destination view template."""
    o=_template(origin,template,b)
    native=_replace(template,b,o)
    require(restore(origin,native,template,b)==origin,'non-invertible projection')
    return native

def restore(origin, native, template, b):
    """Reconcile a genuine destination card, retaining all origin-private data."""
    from dataclasses import replace
    o=_template(origin,template,b)
    require(_fixed(native,b)==_fixed(template,b),'native provenance/format changed')
    state=replace(o,**_dynamic(native,b))
    _,_,p=unpack_record(origin)
    g,a,e,m=(bytearray(p[k]) for k in 'GAEM')
    put32(g,4,135+state.progress)
    g[8:10]=bytes((state.pp_ups,state.friendship))
    a[8:10]=bytes(state.pp)
    e[:6]=state.evs
    put32(m,4,(u32(m,4)&~IV_MASK)|state.ivs)
    result=pack_record(origin[:32],dict(G=g,A=a,E=e,M=m),
                       origin[80:86]+struct.pack('<7H',state.hp,*state.stats))
    require(original(result)==state,'origin reconciliation drift')
    return result

def card_in_save(rom, flash, pid, ot):
    b=bound_profile(rom)
    generation,sections=checked_sections(flash,b.layout)
    off=sections[1]+b.party
    count=u32(flash,off-4)
    require(1<=count<=6,'bad native party count')
    cards=[flash[off+100*i:off+100*(i+1)] for i in range(count)]
    matching=[(off+i*100,c) for i,c in enumerate(cards)
              if (u32(c,0),u32(c,4))==(pid,ot)]
    require(len(matching)==1,'native PID/OT missing or duplicated')
    offset,card=matching[0]
    _parts(card,b)
    return b,generation,sections,offset,card

def read_native(rom,flash,origin,template):
    o=original(origin)
    b,generation,_,_,card=card_in_save(rom,flash,o.pid,o.ot)
    return generation,restore(origin,card,template,b)

def stage_native(rom,flash,origin,template):
    """Replace an existing bound party slot, not insert or publish a card."""
    o=original(origin)
    b,gen,sections,off,prior=card_in_save(rom,flash,o.pid,o.ot)
    require(_fixed(prior,b)==_fixed(template,b),'destination provenance conflicts')
    result=bytearray(flash)
    result[off:off+100]=project(origin,template,b)
    s=sections[1]
    put16(result,s+0xff6,checksum(result[s:s+b.layout[1][1]]))
    require(read_native(rom,result,origin,template)==(gen,origin),'native Flash readback failed')
    return bytes(result)


