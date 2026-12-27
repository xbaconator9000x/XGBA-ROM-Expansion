"""Lossless exact RR destination back-sprite framing, no origin modification.

Measured native RR player canvas origin (40,49) for imported Rowlet. A raw
bottom at 63 causes 48 opaque pixels to intersect the native dialog at y112.
Translate the whole origin sheet up two pixels (screen bottom y110), matching
the stock native back sprite baseline with one clear pixel above the text.
Caroot already exactly matches the native opposing Squirtle bottom y71; leave
its native front pointer, artwork, coordinates and palette untouched.
"""
from xgba_foreign_ghost_rowlet_pages import SOURCE,PREFIX,extract,check,digest,lz_page
from xgba_battle_sprite_framing import frame_literal,bounds,pixels
from xgba_tardis_party import u32,u16

CANDIDATE='004a5bd010562bfedf639c5e14d8a590da083a8d7dbec85459d035c0b29f776f'
SLOT=252
BACK_TABLE=0x17b6dc4
BACK_COORDS=0x17b5830
FRAMED='dc5299558204c5b331d91ce86bb2304d821b73851246668b1efcaa4a0157f75f'

def frame(raw,ghost):
    check(digest(raw)==CANDIDATE and digest(ghost)==SOURCE,'unreviewed RR Rowlet framing donor')
    check(raw[BACK_COORDS+4*SLOT:BACK_COORDS+4*(SLOT+1)]==bytes.fromhex('88010000'),'native RR back coordinate offset drift')
    at=BACK_TABLE+8*SLOT
    check(u16(raw,at+4)==2048 and u16(raw,at+6)==SLOT,'native RR alias graphics registry drift')
    source=extract(ghost)[PREFIX+'back.tiles']
    check(bounds(pixels(source))==(10,18,59,63),'reviewed Ghost Rowlet sprite geometry drift')
    out=bytearray(raw)
    frame_literal(out,u32(raw,at),source,61)
    check(digest(out)==FRAMED,'framed RR output drift')
    return bytes(out)

if __name__=='__main__':
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('candidate','ghost','output'):p.add_argument(n,type=Path)
    a=p.parse_args();out=frame(a.candidate.read_bytes(),a.ghost.read_bytes())
    with a.output.open('xb') as f:f.write(out)
    print(digest(out))
