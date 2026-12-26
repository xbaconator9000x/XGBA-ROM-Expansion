"""Private exact-source foreign species resources; no game assets included.

Build a target-bound resource manifest, not a species-id translation or
destination battle adapter. Raw data retains origin namespace, never assigns
the same integers to different games.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from xgba_resource_sidecar import load_manifest,iter_resource_chunks
from xgba_expansion_trainer_pages import private_create

SOURCE = '2acb9cfc6e31400a6fe254cb2f0f061e9e997849a647c39a77cd0e897b2e965c'
PREFIX = 'ghost-grey.1.0.5.species.0001.'
TARGETS = {'firered-stock': '3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac',
           'firered-r51': '9c1fb82a8dd6fde8e1dbdd38833d851f43d33cc4332c4d7a5ba7c083cf491ad3'}
def digest(b): return hashlib.sha256(b).hexdigest()

def check(ok, msg):
    if not ok: raise ValueError(msg)

def lz_page(rom, ptr, size):
    """Bound an exact 0x10 stream; reject truncated/overflow backreferences."""
    at = ptr - 0x08000000
    check(0 <= at <= len(rom)-4 and ptr%4 == 0, 'bad source graphics pointer')
    check(rom[at]==16 and int.from_bytes(rom[at+1:at+4],'little')==size,'bad source graphics geometry')
    i=at+4; out=bytearray()
    while len(out)<size:
        check(i<len(rom),'truncated graphics flags')
        flags=rom[i];i+=1
        for bit in range(7,-1,-1):
            if len(out)==size: break
            if flags&(1<<bit):
                check(i+2<=len(rom),'truncated graphics backreference')
                a,b=rom[i:i+2];i+=2
                n=(a>>4)+3; d=((a&15)<<8|b)+1
                check(d<=len(out) and len(out)+n<=size,'bad source graphics backreference')
                for _ in range(n):out.append(out[-d])
            else:
                check(i<len(rom),'truncated graphics literal')
                out.append(rom[i]);i+=1
    return bytes(out)

def extract(rom):
    check(len(rom)==33554432 and digest(rom)==SOURCE,'exact Ghost Grey 1.0.5 donor required')
    # Pinned runtime references, not just offsets copied from FireRed.
    for site,addr in [(0x128,0x082350AC),(0x12c,0x0823654C),(0x130,0x0823730C),
                      (0x134,0x082380CC),(0x1cc,0x08900000),(0x148,0x08901800)]:
        check(struct.unpack_from('<I',rom,site)[0]==addr,'source registry drift')
    stats=rom[0x254784+28:0x254784+56]
    name=rom[0x245ee0+11:0x245ee0+22]
    check(name.split(b'\xff')[0]==bytes.fromhex('cce3ebe0d9e8'),'not native Rowlet')
    check(tuple(stats[:8])==(45,49,49,45,65,65,12,7),'unexpected native species profile')
    resources={'base-stats.raw':stats,'name.raw':name}
    provenance={}
    for kind,table,size,tag in [('front.tiles',0x2350ac,2048,1),('back.tiles',0x23654c,2048,1),
                                ('normal.palette',0x23730c,32,1),('shiny.palette',0x2380cc,32,501)]:
        ptr=struct.unpack_from('<I',rom,table+8)[0]
        check(struct.unpack_from('<H',rom,table+8+(6 if size==2048 else 4))[0]==tag,'graphics registry tag drift')
        resources[kind]=lz_page(rom,ptr,size);provenance[kind]=f'{ptr:08x}'
    for move in (33,45):
        resources[f'move.{move:04x}.raw']=rom[0x900000+12*move:0x900000+12*(move+1)]
        resources[f'move.{move:04x}.name']=rom[0x901800+13*move:0x901800+13*(move+1)]
    for ability in sorted(set(stats[22:24])):
        resources[f'ability.{ability:04x}.name']=rom[0x950000+13*ability:0x950000+13*(ability+1)]
    metadata={'schema':'xgba-foreign-species-v1','origin':{'id':'ghost-grey-1.0.5','sha256':SOURCE},
              'semantic':'ghost-grey:rowlet','native_species_id':1,'type_ids':[12,7],
              'stats_order_hp_atk_def_speed_spatk_spdef':list(stats[:6]),
              'ability_ids':list(stats[22:24]),'move_ids':[33,45],
              'graphics_provenance':provenance,'resource_sha256':{k:digest(v) for k,v in resources.items()},
              'destination_mapping':'unallocated','battle_effect_mapping':'unverified'}
    resources['profile.json']=(json.dumps(metadata,sort_keys=True,separators=(',',':'))+'\n').encode()
    return {PREFIX+k:v for k,v in resources.items()}

def build(rom,target,output):
    check(target in TARGETS or target=='shared-origin','unreviewed destination identity')
    output=Path(output)
    check(not output.exists(),'private output must be new')
    pages=extract(rom)
    if target=='shared-origin':
        from xgba_shared_species_store import build as build_shared
        return build_shared(pages,output)
    output.mkdir(mode=0o700,parents=False)
    blob=output/'resources.bin'; manifest=output/'manifest.json'
    rows=[]; at=32*1024*1024
    with private_create(blob) as f:
        f.seek(at)
        for key,page in sorted(pages.items()):
            f.write(page);rows.append(dict(id=key,offset=at,length=len(page),sha256=digest(page)));at+=len(page)
    identity=dict(id=target,sha256=TARGETS[target])
    with private_create(manifest,text=True) as f:
        json.dump(dict(format='xgba-resource-manifest',version=1,source_identity=identity,data_file=blob.name,resources=rows),f)
    m=load_manifest(manifest,identity)
    for key,page in pages.items():
        check(b''.join(iter_resource_chunks(m,key,256))==page,'resource verification failure')
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('ghost',type=Path);p.add_argument('target',choices=(*TARGETS,'shared-origin'));p.add_argument('output',type=Path)
    a=p.parse_args();print(build(a.ghost.read_bytes(),a.target,a.output))
