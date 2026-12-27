"""Exact new Hoenn native script boarding and source Ghost reconstruction."""
from pathlib import Path
import struct,argparse
from xgba_tardis_walk_entry import code,menu,text,BASE,digest
from xgba_r104_native_hoenn import ROM
from xgba_tardis_ghost_grey_direct_mono import build as ghost_direct
from xgba_rr_resident_avatar import avatar
from xgba_rr_resident_town import walk
from xgba_tardis_visual_guests import relabel
FREE=0x1fff000
def require(ok,msg):
    if not ok:raise ValueError(msg)
def ee_walk(raw,tc):
    require(digest(raw)==ROM,'exact combined source pin required')
    at=0x289c4e
    require(raw[0xdf2a08+8*24:0xdf2a08+9*24]==bytes.fromhex('098401000200100003080000000000004e9c280800000000'),'native TARDIS object/script drift')
    native,names=code(tc,0x0200156e,FREE)
    addr=BASE+FREE+len(native)
    script=bytearray(menu(addr,names,2,0x0823aa69,2,17))
    old=text('Home: Johto$');idx=script.find(old)
    require(idx>=0 and script.count(old)==1,'native menu label anchor')
    ref=struct.pack('<I',addr+idx);new=struct.pack('<I',addr+len(script))
    require(script.count(ref)==1,'native menu label pointer anchor')
    script=script.replace(ref,new)+text('Present: Johto$')
    payload=native+script
    require(raw[FREE:FREE+len(payload)]==b'\xff'*len(payload),'native walk tail occupied')
    out=bytearray(raw)
    out[FREE:FREE+len(payload)]=payload
    # Redirect actual compiled entry, including cached native object template.
    out[at:at+5]=b'\x05'+struct.pack('<I',addr)
    return bytes(out)
def ghost_walk(g,h,t,tc):
    x=ghost_direct(g,None,native_tall=t)
    require(digest(x)=='9d1fc1b401d60913913daa031a6c05fbcf96067492073d3bd7414a39975f08f2','native donor reconstruction drift')
    x=avatar(h,walk(x,3,25,14,0x09fd0001,69,tc),'ghost')
    require(digest(x)=='63776bdabd5d83af4a7789886cb39ade7b2439ac9def6b374d8ccef1fdecc313','reviewed Ghost avatar reconstruction drift')
    return relabel('gg',x)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('ghost','hns','tall','ee','toolchain','out'):p.add_argument(n,type=Path)
    a=p.parse_args();g=ghost_walk(a.ghost.read_bytes(),a.hns.read_bytes(),a.tall.read_bytes(),a.toolchain);e=ee_walk(a.ee.read_bytes(),a.toolchain)
    for n,r in (('gg-walk.gba',g),('ee-walk.gba',e)):
        (a.out/n).write_bytes(r);print(n,digest(r))
