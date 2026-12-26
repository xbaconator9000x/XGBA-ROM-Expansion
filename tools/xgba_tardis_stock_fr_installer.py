"""Private exact stock FireRed 1.0 TARDIS installer candidate.

Requires legally supplied pinned FireRed and separately approved PNG. Never
distributes ROM or writes input. Native runtime qualification remains separate.
"""
import argparse
import hashlib
import struct
from pathlib import Path
from xgba_tardis_direct_ee import menu
from xgba_tardis_direct_routes import choices
from xgba_tardis_odyssey_fixture import artwork

PIN='3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac'
BASE=0x08000000
FREE=0xff0000
HEADER=0x350618
EVENT=0x3b4e50
GFX=0x39fdb0
PALETTE=0x3a5158
MENU=0x3e04b0
X,Y=20,13
GFX_ID=152
MENU_ID=65
REQUEST_SHA='0cdcffd1ee5d63a3b46f83872271201cd71d0731725151bf144b2679a51738b9'

def require(ok,reason):
    if not ok: raise ValueError(reason)

def sha(b):return hashlib.sha256(b).hexdigest()
def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def refs(b,addr):
    needle=struct.pack('<I',BASE+addr)
    result=[]
    at=-1
    while True:
        at=b.find(needle,at+1)
        if at<0:return tuple(result)
        result.append(at)

def guard_bytes(b,offset,expected,reason):
    require(b[offset:offset+len(expected)]==expected,reason)

def guard_digest(b,offset,length,expected,reason):
    require(sha(b[offset:offset+length])==expected,reason)

def request_bytes(target,result,current=1):
    code=[]; fix=[]; lit=[]; labels={}
    def emit(n):code.append(n)
    def ldr(rd,v):
        if v not in lit:lit.append(v)
        fix.append((len(code),'lit',rd,v));emit(0)
    def br(cond,label):fix.append((len(code),'br',cond,label));emit(0)
    ldr(3,result);emit(0x2000);emit(0x8018)
    ldr(0,target);emit(0x8800);emit(0x2801);br(3,'done')
    emit(0x2807);br(8,'done');emit(0x2800|current);br(0,'done')
    ldr(1,0x04ff8040);emit(0x680a);ldr(3,0x54415244);emit(0x429a);br(1,'done')
    emit(0x684a);emit(0x2a01);br(1,'done');emit(0x688a);emit(0x2301);emit(0x4083);emit(0x421a);br(0,'done')
    emit(0x60c8);emit(0x2301);emit(0x610b);emit(0x6948);emit(0x2801);br(1,'done');ldr(1,result);emit(0x800b)
    labels['done']=len(code)*2;emit(0x4770)
    if len(code)%2:emit(0)
    for i,kind,arg,v in fix:
        at=i*2
        if kind=='lit':off=(len(code)*2+lit.index(v)*4-((at+4)&~3))//4;code[i]=0x4800|(arg<<8)|off
        else:off=(labels[v]-(at+4))//2;code[i]=0xd000|(arg<<8)|(off&255)
    return struct.pack('<'+'H'*len(code),*code)+struct.pack('<'+'I'*len(lit),*lit)

def build(raw,art):
    require(len(raw)==0x1000000 and sha(raw)==PIN,'Wrong exact stock FireRed 1.0 donor')
    require(raw[FREE:]==b'\xff'*(len(raw)-FREE),'Tail not entirely erased')
    guard_bytes(raw,0x3526b4,struct.pack('<I',BASE+0x3522f4),'Pallet group drift')
    guard_bytes(raw,0x3522f4,struct.pack('<I',BASE+HEADER),'Pallet map pointer drift')
    guard_bytes(raw,HEADER,bytes.fromhex('c0d42d08504e3b085a5416086c273508'),'Pallet header drift')
    guard_bytes(raw,0x2dd4c0,bytes.fromhex('1800000014000000f8d02d0800d12d08'),'Pallet layout drift')
    for x,y,tile in ((20,13,0x32ae),(20,14,0x328c),(20,15,0x3296),(21,13,0x3297)):
        require(struct.unpack_from('<H',raw,0x2dd100+2*(x+y*24))[0]==tile and (tile&0x0c00)==0,'Pallet ground drift')
    guard_bytes(raw,EVENT,bytes.fromhex('03030305844d3b08cc4d3b08e44d3b08144e3b08'),'Pallet events drift')
    counts=raw[EVENT:EVENT+4]
    for count,p,stride,d in zip(counts,struct.unpack_from('<4I',raw,EVENT+4),(24,8,16,12),(4,0,0,0)):
        for i in range(count):
            xy=struct.unpack_from('<hh',raw,p-BASE+i*stride+d)
            require(xy not in {(X,Y),(X,Y+1),(X,Y+2)},'Pallet event overlap')
    oldobj=raw[0x3b4d84:0x3b4d84+3*24]
    require(tuple(oldobj[i*24] for i in range(3))==(1,2,3),'Pallet local IDs drift')
    guard_digest(raw,GFX,152*4,'ab7f4578fc1860c1cd406c2bb65bea93add6b96176b9b14d4f227170cdc3da05','Graphics table drift')
    require(refs(raw,GFX)==(0x5f2f4,),'Graphics table references drift')
    guard_bytes(raw,0x5f2e0,bytes.fromhex('972900d9'),'Graphics bounds check drift')
    guard_digest(raw,PALETTE,19*8,'360aa9cf7823ef66cebbacddf9c5ab07d88b15440d2860541d6bb7d19ed7f2b3','Palette table drift')
    require(refs(raw,PALETTE)==(0x5f4d8,0x5f570,0x5f5c8),'Palette references drift')
    require(0x111c not in [u32(raw,PALETTE+8*i+4)&0xffff for i in range(19)],'Palette tag occupied')
    guard_digest(raw,MENU,65*8,'8bdbed1873d1306019dc87138877ad08105b5d75d243f27181b07ea1f031c288','Menu table drift')
    require(refs(raw,MENU)==(0x9cb58,0x9cfd4),'Menu references drift')
    guard_bytes(raw,0x15fd0c,struct.pack('<14I',*[0x020370b8+2*i for i in range(12)],0x020370d4,0x020370d0),'Script special vars drift')
    guard_digest(raw,0x3a4ae0,36,'02bcab940c2837b63582170b000bf95b396a65b647a9c206c98ab782b8bdf3a8','Graphics template drift')
    guard_bytes(raw,0x3a3718,bytes.fromhex('0000008000080000'),'Object OAM template drift')
    pack=bytearray()
    def chunk(b):
        while len(pack)%4:pack.append(0xff)
        p=BASE+FREE+len(pack);pack.extend(b)
        return p
    request=request_bytes(0x020370b8,0x020370d0)
    require(sha(request)==REQUEST_SHA,'Request code drift')
    request_ptr=chunk(request)
    script,labels=menu(BASE+FREE+len(pack),request_ptr+1,current=1,static_id=MENU_ID,labels=True)
    script_ptr=chunk(script)
    menu_entries=chunk(b''.join(struct.pack('<II',labels['route'+str(i)],0) for i,_ in choices(1))+struct.pack('<II',labels['cancel'],0))
    menu_table=chunk(raw[MENU:MENU+65*8]+struct.pack('<IB3x',menu_entries,7))
    gfx,pal=artwork(art)
    require(len(gfx)==2048 and len(pal)==32,'Unexpected authored art dimensions')
    gfx_ptr=chunk(gfx);pal_ptr=chunk(pal)
    palette_table=chunk(raw[PALETTE:PALETTE+19*8]+struct.pack('<II',pal_ptr,0x111c)+struct.pack('<II',0,0x11ff))
    frame=chunk(struct.pack('<IHxx',gfx_ptr,2048))
    anim=chunk(bytes.fromhex('00000100ffff0000'))
    anims=chunk(struct.pack('<16I',*[anim]*16))
    info=bytearray(raw[0x3a4ae0:0x3a4ae0+36])
    struct.pack_into('<HHHHhh',info,0,0xffff,0x111c,0x11ff,2048,64,64)
    info[12]=0xca
    oam=bytearray(raw[0x3a3718:0x3a3718+8])
    attr0,attr1=struct.unpack_from('<HH',oam)
    struct.pack_into('<HH',oam,0,attr0&0x3fff,(attr1&0x3fff)|0xc000)
    struct.pack_into('<4I',info,16,chunk(oam),0,anims,frame)
    info_ptr=chunk(info)
    gfx_table=chunk(raw[GFX:GFX+152*4]+struct.pack('<I',info_ptr))
    obj=struct.pack('<BBBBhhBBHHHIHxx',4,GFX_ID,0,0,X,Y,3,8,0,0,0,script_ptr,0)
    objects=chunk(oldobj+obj)
    evt=bytearray(raw[EVENT:EVENT+20]);evt[0]+=1
    struct.pack_into('<I',evt,4,objects)
    event=chunk(evt)
    require(len(pack)<len(raw)-FREE,'Installer exceeds verified padding')
    out=bytearray(raw)
    out[FREE:FREE+len(pack)]=pack
    updates={HEADER+4:event,0x5f2f4:gfx_table,0x5f4d8:palette_table,0x5f570:palette_table,0x5f5c8:palette_table,0x9cb58:menu_table,0x9cfd4:menu_table}
    for p,value in updates.items():struct.pack_into('<I',out,p,value)
    struct.pack_into('<H',out,0x5f2e0,0x2998)
    # Verify every old byte outside the reviewed change ranges is identical.
    restored=bytearray(out)
    for p in updates:restored[p:p+4]=raw[p:p+4]
    restored[0x5f2e0:0x5f2e2]=raw[0x5f2e0:0x5f2e2]
    restored[FREE:FREE+len(pack)]=raw[FREE:FREE+len(pack)]
    require(bytes(restored)==raw,'Unexpected original-byte modification')
    return bytes(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('donor','sprite','output'):p.add_argument(arg,type=Path)
    a=p.parse_args()
    data=build(a.donor.read_bytes(),a.sprite)
    with a.output.open('xb') as f:f.write(data)
    print(sha(data))
