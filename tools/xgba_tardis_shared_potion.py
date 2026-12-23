"""Restricted semantic first-trip proof: trainer identity + one Potion.

Exact original fixtures only; no general save converter, party/box transfer or
production frontend integration. Preserve both native save formats and reject
unreviewed or incompatible data before writing any destination.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import argparse,struct,json
from xgba_whole_hns_profile import hns_slot,hns_potion,EXPECTED_TABLE,HNS_SHA
from xgba_whole_rocket_transfer import checksum,durable_write,flush_directory

FR_SHA='3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac'
HNS_FIXTURE='ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83'
FR_FIXTURE='38b4c9587f5953ebd9dd857ebc839771ba7ec9a3efd1dfa91a273dacbce1f487'
FR_TABLE=0x3fec94
FR_LAYOUT=((0,3876),(0,3968),(3968,3968),(7936,3968),(11904,3816),(0,3968),(3968,3968),(7936,3968),(11904,3968),(15872,3968),(19840,3968),(23808,3968),(27776,3968),(31744,2000))
SIG=0x08012025
FR_ITEM=13  # Potion in original FireRed; H&S Potion is ID 28.
FR_ITEMS=0x310
FR_ITEMS_COUNT=42
def digest(b):return sha256(b).hexdigest()

def checked_sections(raw, layout):
    if len(raw)!=131072:raise ValueError('Expected exact native 128 KiB Flash')
    valid=[];observed=[]
    for bank in (0,0xe000):
        slots={};bad=False
        for off in range(bank,bank+0xe000,4096):
            sid,crc,sig,generation=struct.unpack_from('<HHII',raw,off+0xff4)
            if sig!=SIG or sid>=14:bad=True;continue
            observed.append(generation)
            if sid in slots or checksum(raw[off:off+layout[sid][1]])!=crc:bad=True
            slots[sid]=(off,generation)
        if not bad and len(slots)==14 and len({g for _,g in slots.values()})==1:
            valid.append((slots[0][1],{i:off for i,(off,_) in slots.items()}))
    if not valid or (len(valid)==2 and valid[0][0]==valid[1][0]):raise ValueError('No unique valid native save bank')
    gen,slots=max(valid,key=lambda r:r[0])
    if any(g>gen for g in observed):raise ValueError('Newer corrupt or incomplete save bank refused')
    return gen,slots

@dataclass(frozen=True)
class Identity:
    name:bytes
    gender:int
    trainer_id:bytes

def identity(raw,off):
    name=raw[off:off+8];gender=raw[off+8];tid=raw[off+10:off+14]
    # This proof supports the common Gen III Latin subset only. Do not silently
    # transliterate expanded or unknown character sets.
    if 255 not in name or not name.index(255) or any(v not in (0,*range(0xbb,0xef)) for v in name[:name.index(255)]) or gender not in (0,1):
        raise ValueError('Unsupported trainer name or gender for restricted route')
    return Identity(name,gender,tid)

def fr_read(rom,raw):
    image=Path(rom).read_bytes()
    if digest(image)!=FR_SHA:raise ValueError('Wrong original FireRed executable SHA')
    if tuple(struct.iter_unpack('<HH',image[FR_TABLE:FR_TABLE+56]))!=FR_LAYOUT:raise ValueError('FireRed embedded save table differs')
    gen,slots=checked_sections(raw,FR_LAYOUT)
    z,b=slots[0],slots[1]
    x,y,g,m=struct.unpack_from('<hhBB',raw,b)
    if (x,y,g,m)!=(6,8,3,0):raise ValueError('Restricted route requires original Pallet arrival')
    if raw[b+0x34]!=0:raise ValueError('Party migration is not implemented; refuse nonempty party')
    key=struct.unpack_from('<H',raw,z+0xf20)[0]
    items=[(i,n^key) for i,n in struct.iter_unpack('<HH',raw[b+FR_ITEMS:b+FR_ITEMS+FR_ITEMS_COUNT*4])]
    if any(item!=(0,0) for item in items[1:]) or items[0] not in ((0,0),(FR_ITEM,1)):
        raise ValueError('Only the exact empty Items slot or one Potion is supported')
    return gen,slots,identity(raw,z),items[0][1],key

def fr_edit(rom,raw,who,qty):
    gen,slots,_,old,key=fr_read(rom,raw)
    if qty not in (0,1):raise ValueError('Only bounded Potion quantities are supported')
    z,b=slots[0],slots[1]
    out=bytearray(raw);out[z:z+8]=who.name;out[z+8]=who.gender;out[z+10:z+14]=who.trainer_id
    struct.pack_into('<HH',out,b+FR_ITEMS,FR_ITEM if qty else 0,qty^key)
    for sid in (0,1):
        off=slots[sid];struct.pack_into('<H',out,off+0xff6,checksum(out[off:off+FR_LAYOUT[sid][1]]))
    final=fr_read(rom,out)
    if (final[0],final[2],final[3])!=(gen,who,qty):raise ValueError('FireRed edit did not round-trip')
    allowed={*range(z,z+9),*range(z+10,z+14),z+0xff6,z+0xff7,*range(b+FR_ITEMS,b+FR_ITEMS+4),b+0xff6,b+0xff7}
    if any(a!=c and i not in allowed for i,(a,c) in enumerate(zip(raw,out))):raise ValueError('Unexpected FireRed save mutation')
    return bytes(out)

def hns_read(rom,raw):
    active=hns_slot(rom,raw)
    gen,slots=checked_sections(raw,EXPECTED_TABLE)
    if active.generation!=gen or slots[1]!=active.start or (active.x,active.y,active.group,active.map)!=(20,12,0,0):raise ValueError('Restricted route requires original outdoor New Bark')
    if raw[slots[1]+0x238]!=0:raise ValueError('Party migration is not implemented; refuse nonempty party')
    return gen,identity(raw,slots[0]),active.potion_qty

def stage_forward(hns_rom,fr_rom,hns,fr):
    # Exact fictional fixtures, not a general bag/box migration. No extra
    # species, forms, items, boxes or story values are projected by this proof.
    if digest(hns)!=HNS_FIXTURE or digest(fr)!=FR_FIXTURE:raise ValueError('Unsupported or changed fixture; no trainer or Pokémon discarded')
    _,who,n=hns_read(hns_rom,hns);_,_,_,m,_=fr_read(fr_rom,fr)
    if (n,m)!=(1,0):raise ValueError('Expected sole source Potion')
    a=hns_potion(hns_rom,hns,0);b=fr_edit(fr_rom,fr,who,1)
    if hns_read(hns_rom,a)[2]!=0 or fr_read(fr_rom,b)[3]!=1:raise ValueError('Failed semantic conservation')
    return a,b,who

def stage_return(hns_rom,fr_rom,hns_debited,fr_resaved,who):
    _,hwho,n=hns_read(hns_rom,hns_debited);_,_,fwho,qty,_=fr_read(fr_rom,fr_resaved)
    if hwho!=who or fwho!=who or n!=0:raise ValueError('Shared trainer identity or source ledger changed')
    h=hns_potion(hns_rom,hns_debited,1) if qty else hns_debited
    f=fr_edit(fr_rom,fr_resaved,who,0) if qty else fr_resaved
    if hns_read(hns_rom,h)[2]!=qty or fr_read(fr_rom,f)[3]!=0:raise ValueError('Return conservation failed')
    return h,f

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('hns_rom',type=Path);p.add_argument('fr_rom',type=Path);p.add_argument('hns_fixture',type=Path);p.add_argument('fr_fixture',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    src=a.hns_fixture.read_bytes();dst=a.fr_fixture.read_bytes()
    h,f,who=stage_forward(a.hns_rom,a.fr_rom,src,dst)
    a.output.mkdir(exist_ok=False)
    durable_write(a.output/'hns-debited.private.sav',h);durable_write(a.output/'fr-credited.private.sav',f)
    durable_write(a.output/'staged.json',json.dumps({'kind':'restricted-test-only','source_before':digest(src),'destination_before':digest(dst),'source_after':digest(h),'destination_after':digest(f),'semantic_item':'Potion','source_id':28,'destination_id':13,'quantity':1,'trainer_identity_preserved':True},sort_keys=True).encode()+b'\n')
    flush_directory(a.output)
    print('PASS_TARDIS_SHARED_POTION_STAGED identity=1 source=0 destination=1 transaction_committed=0')
if __name__=='__main__':main()
