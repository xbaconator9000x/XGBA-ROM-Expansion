"""Private, exact-donor Radical Red Pallet phonebox fixture. No travel by design.

Requires the separately supplied local approved orange PNG. Writes a new local
cartridge, preserving stock ROM/map event lists and save format. The native
graphics slot is absent from audited map object templates; this does not prove
that every narrative script in Radical Red is free of dynamic references.
"""
import argparse, hashlib, struct
from pathlib import Path
from PIL import Image
SHA='679d112cdfe699c2793d82c7e7999ac9dfca9e222ad5a85d4f8f1e457cd0283f'
ART='867036bd7e2564d8e412ab6283a0761f9e9efb3c95233d789f6fbd2be9732612'
GBA=0x08000000
HEADER=0x350618; EVENT=0x7342f4; STOCK_OBJECTS=0x7341d0
GFX=0xeb1000+239*4; PALETTE=0x35d220+187*8; TEMPLATE=0x11596b0
FREE=0x1fda000
sha=lambda b:hashlib.sha256(b).hexdigest()
u32=lambda b,p:struct.unpack_from('<I',b,p)[0]
def encode(s):
 return bytes(0 if c==' ' else 0xad if c=='.' else 0xbb+ord(c)-ord('A') if c.isupper() else 0xd5+ord(c)-ord('a') for c in s)+b'\xff'
def artwork(path):
 if sha(path.read_bytes())!=ART:raise ValueError('Unexpected authored artwork')
 im=Image.open(path).convert('RGBA');assert im.size==(32,48) and im.getbbox()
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
 palette=struct.pack('<16H',*(r//8|(g//8)<<5|(b//8)<<10 for r,g,b in p))
 return gfx,palette
def build(rom,art):
 if len(rom)!=33554432 or sha(rom)!=SHA: raise ValueError('Expected pinned Radical Red private donor')
 if u32(rom,HEADER+4)!=EVENT+GBA or u32(rom,EVENT+4)!=STOCK_OBJECTS+GBA or rom[EVENT]!=5:raise ValueError('Event header drift')
 x,y=20,13
 layout=u32(rom,HEADER)-GBA;w,h=struct.unpack_from('<II',rom,layout);grid=u32(rom,layout+12)-GBA
 assert (w,h)==(24,20)
 for dy in (0,1):assert struct.unpack_from('<H',rom,grid+2*(x+(y+dy)*w))[0]&0x0c00==0
 counts=rom[EVENT:EVENT+4]; ptrs=struct.unpack_from('<4I',rom,EVENT+4)
 for count,p,n,d in zip(counts,ptrs,(24,8,16,12),(4,0,0,0)):
  for i in range(count):
   xx,yy=struct.unpack_from('<hh',rom,p-GBA+n*i+d);assert (xx,yy) not in [(x,y),(x,y+1)]
 assert u32(rom,GFX)==GBA+0xeb35a8 and rom[PALETTE+4:PALETTE+8]==bytes.fromhex('cb120000')
 assert u32(rom,PALETTE)==0x092c264c
 tiles,palette=artwork(art);pack=bytearray()
 def chunk(data,align=4):
  while len(pack)%align:pack.append(0)
  addr=GBA+FREE+len(pack);pack.extend(data);return addr
 frame=chunk(tiles);pal=chunk(palette)
 anim=chunk(bytes.fromhex('00000100ffff0000'))
 anims=chunk(struct.pack('<I',anim))
 frames=chunk(struct.pack('<IHxx',frame,2048))
 info=bytearray(rom[TEMPLATE:TEMPLATE+36])
 struct.pack_into('<HHHHhh',info,0,0xffff,0x12cb,0x11ff,2048,64,64)
 info[12:16]=bytes([0xda,0,0,0])
 struct.pack_into('<II',info,24,anims,frames)
 info_ptr=chunk(info)
 msg=chunk(encode('The orange phonebox hums.'))
 script=chunk(b'\x6a\x0f\x00'+struct.pack('<I',msg)+b'\x09\x04\x6c\x02')
 original=rom[STOCK_OBJECTS:STOCK_OBJECTS+5*24]
 assert all(original[i*24]!=6 for i in range(5))
 obj=struct.pack('<BBBBhhBBHHHIHxx',6,239,0,0,x,y,3,8,0,0,0,script,0)
 objects=chunk(original+obj)
 evt=bytearray(rom[EVENT:EVENT+20]);evt[0]+=1;struct.pack_into('<I',evt,4,objects)
 event=chunk(evt)
 assert rom[FREE:FREE+len(pack)]==b'\xff'*len(pack)
 out=bytearray(rom);out[FREE:FREE+len(pack)]=pack
 for addr,ref in ((HEADER+4,event),(GFX,info_ptr),(PALETTE,pal)):struct.pack_into('<I',out,addr,ref)
 assert out[EVENT:EVENT+20]==rom[EVENT:EVENT+20]
 return bytes(out)
if __name__=='__main__':
 a=argparse.ArgumentParser(description=__doc__)
 for arg in ('donor','sprite','output'):a.add_argument(arg,type=Path)
 p=a.parse_args(); data=build(p.donor.read_bytes(),p.sprite)
 with p.output.open('xb') as f:f.write(data)
 print(sha(data))
