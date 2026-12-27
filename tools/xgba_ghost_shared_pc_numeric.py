"""Exact Ghost Grey 1.0.5 guarded Viridian Hospital shared numeric PC hook."""
from xgba_rr_shared_pc_numeric import number_script,MENUS
from xgba_rr_shared_pc_menu import BASE,FREE,OLD_PC_SCRIPT,PC_SCRIPT_ANCHOR,MENU_PTRS,TOKEN_RAM,u32
from xgba_shared_pc_ledger import digest,require
import struct

ORIGIN_PIN='2acb9cfc6e31400a6fe254cb2f0f061e9e997849a647c39a77cd0e897b2e965c'
ORIGIN_MENU_BASE=0x159df80
ORIGIN_MENU_COUNT=69
ORIGIN_MENU_SHA='790734fa6868b0898f4c2a5781e072c00f231d8c239dc884205480f82ed091e2'
PIN='3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4'
MAP_TABLE=0x3526a8
MAP_HEADER=0x350e30
OLD_EVENTS=0x3b9d18
EVENT=bytes.fromhex('02040000989c3b08f89c3b080000000000000000')
MENU_BASE=0x1fd0254
MENU_COUNT=70
MENU_SHA='982609d3e30362593a301dae79753b2557bfbb10f7e7f8b9375d43da32225e3f'
PC_TILE=(15,10)

def build(raw):
    pin=digest(raw)
    require(pin in (PIN,ORIGIN_PIN),'exact reviewed Ghost Grey required')
    menu_base,menu_count,menu_sha=(ORIGIN_MENU_BASE,ORIGIN_MENU_COUNT,ORIGIN_MENU_SHA) if pin==ORIGIN_PIN else (MENU_BASE,MENU_COUNT,MENU_SHA)
    require(u32(raw,MAP_TABLE+5*4)==0x087a8d40 and u32(raw,0x7a8d40+4*4)==BASE+MAP_HEADER
            and u32(raw,MAP_HEADER+4)==BASE+OLD_EVENTS and raw[OLD_EVENTS:OLD_EVENTS+20]==EVENT,
            'native Ghost Viridian Hospital event anchor drift')
    require(u32(raw,0x6cedc)==OLD_PC_SCRIPT and raw[OLD_PC_SCRIPT-BASE:OLD_PC_SCRIPT-BASE+len(PC_SCRIPT_ANCHOR)]==PC_SCRIPT_ANCHOR,
            'native Ghost PC script drift')
    require(all(u32(raw,p)==BASE+menu_base for p in MENU_PTRS) and digest(raw[menu_base:menu_base+menu_count*8])==menu_sha,
            'existing Ghost menu table drift')
    require(u32(raw,0x6e754)==TOKEN_RAM and u32(raw,0x6e758)==TOKEN_RAM+2,'native scratch var drift')
    # Exact Ghost map has no prior coordinate or background events.
    code,labels=number_script(BASE+FREE,menu_count);pack=bytearray(code)
    def append(b):
        while len(pack)%4:pack.append(0)
        p=BASE+FREE+len(pack);pack.extend(b);return p
    bg=append(struct.pack('<hhBB2xI',*PC_TILE,0,0,BASE+FREE))
    event=bytearray(EVENT);event[3]=1;struct.pack_into('<I',event,16,bg);event_ptr=append(event)
    rows=[]
    for row in MENUS:
        ptr=append(b''.join(struct.pack('<II',labels[k],0) for k in row))
        rows.append(struct.pack('<IB3x',ptr,len(row)))
    table=append(raw[menu_base:menu_base+menu_count*8]+b''.join(rows))
    require(raw[FREE:FREE+len(pack)]==b'\xff'*len(pack),'native Ghost selector tail occupied')
    out=bytearray(raw);out[FREE:FREE+len(pack)]=pack;struct.pack_into('<I',out,MAP_HEADER+4,event_ptr)
    for p in MENU_PTRS:struct.pack_into('<I',out,p,table)
    allowed=set(range(FREE,FREE+len(pack)))|set(range(MAP_HEADER+4,MAP_HEADER+8))
    for p in MENU_PTRS:allowed.update(range(p,p+4))
    require(all(a==b or i in allowed for i,(a,b) in enumerate(zip(raw,out))),'Ghost menu escaped ROM scope')
    return bytes(out)
