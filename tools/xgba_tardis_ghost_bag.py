"""Exact Ghost Grey 1.0.5 native Flash regional bag custody.

Only the three literal ordinary ball identities are reviewed for sharing.
Renamed/restyled medicine, stones, Ghost Ball, every native TM/HM and candy
remain origin-local. This is a checkpoint adapter, not resident RAM wiring.
"""
from hashlib import sha256
import struct
from regional_bag import partition, project, depart
from xgba_tardis_machine_bag import Profile, Rule
from xgba_tardis_shared_potion import FR_LAYOUT, checked_sections, checksum
from xgba_shared_item_catalogue import GG_ID, PROFILES

PIN=PROFILES[GG_ID][0]
BASE=0x3db028
KEY=0xf20
FIELDS={'items':(0x310,42,1),'key':(0x3b8,30,2),'balls':(0x430,13,3),
        'machines':(0x464,58,4),'berries':(0x54c,43,5)}
REVIEWS={
    1:('MASTER_BALL','cfb03127adb6ba10d2350311cfe51b7a0b458c90ef581fe7d98ea7df9592f34d'),
    3:('GREAT_BALL','e3afc92b486e1433780b43a499384d40752540095963afe6741beb0875d68945'),
    4:('POKE_BALL','c55627e2e6c5431c75f7aefe23ec319d05a54e176103d0c124bea3a226ecf79e'),
}
PROFILE=Profile('ghost-grey',PIN,tuple(Rule(i,'item:'+n,'single-use') for i,(n,_) in REVIEWS.items()))
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(b):return sha256(b).hexdigest()
def validate_rom(rom):
    require(len(rom)==0x2000000 and digest(rom)==PIN,'Exact Ghost Grey 1.0.5 original donor required')
    require(tuple(struct.iter_unpack('<HH',rom[0x3fec94:0x3fec94+56]))==FR_LAYOUT,'Ghost native Flash section table drift')
    require(struct.unpack_from('<I',rom,0x1c8)[0]==0x08000000+BASE,'Ghost native item table drift')
    # Exact stock-compatible capture routine, not a raw-ID coincidence.
    require(digest(rom[0xa1e1c:0xa2e1c])=='186b3a5b2f03a22b15d6f95db196665af7b557e493f63dc286b13e77b9450d86','Ghost native capture routine changed')
    for i,(_,expected) in REVIEWS.items():
        r=rom[BASE+i*44:BASE+(i+1)*44]
        require(digest(r)==expected and r[26]==3 and struct.unpack_from('<I',r,36)[0]==0x080a1e1d,'Ghost reviewed ball identity changed')
def slots(rom,raw):
    validate_rom(rom)
    g,s=checked_sections(raw,FR_LAYOUT)
    key=struct.unpack_from('<H',raw,s[0]+KEY)[0]
    arrays={};seen=set()
    for name,(off,count,pocket) in FIELDS.items():
        rows=tuple((i,q^key) for i,q in struct.iter_unpack('<HH',raw[s[1]+off:s[1]+off+count*4]))
        empty=False
        for i,q in rows:
            if not i:
                require(q==0,'Ghost encrypted blank slot malformed');empty=True;continue
            require(not empty,'Ghost native pocket holes refused')
            require(i not in seen and 0<i<=374 and 0<q<=999,'Ghost native duplicate or quantity invalid')
            require(rom[BASE+i*44+26]==pocket,'Ghost native item in wrong pocket')
            require(name!='key' or q==1,'Ghost native key item quantity invalid')
            seen.add(i)
        arrays[name]=rows
    keys=dict(arrays['key'])
    require(not any(i for i,q in arrays['machines']) or keys.get(364)==1,'Ghost native machines require TM Case')
    require(not any(i for i,q in arrays['berries']) or keys.get(365)==1,'Ghost native berries require candy case')
    return g,s,key,arrays
def native(rom,raw):
    g,s,_,a=slots(rom,raw)
    return g,s,tuple((k,i,q) for k,r in a.items() for i,q in r if i)
def capture(rom,raw):
    return partition(PROFILE,native(rom,raw)[2])
def stage_depart(rom,raw,ledger,generation,next_profile):
    """Regional ledger departure reads exact native quantities, including local keys/TMs."""
    return depart(ledger,PROFILE,native(rom,raw)[2],generation,next_profile)
def rewrite(rom,raw,ledger,*,expected_sha,expected_save_generation):
    """Immutable projection; write only reviewed ball rows and active CRC.

    Destination local custody must match its existing authenticated native
    checkpoint exactly. The caller commits/rolls back this staged byte string
    under the active transaction ledger. Unsupported quantities/holes refuse.
    """
    require(ledger.active==PROFILE.name,'Ghost bag projection not active')
    require(digest(raw)==expected_sha,'Stale Ghost destination checkpoint')
    g,s,key,a=slots(rom,raw)
    require(g==expected_save_generation,'Stale Ghost native generation')
    shared,local=project(ledger,PROFILE)
    current=tuple((k,i,q) for k,r in a.items() for i,q in r if i)
    require(partition(PROFILE,current)[1]==local,'Ghost destination regional custody mismatch')
    wanted=dict(shared.native)
    require(all(i in REVIEWS and 1<=q<=99 for i,q in wanted.items()),'Ghost reviewed ball stack projection limit')
    rows=list(a['balls']);before=tuple(rows)
    for j,(i,q) in enumerate(rows):
        if i in REVIEWS:rows[j]=(i,wanted[i]) if i in wanted else (0,0)
    for i,q in shared.native:
        if i not in {x for x,_ in rows}:
            require((0,0) in rows,'Ghost balls pocket capacity')
            rows[rows.index((0,0))]=(i,q)
    occupied=[j for j,(i,q) in enumerate(rows) if i]
    require(not occupied or all(i for i,q in rows[:max(occupied)+1]),'Ghost projection would hide local ball slot')
    out=bytearray(raw);allowed=set();off=s[1]+FIELDS['balls'][0]
    for j,(old,new) in enumerate(zip(before,rows)):
        if old!=new:
            at=off+j*4;struct.pack_into('<HH',out,at,new[0],new[1]^key);allowed.update(range(at,at+4))
    if allowed:
        at=s[1]+0xff6;struct.pack_into('<H',out,at,checksum(out[s[1]:s[1]+FR_LAYOUT[1][1]]));allowed.update((at,at+1))
    require(checked_sections(out,FR_LAYOUT)==(g,s),'Ghost active save bank changed')
    require(capture(rom,out)==(tuple(x for x in shared.ledger if x not in shared.escrow),local),'Ghost bag projection readback differs')
    require(all(x==y or j in allowed for j,(x,y) in enumerate(zip(raw,out))),'Ghost write escaped reviewed bytes')
    return bytes(out)
