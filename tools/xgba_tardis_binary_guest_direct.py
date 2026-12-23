"""Append a native destination list to exact Ghost Grey, Odyssey or Radical Red fixtures.

Retain every existing native menu. All six other campaigns are displayed.
The guest commits a route only if the native provider has armed that route.
No ROM, Flash, artwork, or copyrighted game assets are distributed.
"""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
import xgba_tardis_direct_ee as common
from xgba_tardis_direct_routes import choices
GBA=0x08000000
PTRS=(0x9cb58,0x9cfd4)
FREE=0x1ffc000
REQUEST_PINS={5:'f3b5bdc04cf6ae0ba994d5464bd327e70db28fa54dc408b9984c3b944c7eed83',3:'533050ab393387c8e516fe41bd9c178c07291b9d0da71ddbb849fa6602d6255b',6:'559c94c041c12349b3fe41faf00035f1677a984430763c4691f7be486df9e630'}
def sha(data):return hashlib.sha256(data).hexdigest()
PROFILES={
 'ghost-grey':(3, '95ab34c9c2d2d399dfb7a6ef426154888ee83208778dea3a62e9063bb5e8308f', 0x159df80, 69, '790734fa6868b0898f4c2a5781e072c00f231d8c239dc884205480f82ed091e2'),
 'odyssey':(5, '538241efdc1b630252c0ac83c532c10f4bc3375a669c350e0f18fc30145be38f', 0x3e04b0, 65, 'e27e9552c02f07fa428be8f14419b7ed84e4da78bd028cd531730674506d14fb'),
 'radical-red':(6, 'af935e26ebd1d3639882d48aea6892c6a1d4c01ca68f58d13b9b4fd4660e3738', 0x3e04b0, 65, 'c7ceeb76d756bf8500d8a59868163dd29ce026beb9023bddd4f6e40f01fc3529'),
}
def request(toolchain,current):
    if current not in REQUEST_PINS:raise ValueError('Unsupported guest cartridge')
    with tempfile.TemporaryDirectory() as t:
        o=Path(t)/'r.o';b=Path(t)/'r.bin'
        asm=Path(common.__file__).with_suffix('.s')
        flags=['--defsym',f'CURRENT={current}','--defsym','RESULT_ADDR=0x020370d0','--defsym','TARGET_ADDR=0x020370b8']
        subprocess.run([str(toolchain/'arm-none-eabi-as'),*flags,'-o',str(o),str(asm)],check=True)
        subprocess.run([str(toolchain/'arm-none-eabi-objcopy'),'-O','binary','-j','.text',str(o),str(b)],check=True)
        return b.read_bytes()
def build(rom,game,code):
    current,pin,table,count,table_hash=PROFILES[game]
    if len(rom)!=33554432 or sha(rom)!=pin:raise ValueError('Not the reviewed private phonebox/return fixture')
    if sha(code)!=REQUEST_PINS[current]:raise ValueError('Unexpected request routine')
    native=rom[table:table+count*8]
    if table_hash and sha(native)!=table_hash:raise ValueError('Stock menu table mismatch')
    for i in range(count):
        pointer,n=struct.unpack_from('<IB',native,i*8)
        if not (0x08000000<=pointer<0x0a000000 or (current==6 and 32<=i<=37 and pointer==0x0203e088)) or not 1<=n<=12:raise ValueError('Stock menu row not valid')
    read=lambda a:struct.unpack_from('<I',rom,a)[0]-GBA
    for p in PTRS:
        if read(p)!=table:raise ValueError('Stock menu pointer mismatch')
    if read(0x6e754)!=0x020370b8-GBA or read(0x6e754+13*4)!=0x020370d0-GBA:raise ValueError('Native script variable anchor mismatch')
    if current == 5:
        e=read(0x3506e0);obj=read(e+4)+(rom[e]-1)*24
        if (rom[e], rom[obj], rom[obj+1], *struct.unpack_from('<hh',rom,obj+4), read(obj+16)) != (21,21,106,14,14,0x1fe003c):
            raise ValueError('Expected the reviewed Talrega phonebox')
    else:
        e=read(0x35061c);obj=read(e+4)+(rom[e]-1)*24
        if rom[obj]!=6 or struct.unpack_from('<hh',rom,obj+4)!=((25,13) if current==3 else (20,13)):
            raise ValueError('Expected reviewed native phonebox event')
    script,labels=common.menu(GBA+FREE+len(code),GBA+FREE+1,current=current,static_id=count,labels=True)
    pack=bytearray(code+script)
    while len(pack)%4:pack.append(0)
    row=GBA+FREE+len(pack)
    for label in ['route'+str(r) for r,_ in choices(current)]+['cancel']:
        pack.extend(struct.pack('<II',labels[label],0))
    ptr=GBA+FREE+len(pack);pack.extend(native);pack.extend(struct.pack('<IB3x',row,7))
    if rom[FREE:FREE+len(pack)]!=b'\xff'*len(pack):raise ValueError('Reviewed tail span occupied')
    out=bytearray(rom);out[FREE:FREE+len(pack)]=pack;struct.pack_into('<I',out,obj+16,GBA+FREE+len(code))
    for ref in PTRS:struct.pack_into('<I',out,ref,ptr)
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('game',choices=PROFILES)
    for key in ('fixture','output','toolchain'):p.add_argument(key,type=Path)
    a=p.parse_args();b=build(a.fixture.read_bytes(),a.game,request(a.toolchain,PROFILES[a.game][0]))
    with a.output.open('xb') as f:f.write(b)
    print(sha(b))
