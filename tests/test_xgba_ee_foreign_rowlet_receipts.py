"""R82 native EE Save bridge acceptance; private user receipt inputs."""
import argparse,zipfile
from pathlib import Path
from xgba_foreign_rowlet_bridge import *
from xgba_tardis_party import checked_sections,FR_LAYOUT,unpack_record,pack_record,put16

def check(rom, frzip, staged, final):
    r=rom.read_bytes()
    assert digest(r)==PROFILES['ee'].rom_sha
    with zipfile.ZipFile(frzip) as z:f=z.read('fr-project.private.sav')
    assert digest(f)=='2d3344c5b2bf9702b1c5d2991c3843bd84e2e6e64e50541fabd3dbea5d096b45'
    _,s=checked_sections(f,FR_LAYOUT);card=f[s[1]+0x38:s[1]+0x9c]
    _,_,p=unpack_record(card);g,a=bytearray(p['G']),bytearray(p['A'])
    put16(g,0,1);put16(a,0,33)
    o=pack_record(card[:32],{**p,'G':g,'A':a},card[80:])
    st=staged.read_bytes();live=final.read_bytes()
    assert digest(st)=='10d4b9d6294d02cbf763fbb936c9b35dc0e14e718988f55be71bac86a956dee1'
    assert digest(live)=='e9408d869ab382ddb6f5e3a5de45aef59e512fe7fbaee02b62ec18c83382ff40'
    q=original(o)
    b,gen,s,offset,view=card_in_save(r,st,q.pid,q.ot)
    assert b.world=='ee' and gen==2
    assert project(o,view,b)==view
    assert stage_native(r,st,o,view)==st
    assert read_native(r,live,o,view)==(3,o)
    n,t=checked_sections(live,b.layout);at=t[1]+b.party
    assert n==3 and live[at:at+600]==st[s[1]+b.party:s[1]+b.party+600]
    print('PASS EE native Save generation 2->3, two exact party cards, canonical origin restored, Flash write/read validation')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('rom','frzip','staged','final'):ap.add_argument(arg,type=Path)
    a=ap.parse_args();check(a.rom,a.frzip,a.staged,a.final)

