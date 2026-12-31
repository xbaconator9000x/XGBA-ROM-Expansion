"""Grouped actual cold verification of recovered historical guest projections.

Uses exact existing R51 transfer receipts, not a fabricated acquisition or
new resident transfer. Native bag/PC aliases are checked per version.
"""
import struct
from xgba_seven_world_admission import *
from xgba_tardis_shared_transition import FIELDS,FR_KEY,read_pocket,native
from xgba_tardis_fr_roster import FR_KEY_OFFSET
import xgba_tardis_unbound_bag_witness as ub
import xgba_tardis_odyssey_machine as od
from xgba_tardis_r51_resident_receipt import check as historical_check

PROJECTED={
 'firered':('021a2b121b474d013c01f8d68a43381fa8d1275a93362df7bc0f20b3b1e51cc1','d71e6ca3f962b2f4e7c107f46d5f03cd717b314803ca19d23064b755cdaadad9'),
 'unbound':('1f921d0b94311525fe93b7817b8fbbadb6aa17f90a7b8a0af24e191221e3a7d2','c1fd21a7bdec57fe629234e1a1078e506b51bb7f1a89ea04c20f441bfb41a7f0'),
 'odyssey':('aee3f43ca806b6cddc77b55311bb08f0eda6af4f8dcf613a2021995edcd5ac65','dd1487fa4b2a1c0325f8149537096d345b535981e99c0b4dfaf17c8aaf1d7df6'),
}
def ram_slice(raw,addr,size):
    at=addr-BASE;require(0<=at<=RAM-size,'native bag pointer outside EWRAM');return raw[at:at+size]

def bag_aliases(world,donor,flash,cold):
    if world=='firered':
        _,sec,_=native(flash,'fr')
        sb1,sb2=struct.unpack_from('<II',cold,RAM+0x5008)
        key=struct.unpack('<H',ram_slice(cold,sb2+FR_KEY_OFFSET,2))[0]
        for name,(off,n) in {**FIELDS['fr'],'keys':FR_KEY}.items():
            rows=tuple((i,q^key) for i,q in struct.iter_unpack('<HH',ram_slice(cold,sb1+off,4*n)) if i)
            require(rows==read_pocket(flash,sec,(off,n),'fr'),'native FR cold bag alias differs: '+name)
        return ('items','balls','machines','berries','keys')
    if world=='unbound':
        ub.exact_rom(donor);_,sec=ub.banks(flash);ex=ub.extension(flash,sec)
        for name,addr,n in ub.POCKETS:
            pos=addr-ub.EXT_BASE
            require(ram_slice(cold,addr,4*n)==ex[pos:pos+4*n],'native UB extended bag alias differs: '+name)
        return tuple(x[0] for x in ub.POCKETS)
    if world=='odyssey':
        od.validate_rom(donor)
        for ptr,count,expected in ((od.OD_MACHINE_LIVE_PTR,od.OD_MACHINE_COUNT,od.machine_rows(flash)),(od.OD_KEY_LIVE_PTR,od.OD_KEY_COUNT,od.key_rows(flash))):
            addr=struct.unpack('<I',ram_slice(cold,ptr,4))[0]
            require(tuple(struct.iter_unpack('<HH',ram_slice(cold,addr,4*count)))==expected,'native OD machine/key alias differs')
        return ('machines','keys')
    raise ValueError('unreviewed projected guest')

def verify_projected(world,donor,runtime,seed,cold):
    c=PROFILES[world]
    require(world in PROJECTED and (digest(donor),digest(runtime),digest(seed),digest(cold))==(c.donor_sha,c.runtime_sha,*PROJECTED[world]),'exact projected guest native receipt mismatch')
    require(len(cold)==SNAP and cold[RAM+IWRAM:RAM+IWRAM+FLASH]==seed,'projected guest cold Flash differs')
    g,sec,party,boxed,storage=native_read(c,donor,seed)
    require(cold[c.party_count_ram]==len(party) and cold[c.party_ram:c.party_ram+len(party)*100]==b''.join(party),'projected native live party differs')
    pc=struct.unpack_from('<I',cold,RAM+c.pc_ptr)[0]
    require(ram_slice(cold,pc,len(storage))==storage,'projected native live PC differs')
    pockets=bag_aliases(world,donor,seed,cold)
    return dict(world=world,generation=g,party_ids=tuple(uid(x) for x in party),boxed_ids=tuple((i,uid(x)) for i,x in boxed),flash_sha=digest(seed),cold_sha=digest(cold),party_sha=digest(b''.join(party)),storage_sha=digest(storage),native_reviewed_pockets=pockets,status='historical-projection-native-cold; not current-owner activation')

def batch(inputs,history):
    historical_check(Path(history))
    require(set(inputs)==set(PROJECTED),'all three exact recovered projected guests required')
    rows={w:verify_projected(w,*inputs[w]) for w in PROJECTED}
    a,b,c=(rows[w] for w in PROJECTED)
    require(len(a['party_ids'])==len(b['party_ids'])==1 and len(c['party_ids'])==3 and a['party_ids']==b['party_ids']==c['party_ids'][2:] and len(set(c['party_ids']))==3,'historical cross-world owner or local Odyssey pair differs')
    require(not any(r['boxed_ids'] for r in rows.values()),'historical projected PC differs')
    return rows
