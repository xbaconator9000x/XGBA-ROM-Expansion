"""Create a disposable Route101 test warp from the exact local roster witness.

Never run on player's canonical campaign. Explicitly sets a synthetic native
story flag/state so the controlled grass-walk test can enter a real battle.
"""
import argparse
from pathlib import Path
import struct
from xgba_tardis_hoenn_roster import (
    checked_sections, EE_LAYOUT, read_roster, check_crc, check_changes, digest,
)
EXPECTED="71e79a6ad09146fffaa20de52b1c2eebfa111c848ecbc9f886a0e273909c91c6"

def battle_fixture(raw):
    if digest(raw)!=EXPECTED: raise ValueError("Wrong exact fictional roster witness")
    _,s=checked_sections(raw,EE_LAYOUT);b=s[1];out=bytearray(raw)
    struct.pack_into("<bbbBhh",out,b+0xc,0,16,-1,0,14,11)
    out[s[0]+9]|=1
    allow={*range(b+0xc,b+0x14),s[0]+9}
    for flag in (0x2bc,0x2d0,0x381,0x860):
        off=0x1270+flag//8;at=s[1+off//3968]+off%3968
        out[at]|=1<<(flag%8);allow.add(at)
    off=0x139c+(0x4060-0x4000)*2;at=s[1+off//3968]+off%3968
    struct.pack_into("<H",out,at,3);allow.update((at,at+1))
    check_crc(out,s,EE_LAYOUT,[0,1,2]);check_changes(raw,out,allow,s,[0,1,2])
    if read_roster(out,"ee")!=read_roster(raw,"ee"):
        raise ValueError("Diagnostic warp changed roster")
    return bytes(out)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    data=battle_fixture(a.input.read_bytes())
    with a.output.open("xb") as f:f.write(data)
    print(digest(data))
