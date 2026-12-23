"""Add the native authenticated Home Johto prompt to exact Odyssey phonebox fixture."""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
from xgba_tardis_direct_ee import Script,text
PIN='d97a1ce63c03e73139636fc1ca6fcaf8e4042e98610c162738205daf3d270083'
BASE=0x08000000
FREE=0x1fe0000
def digest(b):return hashlib.sha256(b).hexdigest()
def request(toolchain):
    with tempfile.TemporaryDirectory() as t:
        o=Path(t)/'r.o';b=Path(t)/'r.bin'
        subprocess.run([str(toolchain/'arm-none-eabi-as'),'-o',str(o),str(Path(__file__).with_suffix('.s'))],check=True)
        subprocess.run([str(toolchain/'arm-none-eabi-objcopy'),'-O','binary','-j','.text',str(o),str(b)],check=True)
        return b.read_bytes()
def build(rom,code):
    if len(rom)!=33554432 or digest(rom)!=PIN:raise ValueError('Expected exact native-verified Odyssey placement fixture')
    if digest(code)!='4ec5bf1a77d93a41a958b00bcc9f9e1fd39aa13a9ade97f6b34a487f4c036167':raise ValueError('Unexpected Thumb program size')
    def ptr(off):return struct.unpack_from('<I',rom,off)[0]-BASE
    events=ptr(0x3506e0);objlist=ptr(events+4);last=objlist+20*24
    if rom[events]!=21 or struct.unpack_from('<BBBBhhBB',rom,last)!=(21,106,0,0,14,14,3,8):
        raise ValueError('Unexpected phonebox event')
    s=Script(BASE+FREE+len(code))
    s.emit(0x6a);s.message('prompt',5)
    s.eq(0x800d,1,'request');s.goto('exit')
    s.label('request');s.emit(0x68,0x23);s.pointer(BASE+FREE+1)
    s.eq(0x800d,0,'refused');s.message('ready');s.goto('exit')
    s.label('refused');s.message('unavailable')
    s.label('exit');s.emit(0x68,0x6c,2)
    for key,msg in [('prompt','Return to New Bark Town?$'),('ready','The phonebox hums...$'),('unavailable','Johto is not ready.\nYour adventure is safe.$')]:
        s.label(key);s.b.extend(text(msg))
    packed=code+s.done()
    if rom[FREE:FREE+len(packed)]!=b'\xff'*len(packed):raise ValueError('Reserved ROM tail occupied')
    out=bytearray(rom)
    out[FREE:FREE+len(packed)]=packed;struct.pack_into('<I',out,last+16,BASE+FREE+len(code))
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('fixture','output','toolchain'):p.add_argument(key,type=Path)
    a=p.parse_args();data=build(a.fixture.read_bytes(),request(a.toolchain))
    with a.output.open('xb') as f:f.write(data)
    print(digest(data))
