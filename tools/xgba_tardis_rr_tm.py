"""Opt-in, native-witnessed Radical Red TM35 reusable identity.

This profile extends the R73 checkpoint adapter only when explicitly selected.
The existing live host still treats all RR machines as regional: its RAM
allowlist has no TM write. Do not silently enable this profile in that host.
Native TM item and learned move are distinct origin-keyed identities. No
unsupported move execution or native party transfer is claimed.
"""
import struct
from dataclasses import replace
from hashlib import sha256
from xgba_tardis_machine_bag import Profile, Rule
from regional_bag import partition, project, depart
import xgba_tardis_rr_bag as rr
from xgba_tardis_rr_party_witness import RR_LAYOUT
from xgba_tardis_shared_potion import checked_sections

ORIGIN='radical-red.4.1'
ITEM=323
CASE=364
MOVE=53
SEMANTIC='tm:FLAMETHROWER'
POLICY='reusable'
ITEM_REF=ORIGIN+'.item.0143'
MOVE_REF=ORIGIN+'.move.0035'
PROFILE=Profile(rr.PROFILE.name,rr.PIN,rr.PROFILE.rules+(Rule(ITEM,SEMANTIC,POLICY),))
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(b):return sha256(b).hexdigest()

def validate_rom(rom):
    rr.validate_rom(rom)
    # Independently reviewed exact native registry entries and their actual
    # native menu/teaching witness. No claim that the obsolete stock TM table
    # (0x45a5a4, no native references) is the expanded RR runtime mapping.
    for off,n,h in (
      (rr.BASE+ITEM*44,44,'7f1da68e9fc7795f07c1bfc5b898d9a85768293719e331f18e6df78a0f893180'),
      (rr.BASE+CASE*44,44,'8543fec304a78dea71607fb3214c0da849c5b1df630647303dc729546f3f52fa'),
      (0x10eeedc+MOVE*17,17,'c083dd5ec88352f4d487dbaea4405b543a0de09d73a0795c1ba7c0e4706e7b69'),
      (0x11521d0+MOVE*12,12,'4c87194f669531ba1a8d5635ee27684af8d4ff10c31275953ae681d98fe655ac')):
        require(digest(rom[off:off+n])==h,'RR TM35 case/item/move identity drift')

def native(rom,raw):
    validate_rom(rom);g,s,rows=rr.native(rom,raw)
    require(all(k=='machines' and q==1 for k,i,q in rows if i==ITEM),'RR reusable TM quantity must be one')
    return g,s,rows
def capture(rom,raw):return partition(PROFILE,native(rom,raw)[2])
def stage_depart(rom,raw,ledger,generation,next_profile):
    return depart(ledger,PROFILE,native(rom,raw)[2],generation,next_profile)

def _write_rows(rom,raw,name,updates):
    """Internal exact extension-only row updates; no arbitrary caller IDs."""
    g,s,ix,arrays=rr.slots(rom,raw);require(name in ('keys','machines'),'RR unreviewed machine span')
    old=arrays[name];out=bytearray(raw);allowed=set()
    for j,new in updates.items():
        require(type(j)==int and 0<=j<len(old),'RR native machine index')
        require(new in ((0,0),(CASE,1)) if name=='keys' else new in ((0,0),(ITEM,1)),'RR unreviewed case/TM write')
        require(old[j] in ((0,0),(CASE,1)) if name=='keys' else old[j] in ((0,0),(ITEM,1)),'RR unrelated local row overwrite')
        off=rr.FIELDS[name][0]+4*j
        for at,v in zip(ix[off:off+4],struct.pack('<HH',*new)):out[at]=v;allowed.add(at)
    require(checked_sections(out,RR_LAYOUT)==(g,s),'RR core Flash bank changed')
    require(all(a==b or j in allowed for j,(a,b) in enumerate(zip(raw,out))),'RR machine writer escaped reviewed bytes')
    return bytes(out)

def teaching_fixture(rom,raw,*,expected_sha,expected_save_generation):
    """Explicit diagnostic item-only staging, NOT a native acquisition witness.

    Restrict the separately sourced ordinary RR save to a vacant TM/Key pocket.
    All party data, regular items and story state remain byte-identical.
    """
    require(digest(raw)==expected_sha,'stale RR teaching fixture')
    g,s,_=native(rom,raw);require(g==expected_save_generation,'stale RR teaching generation')
    _,_,_,a=rr.slots(rom,raw)
    require(not any(i for i,q in a['keys']+a['machines']),'RR teaching fixture requires empty TM and key pockets')
    out=_write_rows(rom,raw,'keys',{0:(CASE,1)})
    out=_write_rows(rom,out,'machines',{0:(ITEM,1)})
    require(capture(rom,out)==(tuple(sorted(capture(rom,raw)[0]+((SEMANTIC,POLICY,1),))),tuple(sorted(capture(rom,raw)[1]+(('keys',CASE,1),)))),'RR teaching fixture readback')
    return out

def rewrite(rom,raw,ledger,*,expected_sha,expected_save_generation):
    """Stage reviewed reusable TM ownership without translating raw slot numbers.

    Case must exist natively in the authenticated destination; no container
    auto-provisioning. Ordinary RR adapter composes the ball/Potion projection.
    Every unreviewed TM and all regional-local records keep their exact bytes.
    """
    require(ledger.active==PROFILE.name and digest(raw)==expected_sha,'stale RR TM destination')
    g,s,rows=native(rom,raw);require(g==expected_save_generation,'stale RR TM generation')
    shared,local=project(ledger,PROFILE)
    require(partition(PROFILE,rows)[1]==local,'RR local TM custody mismatch')
    want=dict(shared.native).get(ITEM,0);require(want in (0,1),'RR reusable TM cannot be stacked')
    prior=next((q for k,i,q in rows if i==ITEM),0)
    # R73 base policy still regards TM35 as local, preserve its exact old
    # row while running only that adapter's ordinary item projection.
    base_local=partition(rr.PROFILE,rows)[1]
    base_buckets=dict(ledger.buckets);base_buckets[PROFILE.name]=base_local
    base_ledger=replace(ledger,buckets=tuple(sorted(base_buckets.items())))
    out=rr.rewrite(rom,raw,base_ledger,expected_sha=expected_sha,expected_save_generation=g)
    if prior!=want:
        _,_,_,a=rr.slots(rom,out);arr=a['machines']
        if want:
            require(dict(a['keys']).get(CASE)==1,'RR native TM Case not owned')
            require((0,0) in arr,'RR native TM Case full')
            j=arr.index((0,0));new=(ITEM,1)
        else:
            j=arr.index((ITEM,1));new=(0,0)
            require(not any(i for i,q in arr[j+1:]),'RR TM removal would hide a local machine')
        out=_write_rows(rom,out,'machines',{j:new})
    require(capture(rom,out)==(tuple(x for x in shared.ledger if x not in shared.escrow),local),'RR reusable TM projection readback')
    return out

def party_cards(raw):
    g,s=checked_sections(raw,RR_LAYOUT);at=s[1]
    require(struct.unpack_from('<I',raw,at+0x34)[0]==2,'RR reviewed teaching fixture party count')
    return g,tuple(raw[at+0x38+i*100:at+0x38+(i+1)*100] for i in range(6))

def verify_teach(rom,before,after):
    """Native ordinary save witness: same specific Cyndaquil, one new move."""
    a,b=party_cards(before),party_cards(after)
    require(b[0]==a[0]+1,'RR teaching requires one completed native Save')
    _,old_sections=checked_sections(before,RR_LAYOUT)
    require(all(before[at:at+4096]==after[at:at+4096] for at in old_sections.values()),'RR previous native bank changed')
    require(rr.slots(rom,before)[3]==rr.slots(rom,after)[3],'RR native pocket rows changed after teaching')
    require(capture(rom,before)==capture(rom,after) and (SEMANTIC,POLICY,1) in capture(rom,after)[0],'RR TM was consumed or other pocket changed')
    first,last=a[1][0],b[1][0]
    require(struct.unpack_from('<H',first,32)[0]==155 and struct.unpack_from('<4H',first,44)==(33,43,0,0) and tuple(first[52:56])==(35,30,35,35),'RR native Cyndaquil pre-teach drift')
    require(a[1][1:]==b[1][1:],'other native party records changed')
    expected=bytearray(first);require(expected[41]<255,'RR friendship ceiling unsupported')
    expected[41]+=1;struct.pack_into('<H',expected,48,MOVE);expected[54]=15
    require(bytes(expected)==last,'RR native learned move, PP, friendship or other record drift')
    return dict(origin=ORIGIN,tm_ref=ITEM_REF,native_item_id=ITEM,semantic=SEMANTIC,policy=POLICY,
                learned_move_ref=MOVE_REF,native_move_id=MOVE,move_slot=2,pp=15,
                pid=struct.unpack_from('<I',last)[0],ot=struct.unpack_from('<I',last,4)[0],
                native_record_sha=digest(last),old_generation=a[0],new_generation=b[0])
