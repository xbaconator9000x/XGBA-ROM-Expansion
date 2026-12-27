"""Private Ghost Grey 1.0.5 direct phonebox, exact donor and approved source art.

The monochrome palette is derived from the approved 32x48 orange art; no
ROM, save or image is embedded. Native route and live ABI qualify separately.
"""
import argparse,struct,hashlib
from pathlib import Path
from xgba_tardis_stock_fr_installer import request_bytes,require,guard_bytes,guard_digest,refs
from xgba_tardis_radical_red_fixture import artwork,sha,u32
from xgba_tardis_direct_ee import menu
from xgba_tardis_direct_routes import choices
PIN='2acb9cfc6e31400a6fe254cb2f0f061e9e997849a647c39a77cd0e897b2e965c'
REQ='533050ab393387c8e516fe41bd9c178c07291b9d0da71ddbb849fa6602d6255b'
BASE=0x08000000;FREE=0x1fd0000;HEADER=0x350618;EVENT=0x3b4e50
GRAPHICS=0x39fdb0;PALETTE=0x3a5158;MENU=0x159df80
X,Y=25,13

def mono_palette(palette):
    require(len(palette)==32,'Expected 16 BGR555 entries')
    out=[]
    for v in struct.unpack('<16H',palette):
        r,g,b=v&31,(v>>5)&31,(v>>10)&31
        y=(299*r+587*g+114*b+500)//1000
        out.append(y|(y<<5)|(y<<10))
    return struct.pack('<16H',*out)

def build(rom,art,*,native_tall=None):
    require(len(rom)==33554432 and sha(rom)==PIN,'Expected exact user supplied Ghost Grey 1.0.5')
    require(rom[FREE:FREE+0x2000]==b'\xff'*0x2000,'Reserved Ghost tail occupied')
    guard_bytes(rom,HEADER,bytes.fromhex('c0d42d08504e3b0800a404096c273508'),'Pallet header drift')
    guard_bytes(rom,EVENT,bytes.fromhex('0104020a00c98a08c0dc8a08e44d3b08c0c78a08'),'Pallet event drift')
    guard_bytes(rom,0x2dd4c0,bytes.fromhex('2000000014000000f8d02d08808e5b09944a2d08ac4a2d08'),'Pallet layout drift')
    for x,y,t in ((25,13,0x3009),(25,14,0x3010),(25,15,0x3010),(26,13,0x3008)):
        require(struct.unpack_from('<H',rom,0x15b8e80+2*(x+y*32))[0]==t and not t&0xc00,'Pallet approach drift')
    counts=rom[EVENT:EVENT+4];ptrs=struct.unpack_from('<4I',rom,EVENT+4)
    for count,p,n,d in zip(counts,ptrs,(24,8,16,12),(4,0,0,0)):
        for i in range(count):
            require(struct.unpack_from('<hh',rom,p-BASE+n*i+d) not in {(X,Y),(X,Y+1),(X,Y+2)},'Pallet event overlap')
    off=ptrs[0]-BASE;original=rom[off:off+24]
    require(off==0x8ac900 and original[0]==3,'Stock object list drift')
    guard_bytes(rom,0x5f2e0,bytes.fromhex('972900d9'),'Graphics bound drift')
    guard_digest(rom,GRAPHICS,152*4,'ab7f4578fc1860c1cd406c2bb65bea93add6b96176b9b14d4f227170cdc3da05','Graphics table drift')
    require(refs(rom,GRAPHICS)==(0x5f2f4,),'Graphics pointer drift')
    guard_digest(rom,PALETTE,19*8,'360aa9cf7823ef66cebbacddf9c5ab07d88b15440d2860541d6bb7d19ed7f2b3','Palette table drift')
    require(refs(rom,PALETTE)==(0x5f4d8,0x5f570,0x5f5c8),'Palette pointer drift')
    guard_digest(rom,MENU,69*8,'790734fa6868b0898f4c2a5781e072c00f231d8c239dc884205480f82ed091e2','Menu table drift')
    require(refs(rom,MENU)==(0x9cb58,0x9cfd4),'Menu pointer drift')
    for i in range(69):
        ptr,n=struct.unpack_from('<IB',rom,MENU+i*8);require(BASE<=ptr<BASE+len(rom) and 1<=n<=12,'Unexpected stock menu row')
    guard_bytes(rom,0x6e754,struct.pack('<14I',*[0x020370b8+2*i for i in range(12)],0x020370d4,0x020370d0),'Native script vars drift')
    guard_digest(rom,0x3a5110,36,'a6620102bbea99075e22412af3e4abb22dd8566a78aff140a256d12cc38ba46c','Native 64x64 graphics template drift')
    require(u32(rom,GRAPHICS+108*4)==BASE+0x3a5110,'Native graphics template pointer drift')
    if native_tall is None:
        tiles,palette=artwork(art)
    else:
        from xgba_r104_ee_combined_source import OLD_TALL,rgb15
        from xgba_tardis_orange_palette import MUTED_RAMP
        require(sha(native_tall)==OLD_TALL and art is None,'exact prior native TARDIS art required')
        tiles=native_tall[0x49517c:0x49597c]
        ramp={rgb15(a):rgb15(b) for a,b in MUTED_RAMP.items()}
        palette=struct.pack('<16H',*(ramp.get(v,v) for v in struct.unpack_from('<16H',native_tall,0x49515c)))
    palette=mono_palette(palette)
    pack=bytearray()
    def chunk(data):
        while len(pack)%4:pack.append(0xff)
        p=BASE+FREE+len(pack);pack.extend(data);return p
    code=request_bytes(0x020370b8,0x020370d0,current=3)
    require(sha(code)==REQ,'Native authenticated route Thumb drift')
    native=chunk(code)+1
    script,labels=menu(BASE+FREE+len(pack),native,current=3,static_id=69,labels=True)
    script_ptr=chunk(script)
    row=chunk(b''.join(struct.pack('<II',labels['route'+str(i)],0) for i,_ in choices(3))+struct.pack('<II',labels['cancel'],0))
    menutable=chunk(rom[MENU:MENU+69*8]+struct.pack('<IB3x',row,7))
    frame=chunk(tiles);pal=chunk(palette)
    anim=chunk(bytes.fromhex('00000100ffff0000'));anims=chunk(struct.pack('<16I',*[anim]*16))
    frames=chunk(struct.pack('<IHxx',frame,2048))
    info=bytearray(rom[0x3a5110:0x3a5110+36])
    struct.pack_into('<HHHHhh',info,0,0xffff,0x111c,0x11ff,2048,64,64)
    info[12:16]=bytes([0xda,0,0,0]);struct.pack_into('<II',info,24,anims,frames)
    obj_info=chunk(info);obj_table=chunk(rom[GRAPHICS:GRAPHICS+152*4]+struct.pack('<I',obj_info))
    pal_table=chunk(rom[PALETTE:PALETTE+19*8]+struct.pack('<II',pal,0x111c)+struct.pack('<II',0,0x11ff))
    obj=struct.pack('<BBBBhhBBHHHIHxx',6,152,0,0,X,Y,3,8,0,0,0,script_ptr,0)
    objects=chunk(original+obj);evt=bytearray(rom[EVENT:EVENT+20]);evt[0]+=1;struct.pack_into('<I',evt,4,objects)
    event=chunk(evt);require(len(pack)<0x2000,'Unexpected payload capacity')
    out=bytearray(rom);out[FREE:FREE+len(pack)]=pack;out[0x5f2e0]=0x98
    updates={HEADER+4:event,0x5f2f4:obj_table,0x5f4d8:pal_table,0x5f570:pal_table,0x5f5c8:pal_table,0x9cb58:menutable,0x9cfd4:menutable}
    for a,p in updates.items():struct.pack_into('<I',out,a,p)
    restored=bytearray(out)
    for a in updates:restored[a:a+4]=rom[a:a+4]
    restored[0x5f2e0]=rom[0x5f2e0];restored[FREE:FREE+len(pack)]=rom[FREE:FREE+len(pack)]
    require(bytes(restored)==rom,'Unexpected original-byte change')
    return bytes(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('donor','sprite','output'):p.add_argument(key,type=Path)
    a=p.parse_args();data=build(a.donor.read_bytes(),a.sprite)
    with a.output.open('xb') as f:f.write(data)
    print(sha(data))
