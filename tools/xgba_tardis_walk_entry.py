"""Exact, local native phonebox boarding/exit pilot. Never edits Flash."""
import argparse,struct,subprocess,tempfile
from pathlib import Path
from xgba_tardis_direct_ee import Script,text,digest
from xgba_tardis_d_direct_hns import txt as hns_text
from xgba_tardis_direct_routes import choices
BASE=0x08000000; FREE=0x1fff000
PINS={'emerald':'ba239f1349cc4ae662aefa5d4340ac2d6b3a32945b9f988a27ece4559486723c','firered':'c8d8f859ac6a8b8541a4f409950f47245b50daab839fd80fedfd201235b61b6b','heart-soul':'84fad16298dd72600791b14d3e1bd0bbc4f5288e20c9efe4d530865a5570b3c2','unbound':'ee389583cc5b605dd868aecc98ffb285caa47843c68cb28e96845396fe80a519'}
def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def code(tc,result,free):
    asm=f""" .syntax unified
.cpu arm7tdmi
.thumb
.section .text
.global board,poll,leave
.thumb_func
board:
 ldr r1, =0x04ff8058
 movs r0,#1
 str r0,[r1,#4]
 b poll
.thumb_func
poll:
 ldr r1, =0x04ff8058
 ldr r0,[r1]
 lsrs r2,r0,#8
 ldr r3,=0x57414c
 cmp r2,r3
 beq valid
 movs r0,#0
valid:
 movs r2,#255
 ands r0,r2
 ldr r1,={result}
 strh r0,[r1]
 bx lr
.thumb_func
leave:
 ldr r1,=0x04ff805c
 movs r0,#0
 str r0,[r1]
 bx lr
.ltorg
"""
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'w.s').write_text(asm)
        subprocess.run([str(tc/'arm-none-eabi-as'),'-o',str(d/'w.o'),str(d/'w.s')],check=True)
        subprocess.run([str(tc/'arm-none-eabi-objcopy'),'-O','binary','-j','.text',str(d/'w.o'),str(d/'w.bin')],check=True)
        syms=subprocess.check_output([str(tc/'arm-none-eabi-nm'),str(d/'w.o')],text=True)
        names={a[2]:BASE+free+(int(a[0],16)|1) for l in syms.splitlines() if len(a:=l.split())==3 and a[2] in ('board','poll','leave')}
        return (d/'w.bin').read_bytes(),names
def menu(addr,native,current,request,x,y,gate=None,static_id=65):
    s=Script(addr)
    def call(k):s.emit(0x23);s.pointer(native[k])
    def move(k):s.emit(0x4f);s.half(255);s.pointer(k);s.emit(0x51);s.half(0)
    if gate is not None:
        s.emit(0x2b);s.half(0x08f9);s.emit(6,int(gate));s.pointer('entry');s.emit(2)
    s.label('entry');s.emit(0x42);s.half(0x8000);s.half(0x8001)
    s.eq(0x8000,x,'xok');s.emit(2);s.label('xok');s.eq(0x8001,y,'position');s.emit(2)
    s.label('position');s.emit(0x6a);move('in');call('board');s.eq(0x800d,1,'wait')
    s.message('intro');s.emit(0x68);route=choices(current)
    if current in (2,7):
        s.emit(0xe3);s.half(0);s.half(0);s.emit(0,6,0);s.half(0);s.emit(0xff if current==7 else 3,len(route)+1)
        for i,_ in route:s.pointer('route'+str(i))
        s.pointer('cancel')
    else:s.emit(0x6f,0,0,static_id,0)
    for idx,(i,_) in enumerate(route):s.eq(0x800d,idx,'choose'+str(i))
    s.goto('exit')
    for i,_ in route:
        s.label('choose'+str(i));s.emit(0x16);s.half(0x8000);s.half(i);s.goto('confirm')
    s.label('confirm');s.message('confirmtext',5);s.eq(0x800d,1,'request');s.goto('exit')
    s.label('request');s.emit(0x68,0x23);s.pointer(request);s.eq(0x800d,0,'unavailable');s.goto('wait')
    s.label('unavailable');s.message('unavailabletext')
    s.label('exit');s.emit(0x68);move('out');call('leave');s.emit(0x6c,2)
    s.label('wait');call('poll');s.eq(0x800d,2,'exit');s.emit(0x28);s.half(1);s.goto('wait')
    s.label('in');s.emit(*( (9,0x54,0xfe) if current in (2,7) else (0x11,0x60,0xfe)))
    s.label('out');s.emit(*( (0,0x55,8,0xfe) if current in (2,7) else (0,0x61,0x10,0xfe)))
    labels=[('intro','You found a strange phonebox!\fIt can travel through space, time,\nand even other dimensions!\fWhere would you like to go?$' if current==7 else 'The phonebox hums...\fWhere would you like to go?$'),('confirmtext','Travel to this world?$'),('unavailabletext','This destination is not ready.\nYour adventure is safe.$'),('cancel','Cancel$')]+[('route'+str(i),label+'$') for i,label in route]
    for k,v in labels:s.label(k);s.b.extend(hns_text(v) if current==7 else text(v))
    return s.done()
def build(raw,world,tc):
    if digest(raw)!=PINS[world]:raise ValueError('Exact reviewed donor required')
    free=0xfff400 if world=='firered' else FREE
    out=bytearray(raw);pack,native=code(tc,0x0200176a if world=='heart-soul' else 0x0200156e if world=='emerald' else 0x020370d0,free);pack=bytearray(pack)
    sites=[(0x12da6ac,10,23,12,None)] if world=='heart-soul' else [(0x35061c,4,20,14,None)] if world=='firered' else [(0xeacdb4,9,2,17,None)] if world=='emerald' else [(0x731b28,14,3,4,False),(0x7738e8,18,25,12,True)]
    for header,local,x,y,gate in sites:
        ev=u32(raw,header)-BASE;obj=u32(raw,ev+4)-BASE;rows=[obj+24*i for i in range(raw[ev]) if raw[obj+24*i]==local]
        if len(rows)!=1:raise ValueError('Native object mismatch')
        r,=rows
        if struct.unpack_from('<hh',raw,r+4)!=(x,y-1):raise ValueError('Native coordinates mismatch')
        addr=BASE+free+len(pack)
        pack.extend(menu(addr,native,7 if world=="heart-soul" else 1 if world=="firered" else 2 if world=="emerald" else 4,0x0824ce5d if world=="heart-soul" else 0x08ffe001 if world=="firered" else 0x0823ac3d if world=="emerald" else 0x09ffc001,x,y,gate))
        struct.pack_into('<I',out,r+16,addr)
    if raw[free:free+len(pack)]!=b'\xff'*len(pack):raise ValueError('Occupied tail')
    out[free:free+len(pack)]=pack
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('world',choices=PINS);p.add_argument('rom',type=Path);p.add_argument('output',type=Path);p.add_argument('toolchain',type=Path);a=p.parse_args()
    data=build(a.rom.read_bytes(),a.world,a.toolchain);a.output.open('xb').write(data);print(digest(data))
