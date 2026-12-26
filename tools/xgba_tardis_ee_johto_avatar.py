"""Exact authorized Johto Gold/Kris walking/running in the local native EE build.
No pixel data is embedded. Existing special-mode sprites/palettes remain intact.
Native 18-frame relative image table uses the same walk/run ordering as H&S.
"""
from pathlib import Path
import argparse,struct
from hashlib import sha256
HNS='cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191'
EE='c81006c7c877abcf95b8e52cb6f512bfb6b86fc643117d50f293f353993471d5'
BASE=0x08000000;FREE=0x1ffd000;OLD_TABLE=0x48f5e0;TABLE_END=0x48f808
REFS=(0x11cd9c,0x11e7d8,0x1238dc,0x124468,0x1244bc,0x124524,0x12459c,0x124c00,0x1275a4,0x129df4,0x12a480,0x12e1ac)
ROWS=((0x51f954,0x520254,0x51f934,0x491eb4,0x494a84,0x516288,0x1100,0x116c),
      (0x515c14,0x516514,0x515bf4,0x491278,0x4945b4,0x50a808,0x1110,0x116d))
def require(x,msg):
    if not x:raise ValueError(msg)
def u16(b,p):return struct.unpack_from('<H',b,p)[0]
def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def build(hns,ee):
    require(sha256(hns).hexdigest()==HNS and sha256(ee).hexdigest()==EE,'Exact reviewed private donor and board ROM required')
    require(ee[FREE:FREE+1024]==b'\xff'*1024,'Native free palette table occupied')
    table=bytearray(ee[OLD_TABLE:TABLE_END]);require(table[-8:]==bytes.fromhex('00000000ff110000'),'Native palette sentinel mismatch')
    tags=[u16(table,i+4) for i in range(0,len(table),8)];require(len(tags)==len(set(tags)),'Native palette tags not unique')
    table=table[:-8];out=bytearray(ee);allowed=set()
    def put(at,data):
        out[at:at+len(data)]=data;allowed.update(range(at,at+len(data)))
    for i,(walk,run,pal,desc,frame,art,old,new) in enumerate(ROWS):
        require(run-walk==9*256,'Johto walk/run geometry drift')
        require(struct.unpack_from('<HH',ee,desc+8)==(16,32) and u16(ee,desc+2)==old and u32(ee,desc+28)==BASE+frame,'Native normal geometry drift')
        require(u32(ee,frame)==BASE+art and u16(ee,frame+4)==256 and ee[frame+6]==1,'Native relative frames drift')
        require(new not in tags,'New palette tag collision')
        put(art,hns[walk:run+9*256])
        at=FREE+768+32*i
        put(at,hns[pal:pal+32])
        table.extend(struct.pack('<IHxx',BASE+at,new));put(desc+2,struct.pack('<H',new))
    table.extend(bytes.fromhex('00000000ff110000'));put(FREE,table)
    for ref in REFS:
        require(u32(ee,ref)==BASE+OLD_TABLE,'Native palette table reference drift');put(ref,struct.pack('<I',BASE+FREE))
    require(all(a==b or i in allowed for i,(a,b) in enumerate(zip(ee,out))),'Unexpected ROM byte mutation')
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('hns','ee','output'):p.add_argument(x,type=Path)
    a=p.parse_args();b=build(a.hns.read_bytes(),a.ee.read_bytes());a.output.open('xb').write(b);print(sha256(b).hexdigest())
