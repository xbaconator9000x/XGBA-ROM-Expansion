"""Exact local Emerald Expansion TARDIS binary delta, no ROM distribution.

The previously accepted source-built EE cartridge had a Johto-only return
prompt. Replace that isolated script entry with a new native dynamic menu
in authenticated unused ROM padding; add original authored ARM Thumb
request code. No other map, artwork, save or native campaign logic changes.
"""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
from xgba_tardis_direct_routes import choices
PIN='aeb8682cfadacfdd9db9395a4140f6b75141e1bf8573b337a97e2cf39ce37dc1'
ENTRY=0x289e06;ENTRY_ANCHOR=bytes.fromhex('6a0f00439e28080905')
FREE=0x1ff0000;BASE=0x08000000
REQUEST_SHA='8b0914ed692b54f3c79fdd4e6fb4db70d3e0ffedb3601271ac7d0032b120568d'
def digest(b):return hashlib.sha256(b).hexdigest()
def text(s):
    chars={c:187+i for i,c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ')};chars.update({c:213+i for i,c in enumerate('abcdefghijklmnopqrstuvwxyz')})
    chars.update({' ':0,'!':171,'?':172,'.':173,':':240,'\n':254,'\f':251,'$':255})
    return bytes(chars[c] for c in s)
class Script:
    def __init__(self,addr):self.addr=addr;self.b=bytearray();self.labels={};self.refs=[]
    def emit(self,*v):self.b.extend(v)
    def label(self,k):
        if k in self.labels:raise ValueError('Duplicate label')
        self.labels[k]=self.addr+len(self.b)
    def half(self,v):self.b.extend(struct.pack('<H',v))
    def pointer(self,label):
        if isinstance(label,int):self.b.extend(struct.pack('<I',label))
        else:self.refs.append((len(self.b),label));self.b.extend(bytes(4))
    def goto(self,label):self.emit(5);self.pointer(label)
    def eq(self,var,val,label):self.emit(0x21);self.half(var);self.half(val);self.emit(6,1);self.pointer(label)
    def message(self,label,kind=4):self.emit(0x0f,0);self.pointer(label);self.emit(9,kind)
    def done(self):
        for off,k in self.refs:struct.pack_into('<I',self.b,off,self.labels[k])
        return bytes(self.b)
def menu(addr,request,current=2,static_id=None,labels=False):
    s=Script(addr);route=choices(current)
    s.emit(0x6a);s.message('intro');s.emit(0x68)
    # EE native dynamic multichoice, 6 visible rows and a seventh Cancel.
    if static_id is None:
        s.emit(0xe3);s.half(0);s.half(0);s.emit(0,6,0);s.half(0);s.emit(3,len(route)+1)
        for i,_ in route:s.pointer('route'+str(i))
        s.pointer('cancel')
    else:s.emit(0x6f,0,0,static_id,0)
    for idx,(i,_) in enumerate(route):s.eq(0x800d,idx,'choose'+str(i))
    s.goto('exit')
    for i,_ in route:
        s.label('choose'+str(i));s.emit(0x16);s.half(0x8000);s.half(i);s.goto('confirm')
    s.label('confirm');s.message('confirmtext',5);s.eq(0x800d,1,'requested');s.goto('exit')
    s.label('requested');s.emit(0x68,0x23);s.pointer(request);s.eq(0x800d,0,'unavailable');s.message('ready');s.goto('exit')
    s.label('unavailable');s.message('unavailabletext')
    s.label('exit');s.emit(0x68,0x6c,2)
    for k,v in [('intro','The phonebox hums...\fWhere would you like to go?$'),('confirmtext','Travel to this world?$'),('ready','The phonebox hums...$'),('unavailabletext','This destination is not ready.\nYour adventure is safe.$'),('cancel','Cancel$')]+[('route'+str(i),label+'$') for i,label in route]:
        s.label(k);s.b.extend(text(v))
    result=s.done();return (result,s.labels) if labels else result
def build_request(toolchain,current=2):
    with tempfile.TemporaryDirectory() as t:
        o=Path(t)/'r.o';b=Path(t)/'r.bin';asm=Path(__file__).with_suffix('.s')
        extra=[] if current==2 else ['--defsym','CURRENT=1','--defsym','RESULT_ADDR=0x02021a18','--defsym','TARGET_ADDR=0x02021a00']
        if current not in (1,2):raise ValueError('Unsupported native backend')
        subprocess.run([str(Path(toolchain)/'arm-none-eabi-as'),*extra,'-o',str(o),str(asm)],check=True)
        subprocess.run([str(Path(toolchain)/'arm-none-eabi-objcopy'),'-O','binary','-j','.text',str(o),str(b)],check=True)
        raw=b.read_bytes()
        if current==2 and digest(raw)!=REQUEST_SHA:raise ValueError('Unexpected authored request machine code')
        return raw
def patch(raw,request):
    if len(raw)!=33554432 or digest(raw)!=PIN or raw[ENTRY:ENTRY+len(ENTRY_ANCHOR)]!=ENTRY_ANCHOR:raise ValueError('Wrong exact reviewed EE ROM')
    if digest(request)!=REQUEST_SHA:raise ValueError('Wrong reviewed request machine code')
    code=request+menu(BASE+FREE+len(request),BASE+FREE+1)
    if raw[FREE:FREE+len(code)]!=b'\xff'*len(code):raise ValueError('Reserved tail occupied')
    out=bytearray(raw);out[ENTRY:ENTRY+5]=b'\x05'+struct.pack('<I',BASE+FREE+len(request));out[FREE:FREE+len(code)]=code
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);p.add_argument('output',type=Path);p.add_argument('toolchain_bin',type=Path);a=p.parse_args()
    b=patch(a.rom.read_bytes(),build_request(a.toolchain_bin))
    with a.output.open('xb') as f:f.write(b)
    print(digest(b))
