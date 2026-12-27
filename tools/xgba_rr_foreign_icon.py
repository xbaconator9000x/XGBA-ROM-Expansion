"""Origin-keyed Ghost Rowlet party icon and exact RR reserved-slot binding.
No donor pixels are embedded. Destination palette is not overwritten.
"""
import struct,json
from pathlib import Path
from xgba_foreign_ghost_rowlet_pages import digest,check,SOURCE,PREFIX
from xgba_shared_species_store import load as load_shared
from xgba_resource_sidecar import iter_resource_chunks

BASE=0x08000000
TARGET='6d39fd3eacd366218d3beeef19625aa2f9dca61fb263faaace1d89811bcdba97'
ROWLET_ONLY_TARGET='3eb465a8084a0e981060b1df373501342ae224fe9ae85ea445e37c3990ca22b2'
ICON_FREE=0x1fe8000
def u32(b,o):return struct.unpack_from('<I',b,o)[0]
def rgb(v):return v&31,(v>>5)&31,(v>>10)&31
def extract_icon(ghost):
    check(len(ghost)==33554432 and digest(ghost)==SOURCE,'exact Ghost donor required for icon')
    check(tuple(u32(ghost,k) for k in (0x138,0x13c,0x140))==(0x083d37a0,0x083d3e80,0x083d4038),'Ghost icon anchor drift')
    check(u32(ghost,0x3d37a4)==0x08d3018c and ghost[0x3d3e81]==1 and u32(ghost,0x3d4040)==0x083d3760,'Ghost Rowlet icon row drift')
    icon=ghost[0xd3018c:0xd3058c];palette=ghost[0x3d3760:0x3d3780]
    pages={'icon.tiles':icon,'icon.palette':palette}
    pages['icon-profile.json']=json.dumps(dict(origin_sha=SOURCE,source_species=1,width=32,height=32,frames=2,resources={k:digest(v) for k,v in pages.items()}),sort_keys=True).encode()
    return {PREFIX+k:v for k,v in pages.items()}

def bind_icon(target,catalogue):
    check(digest(target) in (TARGET,ROWLET_ONLY_TARGET),'exact reviewed RR resident town build required')
    m=load_shared(catalogue)
    def read(k):return b''.join(iter_resource_chunks(m,PREFIX+k,256))
    p=json.loads(read('icon-profile.json'));icon=read('icon.tiles');pal=read('icon.palette')
    check(p['origin_sha']==SOURCE and p['source_species']==1 and (p['width'],p['height'],p['frames'])==(32,32,2),'origin icon metadata drift')
    check(digest(icon)==p['resources']['icon.tiles'] and digest(pal)==p['resources']['icon.palette'] and len(icon)==1024 and len(pal)==32,'icon content drift')
    check(tuple(u32(target,k) for k in (0x138,0x13c,0x140))==(0x097fe6cc,0x097fe164,0x083d4038),'RR icon anchor drift')
    slot=252;ptr=0x17fe6cc+slot*4;idx=0x17fe164+slot
    check(u32(target,ptr)==u32(target,0x17fe6cc)==0x0965bcf0 and target[idx]==0,'RR reserved icon slot is not placeholder')
    check(target[ICON_FREE:ICON_FREE+1024]==b'\xff'*1024,'RR icon tail overlap')
    source=struct.unpack('<16H',pal);destination=struct.unpack_from('<16H',target,0x3d3740)
    used=set(v for b in icon for v in (b&15,b>>4));check(used=={0,2,3,4},'unexpected source icon colours')
    mapping={0:0}
    for i in sorted(used-{0}):
        mapping[i]=min(range(1,16),key=lambda j:sum((a-b)**2 for a,b in zip(rgb(source[i]),rgb(destination[j]))))
    check(mapping=={0:0,2:2,3:3,4:15},'RR monochrome approximation drift')
    check(all(len(set(rgb(destination[i])))==1 for i in mapping.values() if i),'RR palette choice is not monochrome')
    remapped=bytes(mapping[b&15]|(mapping[b>>4]<<4) for b in icon)
    out=bytearray(target);out[ICON_FREE:ICON_FREE+1024]=remapped;struct.pack_into('<I',out,ptr,BASE+ICON_FREE)
    return bytes(out)
