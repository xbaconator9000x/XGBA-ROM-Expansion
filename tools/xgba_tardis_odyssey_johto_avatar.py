"""Guest-only Odyssey normal Gold/Kris sprites in isolated native descriptors.
Odyssey shares native original graphics descriptor 0 and 7; leave source
graphics untouched and assign separate reviewed guest copies with new palette
tags. Original native special poses/portraits remain unmodified."""
from pathlib import Path
import argparse,struct,re
from hashlib import sha256
from xgba_tardis_fr_johto_avatar import HNS,HNS_GFX,ROWS,RUN_ORDER,require,u32,ptr,BASE
OD='cf763fdf82055ff01fa78176fa2574e0eb3c3b919cef39e6d61da73fa096aad4';GFX=0x1226280;PAL=0x1325cc0;FREE=0x1fe8000
REFS=(0x5f4d8,0x5f570,0x5f5c8,0x10c6360,0x1a4c070,0x1a4d274)
def build(hns,od):
    require(sha256(hns).hexdigest()==HNS and sha256(od).hexdigest()==OD,'Exact reviewed local donor/guest required')
    require(tuple(m.start() for m in re.finditer(re.escape(struct.pack('<I',BASE+PAL)),od))==REFS,'Palette consumer drift')
    require(od[PAL+130*8:PAL+131*8]==struct.pack('<II',0,0x11ff),'Native palette sentinel drift')
    old=bytearray(od[PAL:PAL+130*8]);tags={u32(old,i+4) for i in range(0,len(old),8)}
    out=bytearray(od);allowed=[];cursor=FREE
    def add(b):
        nonlocal cursor
        cursor=(cursor+3)&~3;require(od[cursor:cursor+len(b)]==b'\xff'*len(b),'Erased span occupied')
        p=cursor;out[p:p+len(b)]=b;allowed.append((p,p+len(b)));cursor+=len(b);return BASE+p
    def change(p,b):out[p:p+len(b)]=b;allowed.append((p,p+len(b)))
    for k,(hid,fid,hw,hr,hp,hreflect,_,_) in enumerate(ROWS):
        info=ptr(od,GFX+fid*4);require(info==0x3a3bb0 and struct.unpack_from('<HH',od,info+8)==(16,32),'Shared original descriptor changed')
        frame_table=ptr(od,info+28);require(frame_table==0x3a00a0 and all(u32(od,frame_table+i*8+4)==256 for i in range(20)),'Original frame geometry changed')
        require(ptr(hns,ptr(hns,ptr(hns,HNS_GFX+hid*4)+28))==hw,'Source frame anchor changed')
        native=hns[hw:hw+9*256]+b''.join(hns[hr+256*i:hr+256*(i+1)] for i in RUN_ORDER)
        art=add(native);frames=add(b''.join(struct.pack('<II',art+i*256,256) for i in range(20)))
        desc=bytearray(od[info:info+36]);newtags=(0x117c+2*k,0x117d+2*k)
        for tag,source in zip(newtags,(hp,hreflect)):
            require(tag not in tags,'New palette tag used');old.extend(struct.pack('<II',add(hns[source:source+32]),tag))
        struct.pack_into('<HH',desc,2,*newtags);struct.pack_into('<I',desc,28,frames)
        change(GFX+fid*4,struct.pack('<I',add(desc)))
    new=add(old+struct.pack('<II',0,0x11ff))
    for off in REFS:change(off,struct.pack('<I',new))
    require(all(a==b or any(lo<=i<hi for lo,hi in allowed) for i,(a,b) in enumerate(zip(od,out))),'Unreviewed write')
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('hns','odyssey','output'):p.add_argument(k,type=Path)
    a=p.parse_args();b=build(a.hns.read_bytes(),a.odyssey.read_bytes());a.output.open('xb').write(b);print(sha256(b).hexdigest())
