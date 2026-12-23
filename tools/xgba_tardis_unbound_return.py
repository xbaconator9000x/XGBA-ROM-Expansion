"""Exact local Unbound donor: two native orange TARDIS sites and Home Johto prompt."""
import argparse, hashlib,struct,subprocess,tempfile
from pathlib import Path
from PIL import Image
from xgba_tardis_direct_ee import Script,text
SHA="7aa25bbf568f7cfcf6ee1cf2e9e6ff637350b3d0705c2375cabb6baa7d9739f7"
ART="867036bd7e2564d8e412ab6283a0761f9e9efb3c95233d789f6fbd2be9732612"
CODE="4ec5bf1a77d93a41a958b00bcc9f9e1fd39aa13a9ade97f6b34a487f4c036167"
GBA=0x08000000
GFX=0x8110e0+234*4
PALETTE=0xeba784
TEMPLATE=0x3a5110
FREE=0x1fe8000
SITES=((4,10,0x731b24,0xb50850,0xb505fc,13,3,3),(3,66,0x7738e4,0xbbac10,0xbba934,17,25,11))
def digest(b):return hashlib.sha256(b).hexdigest()
def u32(b,p):return struct.unpack_from("<I",b,p)[0]
def request(toolchain):
    with tempfile.TemporaryDirectory() as t:
        o=Path(t)/"r.o";b=Path(t)/"r.bin"
        subprocess.run([str(toolchain/"arm-none-eabi-as"),"-o",str(o),str(Path(__file__).with_suffix(".s"))],check=True)
        subprocess.run([str(toolchain/"arm-none-eabi-objcopy"),"-O","binary","-j",".text",str(o),str(b)],check=True)
        return b.read_bytes()
def artwork(path):
    if digest(path.read_bytes())!=ART:raise ValueError("Unexpected approved artwork")
    im=Image.open(path).convert("RGBA");assert im.size==(32,48) and im.getbbox()
    x0,y0=16,64-im.getbbox()[3];p=[(0,0,0)];pixels=[[0]*64 for _ in range(64)];mp={}
    for y in range(48):
        for x in range(32):
            r,g,b,a=im.getpixel((x,y))
            if a:
                assert a==255
                rgb=(r,g,b)
                if rgb not in mp:mp[rgb]=len(p);p.append(rgb)
                pixels[y+y0][x+x0]=mp[rgb]
    assert len(p)==16
    gfx=bytes(pixels[ty+y][tx+x]|(pixels[ty+y][tx+x+1]<<4) for ty in range(0,64,8) for tx in range(0,64,8) for y in range(8) for x in range(0,8,2))
    return gfx,struct.pack("<16H",*(r//8|(g//8)<<5|(b//8)<<10 for r,g,b in p))
def build(rom,art,code):
    if len(rom)!=33554432 or digest(rom)!=SHA:raise ValueError("Expected pinned Unbound donor")
    if digest(code)!=CODE:raise ValueError("Unexpected authored return code")
    if u32(rom,GFX)!=GBA+0xebe12c or u32(rom,PALETTE)!=0x08f498c8 or rom[PALETTE+4:PALETTE+8]!=bytes.fromhex("1d120000"):raise ValueError("Graphics or palette slot drift")
    tiles,pal=artwork(art);pack=bytearray()
    def chunk(data,align=4):
        while len(pack)%align:pack.append(0)
        addr=GBA+FREE+len(pack);pack.extend(data);return addr
    frame=chunk(tiles);palette=chunk(pal)
    anim=chunk(bytes.fromhex("00000100ffff0000"));anims=chunk(struct.pack("<I",anim));frames=chunk(struct.pack("<IHxx",frame,2048))
    info=bytearray(rom[TEMPLATE:TEMPLATE+36]);struct.pack_into("<HHHHhh",info,0,0xffff,0x121d,0x11ff,2048,64,64)
    info[12:16]=bytes([0xda,0,0,0]);struct.pack_into("<II",info,24,anims,frames);info_ptr=chunk(info)
    thumb=chunk(code)
    start=GBA+FREE+len(pack);s=Script(start)
    s.emit(0x6a);s.message("prompt",5);s.eq(0x800d,1,"request");s.goto("exit")
    s.label("request");s.emit(0x68,0x23);s.pointer(thumb+1)
    s.eq(0x800d,0,"refused");s.message("ready");s.goto("exit")
    s.label("refused");s.message("unavailable");s.label("exit");s.emit(0x68,0x6c,2)
    for k,m in (("prompt","Return to New Bark Town?$"),("ready","The phonebox hums...$"),("unavailable","Johto is not ready.\nYour adventure is safe.$")):
        s.label(k);s.b.extend(text(m))
    script=chunk(s.done());assert script==start
    changes=[(GFX,info_ptr),(PALETTE,palette)]
    for group,num,h,e,objects,count,x,y in SITES:
        group_at=(u32(rom,0xb70498+group*4)^0xb749de)-GBA
        if u32(rom,group_at+num*4)!=GBA+h or u32(rom,h+4)!=GBA+e or rom[e]!=count or u32(rom,e+4)!=GBA+objects:raise ValueError("Native map event drift")
        layout=u32(rom,h)-GBA;w,hh=struct.unpack_from("<II",rom,layout);grid=u32(rom,layout+12)-GBA
        for xx,yy in ((x,y),(x,y+1)):
            cell=struct.unpack_from("<H",rom,grid+2*(xx+yy*w))[0]
            if cell&0x0c00:raise ValueError("Blocked door or approach")
        for n,p,size,ofs in zip(rom[e:e+4],struct.unpack_from("<4I",rom,e+4),(24,8,16,12),(4,0,0,0)):
            for i in range(n):
                if struct.unpack_from("<hh",rom,p-GBA+i*size+ofs) in ((x,y),(x,y+1)):raise ValueError("Occupied door or approach")
        old=rom[objects:objects+24*count];local=max(old[::24])+1
        obj=struct.pack("<BBBBhhBBHHHIHxx",local,234,0,0,x,y,0 if group==4 else 3,8,0,0,0,script,0)
        new=chunk(old+obj);event=bytearray(rom[e:e+20]);event[0]+=1;struct.pack_into("<I",event,4,new);changes.append((h+4,chunk(event)))
    if rom[FREE:FREE+len(pack)]!=b"\xff"*len(pack):raise ValueError("Reserved padding occupied")
    out=bytearray(rom);out[FREE:FREE+len(pack)]=pack
    for p,v in changes:struct.pack_into("<I",out,p,v)
    return bytes(out)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("donor","art","output","toolchain"):p.add_argument(k,type=Path)
    a=p.parse_args();data=build(a.donor.read_bytes(),a.art,request(a.toolchain))
    with a.output.open("xb") as f:f.write(data)
    print(digest(data))
