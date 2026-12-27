"""R105 compact decimal native RR shared PC selector (1000 logical boxes).

Default exact Viridian PC background hook remains scoped. Three decimal
digits are chosen with six-entry menus (0–4/More, 5–9/Back); B cancels.
The host validates capacity; box 1000 has its own explicit entry.
"""
import struct
from xgba_rr_shared_pc_menu import *
from xgba_paged_pc import MAX_BOXES
NEXT=0xbe01
PREVIOUS=0xbe02
NUM_MAGIC=0xc105
MENUS=(
 ('normal_choice','shared_choice','cancel'),
 ('jump','next','previous','thousand','cancel'),
 ('digit0','digit1','digit2','digit3','digit4','more'),
 ('digit5','digit6','digit7','digit8','digit9','back'),
)
def number_script(addr,menu_count=MENU_COUNT):
    s=Script(addr)
    def setvar(v,n):s.emit(0x16);s.half(v);s.half(n)
    def addvar(v,n):s.emit(0x17);s.half(v);s.half(n)
    def choice(n):s.emit(0x68,0x6f,0,0,menu_count+n,0)
    s.emit(0x6a)
    for v in TOKEN_VARS:setvar(v,0)
    s.message('intro');choice(0);s.eq(0x800d,0,'normal');s.eq(0x800d,1,'shared');s.goto('exit')
    s.label('normal');s.emit(0x68,0x6c);s.goto(OLD_PC_SCRIPT)
    s.label('shared');s.message('choose');choice(1)
    for i,k in enumerate(('jump_request','next_request','prev_request','thousand_request')):s.eq(0x800d,i,k)
    s.goto('exit')
    s.label('next_request');setvar(TOKEN_VARS[0],NEXT);s.goto('confirm')
    s.label('prev_request');setvar(TOKEN_VARS[0],PREVIOUS);s.goto('confirm')
    s.label('thousand_request');setvar(TOKEN_VARS[0],TOKEN_BASE+1000);s.goto('confirm')
    s.label('jump_request');setvar(TOKEN_VARS[0],TOKEN_BASE)
    for i,m in enumerate((100,10,1)):
        low='low'+str(i);high='high'+str(i);done='done'+str(i)
        s.label(low);s.message('prompt'+str(i));choice(2)
        for v in range(5):s.eq(0x800d,v,f'd{i}_{v}')
        s.eq(0x800d,5,high);s.goto('cancel_input')
        s.label(high);s.message('prompt'+str(i));choice(3)
        for v in range(5,10):s.eq(0x800d,v-5,f'd{i}_{v}')
        s.eq(0x800d,5,low);s.goto('cancel_input')
        for v in range(10):
            s.label(f'd{i}_{v}');addvar(TOKEN_VARS[0],v*m);s.goto(done)
        s.label(done)
    s.goto('confirm')
    s.label('cancel_input')
    for v in TOKEN_VARS:setvar(v,0)
    s.goto('exit')
    s.label('confirm');s.message('confirmtext',5)
    s.eq(0x800d,1,'requested');s.goto('cancel_input')
    s.label('requested');s.emit(0x68);setvar(TOKEN_VARS[1],NUM_MAGIC);s.goto('exit')
    s.label('exit');s.emit(0x68,0x6c,2)
    strings=dict(intro='The Pokemon PC.$',choose='Choose shared storage.$',normal_choice='Open current box$',
                 shared_choice='Shared boxes$',cancel='Cancel$',jump='Jump to box$',next='Next box$',
                 previous='Previous box$',thousand='Box 1000$',more='Digits 5-9$',back='Digits 0-4$',
                 prompt0='Box number: hundreds digit.$',prompt1='Box number: tens digit.$',
                 prompt2='Box number: ones digit.$',confirmtext='Request this box?$')
    strings.update({f'digit{i}':str(i)+'$' for i in range(10)})
    for k,v in strings.items():s.label(k);s.b.extend(txt(v.replace('-', ' to ')))
    return s.done(),s.labels

def build_numeric(raw):
    require(digest(raw)==RR_CART,'exact reviewed scoped RR required')
    require(u32(raw,MAP_TABLE+5*4)==0x0835240c and u32(raw,0x35240c+4*4)==BASE+MAP_HEADER
            and u32(raw,MAP_HEADER+4)==BASE+OLD_EVENTS and raw[OLD_EVENTS:OLD_EVENTS+20]==EVENT_ANCHOR,
            'Viridian PC map event anchor drift')
    require(u32(raw,0x6cedc)==OLD_PC_SCRIPT and raw[OLD_PC_SCRIPT-BASE:OLD_PC_SCRIPT-BASE+len(PC_SCRIPT_ANCHOR)]==PC_SCRIPT_ANCHOR,
            'original native PC interaction script anchor drift')
    require(all(u32(raw,p)==BASE+MENU_BASE for p in MENU_PTRS) and digest(raw[MENU_BASE:MENU_BASE+MENU_COUNT*8])==MENU_SHA,
            'existing native menu table drift')
    require(u32(raw,0x6e754)==TOKEN_RAM and u32(raw,0x6e758)==TOKEN_RAM+2,'native scratch var address drift')
    code,labels=number_script(BASE+FREE);pack=bytearray(code)
    def append(b):
        while len(pack)%4:pack.append(0)
        p=BASE+FREE+len(pack);pack.extend(b);return p
    bg=append(struct.pack('<hhBB2xI',11,1,0,0,BASE+FREE))
    event=bytearray(EVENT_ANCHOR);event[3]=1;struct.pack_into('<I',event,16,bg);event_ptr=append(event)
    rows=[]
    for row in MENUS:
        ptr=append(b''.join(struct.pack('<II',labels[k],0) for k in row))
        rows.append(struct.pack('<IB3x',ptr,len(row)))
    table=append(raw[MENU_BASE:MENU_BASE+MENU_COUNT*8]+b''.join(rows))
    require(raw[FREE:FREE+len(pack)]==b'\xff'*len(pack),'native selector ROM tail occupied')
    out=bytearray(raw);out[FREE:FREE+len(pack)]=pack;struct.pack_into('<I',out,MAP_HEADER+4,event_ptr)
    for p in MENU_PTRS:struct.pack_into('<I',out,p,table)
    allowed=set(range(FREE,FREE+len(pack)))|set(range(MAP_HEADER+4,MAP_HEADER+8))
    for p in MENU_PTRS:allowed.update(range(p,p+4))
    require(all(a==b or i in allowed for i,(a,b) in enumerate(zip(raw,out))),'native selector patch escaped scope')
    return bytes(out)
