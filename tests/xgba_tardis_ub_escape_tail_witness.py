"""Private diagnostic only: unchanged native escape tail, no flag writes.
Never package the derived diagnostic ROM or coordinate-only copies. This
module accepts only exact local fixture hashes, not player saves.
"""
import argparse,struct
from hashlib import sha256
from pathlib import Path
from xgba_tardis_unbound_bag_witness import banks,checksum,LAYOUT
from xgba_tardis_ub_story_gate import escape_checkpoint
GATE='3aedb26c3e7c81537104a6190474c4997b59ca0b38283c6638071e610d51b6a7'
FRESH='87a84610e293ac4443daa316a1dabc2cbf81102ce5124730c6336509ed91a3ee'
ESCAPED='4cb69da881dcfcec277c32ac8ce5da471a95cd415a177040ce5562347dd0cc99'
def digest(raw):return sha256(raw).hexdigest()
def diagnostic(rom):
    assert digest(rom)==GATE and rom[0x1ffb000:0x1ffb003]==b'\x2b\xf9\x08'
    out=bytearray(rom);out[0x1ffb000:0x1ffb005]=b'\x05'+struct.pack('<I',0x09e91148)
    return bytes(out)
def verify(before,after,cold):
    assert digest(before)==FRESH and digest(after)==ESCAPED and after==cold
    assert escape_checkpoint(before)==(False,(4,10,3,4),1)
    assert escape_checkpoint(after,require_door=False)==(True,(3,66,8,6),2)
    try:escape_checkpoint(after)
    except ValueError:pass
    else:raise AssertionError('Outside TARDIS checkpoint should refuse')
def location_copy(raw,target):
    # Only reviewed native Continue warp coordinate fields and checksums;
    # original escaped bit and every other story byte remain unchanged.
    assert digest(raw)==ESCAPED and target in ('town','base')
    g,m,x,y={'town':(3,66,25,12),'base':(4,10,3,4)}[target]
    gen,sec=banks(raw);out=bytearray(raw);out[sec[0]+9]|=1
    struct.pack_into('<bbbBhh',out,sec[1]+0xc,g,m,-1,0,x,y)
    for i in (0,1):struct.pack_into('<H',out,sec[i]+0xff6,checksum(out[sec[i]:sec[i]+LAYOUT[i][1]]))
    assert banks(out)[0]==gen and out[sec[2]+0xf]==raw[sec[2]+0xf]
    return bytes(out)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('fresh',type=Path);p.add_argument('escaped',type=Path);p.add_argument('cold',type=Path);a=p.parse_args();verify(*(getattr(a,k).read_bytes() for k in ('fresh','escaped','cold')));print('PASS_NATIVE_ESCAPE_TAIL_FLAG_FALSE_TO_TRUE_COLD_EXACT; isolated original native tail, not whole story')
