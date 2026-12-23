"""Stage one fictional native New Bark party member + Potion for the joined trip.
Exact fixtures, same OT/trainer; no original save changed. No transaction
published until the independent native witness accepts both return saves.
"""
import argparse,struct,json
from pathlib import Path
from xgba_tardis_party import *
from xgba_tardis_shared_potion import HNS_FIXTURE,FR_ITEMS,FR_ITEM,FR_ITEMS_COUNT,durable_write,flush_directory
from xgba_whole_hns_profile import hns_potion,hns_slot,starter_witness

def stage_joined(hns_rom,fr_rom,new_bark,rival,fr_pallet):
    if digest(new_bark)!=HNS_FIXTURE:raise ValueError('Exact New Bark fixture required')
    credited,record=stage(hns_rom,fr_rom,rival,fr_pallet)
    hn,hs=checked_sections(new_bark,EXPECTED_TABLE);rn,rs=checked_sections(rival,EXPECTED_TABLE);b=hs[1]
    if identity(new_bark,hs[0])!=identity(rival,rs[0]) or new_bark[b+HNS_PARTY_COUNT]!=0 or hns_slot(hns_rom,new_bark).potion_qty!=1:raise ValueError('Source trainer, party or medicine mismatch')
    out=bytearray(new_bark);out[b+HNS_PARTY_COUNT]=1;out[b+HNS_PARTY:b+HNS_PARTY+100]=record
    flag_no=0x0890; rel=0x198c+flag_no//8-EXPECTED_TABLE[2][0];fo=hs[2]+rel;out[fo]|=1<<(flag_no%8)
    allow={b+HNS_PARTY_COUNT,fo,*range(b+HNS_PARTY,b+HNS_PARTY+100)}
    for sid in [1,2]:
        p=hs[sid];put16(out,p+0xff6,checksum(out[p:p+EXPECTED_TABLE[sid][1]]));allow.update((p+0xff6,p+0xff7))
    if any(a!=b and i not in allow for i,(a,b) in enumerate(zip(new_bark,out))):raise ValueError('Unexpected seeded source mutation')
    count,flag,active=starter_witness(hns_rom,out)
    if (count,flag,active.generation,active.group,active.map)!=(1,True,hn,0,0):raise ValueError('Seeded native fixture inconsistent')
    # Credit the Potion with the real FR encryption key. Native layout/ROM
    # profile checked by stage() and original FR pocket reader.
    _,fs,_,empty,key=fr_read(fr_rom,fr_pallet);f=bytearray(credited);p=fs[1];struct.pack_into('<HH',f,p+FR_ITEMS,FR_ITEM,1^key);put16(f,p+0xff6,checksum(f[p:p+FR_LAYOUT[1][1]]));_,_,frec=fr_party(f)
    if not common_equal(decode(record,True),decode(frec,False)):raise ValueError('Party credit corrupted')
    return bytes(out),bytes(f)

def reconcile(hns_rom,fr_rom,seed,fr_saved):
    if digest(Path(hns_rom).read_bytes())!=HNS_SHA or digest(Path(fr_rom).read_bytes())!=FR_SHA:raise ValueError('Exact original ROM profile required')
    if digest(seed)!='a048cfd086e5dcbfab32ce2f57a9a3cb7d12bad4a364fd8316b8428451ea44ea':raise ValueError('Exact seeded fictional source required')
    gen,hs=checked_sections(seed,EXPECTED_TABLE);b=hs[1];source=seed[b+HNS_PARTY:b+HNS_PARTY+100]
    _,fs,frec=fr_party(fr_saved);key=u16(fr_saved,fs[0]+0xf20);items=struct.unpack_from('<HH',fr_saved,fs[1]+FR_ITEMS)
    if items!=(0,key) or any((i,qty^key)!=(0,0) for i,qty in struct.iter_unpack('<HH',fr_saved[fs[1]+FR_ITEMS:fs[1]+FR_ITEMS+FR_ITEMS_COUNT*4])):raise ValueError('Expected native Potion consumed exactly once with empty Items pocket')
    before=decode(source,True);after=decode(frec,False)
    if before.stats[0:2]!=(16,24) or after.stats[0:2]!=(24,24):raise ValueError('Expected actual native healing 16 to 24 HP')
    result=restore_hns(source,frec);h=bytearray(hns_potion(hns_rom,seed,0));h[b+HNS_PARTY:b+HNS_PARTY+100]=result;put16(h,b+0xff6,checksum(h[b:b+EXPECTED_TABLE[1][1]]));ng,ss=checked_sections(h,EXPECTED_TABLE)
    if ng!=gen or hns_slot(hns_rom,h).potion_qty!=0 or not common_equal(after,decode(h[ss[1]+HNS_PARTY:ss[1]+HNS_PARTY+100],True)):raise ValueError('Reconciled H&S data mismatch')
    return bytes(h)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);[p.add_argument(n,type=Path) for n in ('hns_rom','fr_rom','new_bark','rival','fr_pallet','output')];a=p.parse_args();s,f=stage_joined(a.hns_rom,a.fr_rom,a.new_bark.read_bytes(),a.rival.read_bytes(),a.fr_pallet.read_bytes());a.output.mkdir(exist_ok=False);durable_write(a.output/'hns-seeded.private.sav',s);durable_write(a.output/'fr-credited.private.sav',f);print(json.dumps({'seeded_fictional_hns':digest(s),'credited_fictional_fr':digest(f),'commit':False}));flush_directory(a.output)
