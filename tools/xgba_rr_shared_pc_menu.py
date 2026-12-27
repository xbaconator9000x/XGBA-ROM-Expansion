"""R103 exact native RR PC-facing background script and shared-box chooser.

Preserves the original PC menu route and all existing multichoice records.
Only scoped demonstrated choices are compiled; not a general 1000-box UI.
"""
import struct
from hashlib import sha256
from xgba_tardis_direct_ee import Script,text
from xgba_paged_pc_accept import RR_CART
from xgba_shared_pc_ledger import require,digest

BASE=0x08000000
FREE=0x1fdb000
MAP_HEADER=0x350e30
OLD_EVENTS=0x7314b0
EVENT_ANCHOR=bytes.fromhex('14040000b012730890147308b0147308b0147308')
OLD_PC_SCRIPT=0x081a6955
PC_SCRIPT_ANCHOR=bytes.fromhex('258701210d8002000601e07a1a08692b410806018e')
MAP_TABLE=0x3526a8
MENU_PTRS=(0x9cb58,0x9cfd4)
MENU_BASE=0x1ffc254
MENU_COUNT=66
MENU_SHA='7ac100a65b6e779c64312718fb83822a866b06120949b48e168fc00ab913daf3'
PAGES=(0,110)
TOKEN_BASE=0xb000
MAGIC=0xc103
TOKEN_VARS=(0x8000,0x8001)
TOKEN_RAM=0x020370b8

def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def txt(s):
    out=bytearray()
    for c in s:
        if '0'<=c<='9':out.append(0xa1+ord(c)-48)
        else:out.extend(text(c))
    return bytes(out)

def script(addr,pages):
    s=Script(addr)
    def setvar(var,value):s.emit(0x16);s.half(var);s.half(value)
    s.emit(0x6a)
    for v in TOKEN_VARS:setvar(v,0)
    s.message('intro');s.emit(0x68,0x6f,0,0,MENU_COUNT,0)
    s.eq(0x800d,0,'normal');s.eq(0x800d,1,'shared');s.goto('exit')
    s.label('normal');s.emit(0x68,0x6c);s.goto(OLD_PC_SCRIPT)
    s.label('shared');s.message('choose');s.emit(0x68,0x6f,0,0,MENU_COUNT+1,0)
    for i,p in enumerate(pages):s.eq(0x800d,i,'select'+str(p))
    s.goto('exit')
    for p in pages:
        s.label('select'+str(p));s.message('confirm'+str(p));s.emit(0x68)
        setvar(TOKEN_VARS[0],TOKEN_BASE+p);setvar(TOKEN_VARS[1],MAGIC)
        s.goto('exit')
    s.label('exit');s.emit(0x68,0x6c,2)
    for label,v in [('intro','The Pokemon PC.$'),('choose','Choose a shared box.$'),
                    ('normal_choice','Open current box$'),('shared_choice','Shared boxes$'),('cancel','Cancel$')]+[
                    (k,t) for p in pages for k,t in [('page'+str(p),f'Box {p+1}$'),('confirm'+str(p),f'Box {p+1} selected.$')]]:
        s.label(label);s.b.extend(txt(v))
    data=s.done();return data,s.labels

def build(raw,pages=PAGES):
    require(digest(raw)==RR_CART,'exact reviewed scoped RR required')
    require(type(pages)==tuple and 1<=len(pages)<=6 and pages==tuple(sorted(set(pages)))
            and all(type(p)==int and 0<=p<1000 for p in pages),'invalid reviewed page choices')
    require(u32(raw,MAP_TABLE+5*4)==0x0835240c and u32(raw,0x35240c+4*4)==BASE+MAP_HEADER
            and u32(raw,MAP_HEADER+4)==BASE+OLD_EVENTS and raw[OLD_EVENTS:OLD_EVENTS+20]==EVENT_ANCHOR,
            'Viridian PC map event anchor drift')
    require(u32(raw,0x6cedc)==OLD_PC_SCRIPT and raw[OLD_PC_SCRIPT-BASE:OLD_PC_SCRIPT-BASE+len(PC_SCRIPT_ANCHOR)]==PC_SCRIPT_ANCHOR,
            'original native PC interaction script anchor drift')
    require(all(u32(raw,p)==BASE+MENU_BASE for p in MENU_PTRS) and
            digest(raw[MENU_BASE:MENU_BASE+MENU_COUNT*8])==MENU_SHA,'existing native menu table drift')
    require(u32(raw,0x6e754)==TOKEN_RAM and u32(raw,0x6e758)==TOKEN_RAM+2,'native scratch var address drift')
    pack=bytearray();code,labels=script(BASE+FREE,pages);pack.extend(code)
    def append(b):
        while len(pack)%4:pack.append(0)
        p=BASE+FREE+len(pack);pack.extend(b);return p
    # BG event is only at the actual PC tile, one tile north of reviewed field.
    bg=append(struct.pack('<hhBB2xI',11,1,0,0,BASE+FREE))
    event=bytearray(EVENT_ANCHOR);event[3]=1;struct.pack_into('<I',event,16,bg)
    event_ptr=append(event)
    first=append(b''.join(struct.pack('<II',labels[k],0) for k in ('normal_choice','shared_choice','cancel')))
    second=append(b''.join(struct.pack('<II',labels[k],0) for k in [*('page'+str(p) for p in pages),'cancel']))
    table=append(raw[MENU_BASE:MENU_BASE+MENU_COUNT*8]+struct.pack('<IB3x',first,3)+struct.pack('<IB3x',second,len(pages)+1))
    require(raw[FREE:FREE+len(pack)]==b'\xff'*len(pack),'native selector ROM tail occupied')
    out=bytearray(raw);out[FREE:FREE+len(pack)]=pack;struct.pack_into('<I',out,MAP_HEADER+4,event_ptr)
    for p in MENU_PTRS:struct.pack_into('<I',out,p,table)
    allowed=set(range(FREE,FREE+len(pack)))|set(range(MAP_HEADER+4,MAP_HEADER+8))
    for p in MENU_PTRS:allowed.update(range(p,p+4))
    require(all(a==b or i in allowed for i,(a,b) in enumerate(zip(raw,out))),'native selector patch escaped scope')
    return bytes(out)
