"""Radical Red 4.1 native extended bag checkpoint adapter.

CFRU extension layout is independently pinned to RR's native descriptor and
save routine. Fixed extra sectors and authenticated active bank tails are not
covered by ordinary section CRC; full Flash SHA and exact allowed offsets
are checked before/after projection. No resident RAM transaction is installed.
"""
from hashlib import sha256
import struct
from regional_bag import partition, project, depart
from xgba_tardis_machine_bag import Profile, Rule
from xgba_tardis_rr_party_witness import RR_SHA, RR_LAYOUT, RR_SECTOR_TABLE
from xgba_tardis_shared_potion import checked_sections
from xgba_tardis_unbound_bag_witness import EXT_BASE, POCKETS, TAILS, extension
from xgba_shared_item_catalogue import RR_ID, PROFILES

PIN=RR_SHA
BASE=PROFILES[RR_ID][1]
DESCRIPTOR=0x1147e08
REVIEWS={
  1:('MASTER_BALL','balls','cfb03127adb6ba10d2350311cfe51b7a0b458c90ef581fe7d98ea7df9592f34d'),
  2:('ULTRA_BALL','balls','26773ab14aebab51fbc65d40567ba76bfb3bcfff7ffda1bcb09bd7845b790ff1'),
  3:('GREAT_BALL','balls','e3afc92b486e1433780b43a499384d40752540095963afe6741beb0875d68945'),
  4:('POKE_BALL','balls','c55627e2e6c5431c75f7aefe23ec319d05a54e176103d0c124bea3a226ecf79e'),
 13:('POTION','items','240afbcb465041245bc2ef5e085e2cf5b06163f655bb3923b36a0581c8fbdf0a'),
}
PROFILE=Profile('radical-red',PIN,tuple(Rule(i,'item:'+name,'single-use') for i,(name,_,_) in REVIEWS.items()))
# All 5 native pockets; explicit local names are stable with the UB adapter.
FIELDS={name:(address-EXT_BASE,count,idx+1) for idx,(name,address,count) in enumerate(POCKETS)}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(b):return sha256(b).hexdigest()

def validate_rom(rom):
    require(len(rom)==0x2000000 and digest(rom)==PIN,'Exact Radical Red 4.1 donor required')
    require(tuple(struct.iter_unpack('<HH',rom[RR_SECTOR_TABLE:RR_SECTOR_TABLE+56]))==RR_LAYOUT,'RR native bank descriptor drift')
    require(tuple(struct.iter_unpack('<II',rom[DESCRIPTOR:DESCRIPTOR+40]))==tuple((a,n) for _,a,n in POCKETS),'RR native pocket descriptor drift')
    require(struct.unpack_from('<I',rom,0x1c8)[0]==0x08000000+BASE,'RR native item table drift')
    # Native extended sector save handler computes ordinary CRC before copying
    # the 0xcc / 0x258 / 0xba0 tails and then writes fixed sectors 30/31.
    # The full native handler and extension initialisation are independently pinned.
    for off,length,expected in (
      (0x10b8cb4,0x154,'6563a80a9f8754872a73ea53464baf1348e483eb9af285d73dd62ded3ce20bd7'),
      (0x10b8e08,0x134,'9707c38c1927aa6f15ea079f023d3cb015e878a143cf45b4746566e3c905ceb2'),
      (0xa1e1c,4096,'3c584efb3b0cff31a79790a9aa2bd42cac229fe294edd84db78c773ec96e1ab1'),
      (0xa16e0,0x100,'99d281acc7a9df9a154ba5880e7453d6a51ce0c41b1421772d8a77e2a4755e35')):
        require(digest(rom[off:off+length])==expected,'RR native storage/capture/medicine handler drift')
    for i,(_,name,expected) in REVIEWS.items():
        row=rom[BASE+i*44:BASE+(i+1)*44]
        require(digest(row)==expected and row[26]==FIELDS[name][2],'RR reviewed item identity drift')
        require(row[24]==0,'RR reviewed item not ordinary consumable')

def offsets(s):
    result=tuple(at for i,a,z in TAILS for at in range(s[i]+a,s[i]+z))+tuple(at for i in (30,31) for at in range(i*4096,i*4096+0xff0))
    require(len(result)==0x2ea4 and len(set(result))==len(result),'RR extension address map mismatch')
    return result

def slots(rom,raw):
    validate_rom(rom)
    g,s=checked_sections(raw,RR_LAYOUT)
    ext=extension(raw,s);ix=offsets(s)
    require(ext==bytes(raw[i] for i in ix),'RR extension reconstruction mismatch')
    # The native save handler zeroes 16 trailing bytes of both extra sectors.
    require(all(raw[i*4096+0xff0:(i+1)*4096]==bytes(16) for i in (30,31)),'RR unreviewed fixed bag sector footer')
    arrays={};seen=set()
    for name,(off,count,pocket) in FIELDS.items():
        rows=tuple(struct.iter_unpack('<HH',ext[off:off+count*4]));require(len(rows)==count,'RR native pocket truncated')
        vacant=False
        for i,q in rows:
            if not i:
                require(q==0,'RR native unencrypted vacancy malformed');vacant=True;continue
            require(not vacant,'RR native pocket hole refused')
            require(i not in seen and 0<i<=749 and 1<=q<=999,'RR native duplicate or quantity invalid')
            require(rom[BASE+i*44+26]==pocket,'RR native item wrong pocket')
            require(name!='keys' or q==1,'RR key item quantity invalid')
            seen.add(i)
        arrays[name]=rows
    keys=dict(arrays['keys'])
    require(not any(i for i,q in arrays['machines']) or keys.get(364)==1,'RR native machines require TM Case')
    require(not any(i for i,q in arrays['berries']) or keys.get(365)==1,'RR native berries require Berry Pouch')
    return g,s,ix,arrays

def native(rom,raw):
    g,s,_,a=slots(rom,raw)
    return g,s,tuple((k,i,q) for k,r in a.items() for i,q in r if i)
def capture(rom,raw):return partition(PROFILE,native(rom,raw)[2])
def stage_depart(rom,raw,ledger,generation,next_profile):
    return depart(ledger,PROFILE,native(rom,raw)[2],generation,next_profile)

def rewrite(rom,raw,ledger,*,expected_sha,expected_save_generation):
    require(ledger.active==PROFILE.name,'RR bag projection not active')
    require(digest(raw)==expected_sha,'Stale RR destination checkpoint')
    g,s,ix,a=slots(rom,raw)
    require(g==expected_save_generation,'Stale RR native generation')
    shared,local=project(ledger,PROFILE)
    current=tuple((k,i,q) for k,r in a.items() for i,q in r if i)
    require(partition(PROFILE,current)[1]==local,'RR destination regional custody mismatch')
    wanted=dict(shared.native)
    require(all(i in REVIEWS and 1<=q<=99 for i,q in wanted.items()),'RR reviewed consumable stack projection limit')
    out=bytearray(raw);allowed=set()
    for name in ('items','balls'):
        before=a[name];rows=list(before)
        for j,(i,q) in enumerate(rows):
            if i in REVIEWS:rows[j]=(i,wanted[i]) if i in wanted else (0,0)
        for i,q in shared.native:
            if REVIEWS[i][1]==name and i not in {x for x,_ in rows}:
                require((0,0) in rows,'RR native pocket capacity');rows[rows.index((0,0))]=(i,q)
        occupied=[j for j,(i,q) in enumerate(rows) if i]
        require(not occupied or all(i for i,q in rows[:max(occupied)+1]),'RR projection would hide local item')
        for j,(old,new) in enumerate(zip(before,rows)):
            if old!=new:
                start=FIELDS[name][0]+j*4
                for at,value in zip(ix[start:start+4],struct.pack('<HH',*new)):
                    out[at]=value;allowed.add(at)
    require(checked_sections(out,RR_LAYOUT)==(g,s),'RR core checksum or save bank changed')
    require(capture(rom,out)==(tuple(x for x in shared.ledger if x not in shared.escrow),local),'RR bag projection readback differs')
    require(all(x==y or j in allowed for j,(x,y) in enumerate(zip(raw,out))),'RR writer escaped native extension')
    return bytes(out)
