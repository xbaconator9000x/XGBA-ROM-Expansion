"""Exact Ghost Grey EV-preserving battle reward policy.

The owner-private stock profile patches the ordinary per-stat EV cap to zero.
That erases old EVs whenever the battle award routine visits a stat. Its
unchanged native CalculateMonStats still consumes the EV bytes. Return early
from the void native MonGainEVs routine instead: no native EV rewards at all,
but imported EVs remain valid, without changing IVs or stat calculation.
This derived ROM is not a general compatibility profile.
"""
from pathlib import Path
import argparse
from xgba_foreign_ghost_rowlet_pages import check,digest

ORIGINAL='2acb9cfc6e31400a6fe254cb2f0f061e9e997849a647c39a77cd0e897b2e965c'
FRAMED='f1fb4efab4367b78a6c7647b6084e3e25575aea7bce7ce90943a9fc43f6c0c0c'
PROFILE_PINS={
    ORIGINAL:'701c018e66ffbcf7a3d65e71a1e9c8a596273ed162fce3a679e6fa6353dc30bb',
    FRAMED:'c800f1530d61286bb05f8d90a92c84d79ed9208e73d85a8a6ed1ca5b6cd852c8',
}
ENTRY=0x43890
STAT_START,STAT_END=0x3e47c,0x3e734
def preserve_earned_evs(rom):
    check(len(rom)==32<<20 and digest(rom) in PROFILE_PINS,'unreviewed Ghost EV native ROM')
    check(rom[ENTRY:ENTRY+2]==b'\xf0\xb5','unreviewed award prologue')
    check(rom[0x439fc:0x439fe]==b'\x00\x28' and rom[0x43a02:0x43a04]==b'\x00\x30',
          'Ghost zero-EV cap mismatch')
    out=bytearray(rom)
    out[ENTRY:ENTRY+2]=b'\x70\x47' # bx lr; void routine, no stack or registers touched
    check(digest(out)==PROFILE_PINS[digest(rom)],'reviewed Ghost EV output mismatch')
    return bytes(out)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    result=preserve_earned_evs(a.source.read_bytes())
    with a.output.open('xb') as f:f.write(result)
    print(digest(result))
if __name__=='__main__':main()
