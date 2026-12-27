"""Stage one previously witnessed Ghost Rowlet into reviewed EE fixture.
Requires rebuilt native .gba/.elf; all raw data stays private."""
import argparse,struct,subprocess
from pathlib import Path
from xgba_tardis_party import checked_sections,checksum,digest,pack_record,unpack_record,u16,u32,put16,put32,EXPECTED_TABLE,HNS_PARTY
from xgba_tardis_hoenn_party import EE_LAYOUT,EE_PARTY

SOURCE_SAVE='488caf297fd8a819e3fc9bfd0fe37c49c7b9e87aa9db156bf35da05642459565'
DEST_SAVE='c5403509e79201602a99bd9e8ddaf7de307a7dce750a5763dc8105917f926200'
SPECIES=1573
MOVE=848

def require(ok,error):
    if not ok:raise ValueError(error)

def symbols(elf):
    res={}
    for row in subprocess.check_output(['readelf','-sW',str(elf)],text=True).splitlines():
        a=row.split()
        if len(a)==8 and a[3]=='OBJECT':res[a[7]]=int(a[1],16),int(a[2],0)
    return res

def verify(rom,elf):
    sym=symbols(elf)
    def row(name,i,w):
        start,sz=sym[name];at=start-0x8000000
        require(sz%w==0 and i<sz//w,'compiled table geometry drift')
        return rom[at+i*w:at+(i+1)*w]
    normal=row('gSpeciesInfo',722,264);ghost=row('gSpeciesInfo',SPECIES,264)
    require(normal[:8]==bytes((68,55,55,42,50,50,13,3)) and ghost[:8]==bytes((45,49,49,45,65,65,13,8)),'compiled local or origin stats drift')
    require(struct.unpack_from('<3H',ghost,24)==(65,113,0),'compiled Scrappy binding drift')
    require(u16(ghost,60)==0 and u32(ghost,0xa0)==0,'foreign dex/evolution not isolated')
    move=row('gMovesInfo',MOVE,64)
    require(u16(move,8)==1 and u16(move,10)==0x1428 and u16(move,12)&127==95 and move[14]==35,'native Startle compiler drift')
    for off,name in ((0x58,'sXgbaGhostFront'),(0x5c,'sXgbaGhostBack'),(0x60,'sXgbaGhostNormal'),(0x64,'sXgbaGhostShiny'),(0x68,'sXgbaGhostIcon')):
        require(u32(ghost,off)==sym[name][0] and u32(normal,off)!=sym[name][0],'origin asset pointer binding drift')
    return digest(rom)

def stage(source,dest):
    require(digest(source)==SOURCE_SAVE and digest(dest)==DEST_SAVE,'reviewed native checkpoints required')
    _,s=checked_sections(source,EXPECTED_TABLE);gen,t=checked_sections(dest,EE_LAYOUT)
    o=s[1]+HNS_PARTY;d=t[1]+EE_PARTY
    require(u32(source,o-4)==2 and u32(dest,d-4)==1,'native starting party geometry')
    card=source[o:o+100]
    pid,trainer,p=unpack_record(card)
    g,a,m=bytearray(p['G']),bytearray(p['A']),bytearray(p['M'])
    require((u16(g,0)&2047,u16(a,0),u32(g,4),u32(m,8))==(1524,935,169,1<<29),'reviewed H&S origin card drift')
    put16(g,0,(u16(g,0)&~2047)|SPECIES);put16(a,0,MOVE);m[1]=209
    new=pack_record(card[:32],{**p,'G':g,'A':a,'M':m},card[80:])
    out=bytearray(dest)
    out[d:d+200]=new+dest[d:d+100]
    put32(out,d-4,2);put16(out,t[1]+0xff6,checksum(out[t[1]:t[1]+EE_LAYOUT[1][1]]))
    require(checked_sections(out,EE_LAYOUT)[0]==gen,'native candidate Flash verification failed')
    return bytes(out)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('rom','elf','hns','ee','output'):ap.add_argument(arg,type=Path)
    a=ap.parse_args()
    print('verified candidate',verify(a.rom.read_bytes(),a.elf))
    data=stage(a.hns.read_bytes(),a.ee.read_bytes())
    with a.output.open('xb') as f:f.write(data)
    print('staged',digest(data))

