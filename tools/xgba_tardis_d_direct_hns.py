"""Exact local prepared Heart & Soul D introduction installer; user art supplied locally."""
import argparse,hashlib,re,struct
from pathlib import Path
from PIL import Image
from xgba_tardis_direct_ee import Script
from xgba_tardis_professor_source import EVENT_SCRIPT
from xgba_tardis_tall_art import tall_art
PIN='2943c31b8ae129bf757a1ceb416bc8f661ed0740bcee0327f8c7afa0c7210fd5'
BASE=0x08000000
def digest(b):return hashlib.sha256(b).hexdigest()
def ptr(x):return struct.pack('<I',x)
def u16(x):return struct.pack('<H',x)
def tiles(im):
    return bytes(im.getpixel((x+u,y+v)) | im.getpixel((x+u+1,y+v))<<4 for y in range(0,im.height,8) for x in range(0,im.width,8) for v in range(8) for u in range(0,8,2))
def pal(colors):return b''.join(u16((r>>3)|((g>>3)<<5)|((b>>3)<<10)) for r,g,b in colors)
def txt(s):
    chars={c:187+i for i,c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ')};chars.update({c:213+i for i,c in enumerate('abcdefghijklmnopqrstuvwxyz')})
    chars.update({' ':0,'!':171,'?':172,'.':173,':':240,'-':174,'…':176,"'":180,',':184,'$':255,'\n':254,'\f':251,'\v':250})
    return bytes(chars[c] for c in s.replace('\\n','\n').replace('\\p','\f').replace('\\l','\v'))
def script(addr,event_script=EVENT_SCRIPT):
    s=Script(addr);ids={'OBJ_EVENT_ID_PLAYER':255,'LOCALID_XGBA_PROFESSOR':11,'VAR_0x8000':0x8000,'VAR_0x8001':0x8001,'VAR_XGBA_PROFESSOR_INTRO':0x40f7}
    val=lambda v:ids[v] if v in ids else int(v,0)
    simple={'lockall':0x69,'closemessage':0x68,'releaseall':0x6b,'end':2,'return':3,'lock':0x6a,'faceplayer':0x5a,'release':0x6c,'walk_down':8,'walk_up':9,'walk_right':11,'face_left':2,'face_up':1,'face_right':3,'jump_in_place_up':0x47,'emote_exclamation_mark':0x56,'step_end':0xfe}
    def comp(v,n,k,label):s.emit(0x21);s.half(v);s.half(n);s.emit(k,1);s.pointer(label)
    s.label('Transition')
    comp(0x40f7,1,7,'XgbaProfessor_Reposition');comp(0x40f7,0,7,'XgbaProfessor_CheckArrival');s.goto(0x0838e3ab)
    for line in event_script.splitlines():
        line=line.strip()
        if not line or line.startswith('@'):continue
        if line.endswith(':'):s.label(line.rstrip(':'));continue
        a,_,args=line.partition(' ');p=[x.strip() for x in args.split(',')]
        if a in simple:s.emit(simple[a])
        elif a=='.string':s.b.extend(txt(args[1:-1]))
        elif a=='goto':s.goto(p[0])
        elif a in ('goto_if_eq','goto_if_ne'):
            s.emit(0x21);s.half(val(p[0]));s.half(val(p[1]));s.emit(6,1 if a.endswith('_eq') else 5);s.pointer(p[2])
        elif a in ('setvar','getplayerxy','setobjectxyperm'):
            s.emit({'setvar':0x16,'getplayerxy':0x42,'setobjectxyperm':0x63}[a])
            for v in p:s.half(val(v))
        elif a=='applymovement':s.emit(0x4f);s.half(val(p[0]));s.pointer(p[1])
        elif a=='waitmovement':s.emit(0x51);s.half(val(p[0]))
        elif a=='msgbox':assert p[1]=='MSGBOX_DEFAULT';s.message(p[0],4)
        else:raise ValueError(line)
    s.label('Common_Movement_ExclamationMark');s.emit(0x56,0xfe)
    return s.done(),s.labels
def patch(raw,art,d):
    if digest(raw)!=PIN:raise ValueError('Wrong prepared H&S input')
    out=bytearray(raw);cursor=0x1ff0000
    def add(b):
        nonlocal cursor
        cursor=(cursor+3)&~3
        assert raw[cursor:cursor+len(b)]==b'\xff'*len(b)
        out[cursor:cursor+len(b)]=b;a=BASE+cursor;cursor+=len(b);return a
    def put(off,b):out[off:off+len(b)]=b
    def change_ptr(off,old,new):assert raw[off:off+4]==ptr(old);put(off,ptr(new))
    code,labels=script(BASE+cursor);add(code)
    obj=bytearray(raw[0x11a3f7c:0x11a3f7c+240]);assert obj[-24]==10 and obj[-23:-21]==u16(548)
    obj[-20:-16]=struct.pack('<hh',23,11)
    row=bytearray(24);row[0]=11;struct.pack_into('<Hhh',row,1,549,0,0);struct.pack_into('<hh',row,4,22,12);row[9]=9;struct.pack_into('<I',row,16,labels['XgbaProfessor_Talk']);obj+=row
    o=add(obj);coord=raw[0x11a40ac:0x11a40ac+96]
    for y in (12,13):coord+=struct.pack('<hhBBHHHI',20,y,0,0,0x40f7,0,0,labels['XgbaProfessor_Introduce'])
    c=add(coord);ev=add(bytes([11,8,8,6])+ptr(o)+ptr(BASE+0x11a406c)+ptr(c)+ptr(BASE+0x11a410c));change_ptr(0x12da6ac,BASE+0x11a4154,ev)
    frame=add(raw[0x38e379:0x38e381]+struct.pack('<HHI',0x40f7,2,labels['XgbaProfessor_Introduce'])+bytes(2));ms=add(bytes([3])+ptr(labels['Transition'])+bytes([2])+ptr(frame)+bytes([5])+ptr(0x08350ec6)+bytes(1));change_ptr(0x12da6b0,0x0838e369,ms)
    im,colors,_=tall_art(art);tpal=add(pal(colors));tf=add(tiles(im));ti=add(ptr(tf)+struct.pack('<HH',2048,0))
    t=bytearray(raw[0x50416c:0x50416c+36]);template=raw[0x50737c:0x50737c+36];struct.pack_into('<HHH',t,6,2048,64,64);t[16:24]=template[16:24];t[28:32]=ptr(ti);put(0x50416c,t)
    im=Image.open(d);assert im.mode=='P' and im.size==(144,32) and max(im.getdata())<16 and im.info.get('transparency')==0
    colors=list(zip(*[iter(im.getpalette()[:48])]*3));dp=add(pal(colors));frames=[]
    for i in range(9):frames.append(ptr(add(tiles(im.crop((i*16,0,(i+1)*16,32)))))+struct.pack('<HH',256,0))
    di=add(b''.join(frames));desc=bytearray(raw[0x504874:0x504874+36]);desc[2:4]=u16(0x116c);desc[28:32]=ptr(di);dptr=add(desc)
    old=raw[0x50ca58:0x50ca58+549*4];assert old[-4:]==ptr(0x0850416c);table=add(old+ptr(dptr)+ptr(0x085007cc)*3);change_ptr(0x128394,0x0850ca58,table);assert raw[0x1282fe:0x128300]==bytes.fromhex('8923');put(0x1282fe,bytes.fromhex('8a23'))
    old=bytearray(raw[0x5039e0:0x503d50]);assert len(old)%8==0;assert raw[0x503d50:0x503d58]==bytes.fromhex('00000000ff110000');assert 0x116c not in [struct.unpack_from('<H',old,i+4)[0] for i in range(0,len(old),8)]
    n=0
    for i in range(0,len(old),8):
        if struct.unpack_from('<H',old,i+4)[0]==0x116b:old[i:i+4]=ptr(tpal);n+=1
    assert n==1
    pt=add(old+ptr(dp)+u16(0x116c)+bytes(2)+raw[0x503d50:0x503d58])
    refs=[0x1202cc,0x122f68,0x1281a4,0x128c30,0x128c84,0x128cec,0x128d64,0x128e28,0x128ef8,0x12972c,0x12a4f8,0x12c19c,0x12c8dc,0x130e78]
    for i in refs:change_ptr(i,0x085039e0,pt)
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('rom',type=Path);p.add_argument('tardis',type=Path);p.add_argument('d',type=Path);p.add_argument('output',type=Path);a=p.parse_args();res=patch(a.rom.read_bytes(),a.tardis,a.d);a.output.open('xb').write(res);print(digest(res))
