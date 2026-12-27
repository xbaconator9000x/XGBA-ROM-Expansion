"""Lossless destination-frame normalization for 64x64 GBA 4bpp back sprites.

Never scales, crops or changes a visible palette index. Origin resource pages
remain intact. Destination adapters supply the explicitly reviewed baseline.
"""
from xgba_foreign_ghost_rowlet_pages import check

def pixels(tiles):
    check(len(tiles)==2048,'single 64x64 4bpp picture required')
    a=[[0]*64 for _ in range(64)]
    for i,b in enumerate(tiles):
        tile,k=divmod(i,32);y=(tile//8)*8+k//4;x=(tile%8)*8+2*(k%4)
        a[y][x]=b&15;a[y][x+1]=b>>4
    return a

def tiles_from_pixels(a):
    return bytes(a[(t//8)*8+k//4][(t%8)*8+2*(k%4)]|
                 a[(t//8)*8+k//4][(t%8)*8+2*(k%4)+1]<<4
                 for t in range(64) for k in range(32))

def bounds(a):
    pts=[(x,y) for y,row in enumerate(a) for x,v in enumerate(row) if v]
    check(bool(pts),'empty sprite')
    return min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts),max(y for x,y in pts)

def translate_bottom(tiles,target):
    a=pixels(tiles);x0,y0,x1,y1=bounds(a)
    dy=target-y1
    check(0<=y0+dy<=y1+dy<64,'destination framing would clip visible pixels')
    b=[[0]*64 for _ in range(64)]
    for y in range(y0,y1+1):b[y+dy]=a[y][:]
    return tiles_from_pixels(b)

# Stage this AFTER the reviewed whole cartridge builders so prior custody
# and transfer-profile pins remain untouched. Consumers must pin the new
# output digest explicitly; do not relax the native travel hash gate.
GHOST_COMBINED='ca7350df74e1262cd1bff37155a8b9d4fb424c1ddcb37ba4a8582c6179f726e5'
HEART_SOUL_COMBINED='5d72afe520b60a02a400b153ed3d36def8adb1246a5e2ed4a416d27c6df7e6b2'
GHOST_FRAMED='f1fb4efab4367b78a6c7647b6084e3e25575aea7bce7ce90943a9fc43f6c0c0c'
HEART_SOUL_FRAMED='e7b36d4afd54fd1f0e4b11693e68a75e16daab07daeb6e22fec5f3714706c6cc'

def frame_literal(out,ptr,source,target):
    """Replace only a verified, same-size literal stream; no pointer or palette edits."""
    from xgba_foreign_ghost_rowlet_pages import lz_page
    from xgba_foreign_rr_battle_diagnostic import literal_lz
    at=ptr-0x08000000
    raw=lz_page(out,ptr,2048);old=literal_lz(raw)
    check(raw==source and out[at:at+len(old)]==old,'origin literal stream mismatch')
    new=literal_lz(translate_bottom(raw,target))
    check(len(new)==len(old),'unexpected native stream size')
    out[at:at+len(old)]=new

def ghost_candidate(raw,fr,ghost):
    from xgba_shared_dex_extract import FR,GG,graphics,u32,u16
    from xgba_foreign_ghost_rowlet_pages import digest
    check(digest(raw)==GHOST_COMBINED and digest(fr)==FR.sha and digest(ghost)==GG.sha,'exact reviewed framed candidate/donors required')
    # Destination's native Rowlet (not a stock FR sprite) touches y63.
    # The host's player canvas origin is y49, measured in native battle.
    check(bounds(pixels(graphics(ghost,1)[0]['back.tiles']))[3]==63,'native destination baseline drift')
    out=bytearray(raw);tab=u32(raw,0x12c)-0x08000000
    for species,slot in ((1,440),(7,442)):
        at=tab+slot*8
        check(u16(raw,at+4)==2048 and u16(raw,at+6)==slot,'native foreign sheet registry mismatch')
        frame_literal(out,u32(raw,at),graphics(fr,species)[0]['back.tiles'],63)
    check(digest(out)==GHOST_FRAMED,'reviewed Ghost framed output mismatch')
    return bytes(out)

def hns_candidate(raw,ghost):
    from xgba_shared_dex_extract import GG,graphics,u32
    from xgba_foreign_ghost_rowlet_pages import digest
    check(digest(raw)==HEART_SOUL_COMBINED and digest(ghost)==GG.sha,'exact reviewed H&S candidate/donor required')
    out=bytearray(raw);at=0x7e6acc+1524*268;template=0x7e6acc+722*268
    # H&S inherited native Rowlet back coordinate offset is 15. With
    # a 64px canvas its local artwork baseline is 63-offset (=48).
    offset=raw[at+0x8b]
    check(offset==raw[template+0x8b]==15,'native H&S presentation metadata drift')
    frame_literal(out,u32(raw,at+0x5c),graphics(ghost,1)[0]['back.tiles'],63-offset)
    check(digest(out)==HEART_SOUL_FRAMED,'reviewed H&S framed output mismatch')
    return bytes(out)

if __name__=='__main__':
    import argparse
    from pathlib import Path
    from xgba_foreign_ghost_rowlet_pages import digest
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',choices=('ghost','heart-soul'))
    for n in ('candidate','ghost','output'):p.add_argument(n,type=Path)
    p.add_argument('--firered',type=Path)
    a=p.parse_args()
    if a.destination=='ghost':
        check(a.firered is not None,'stock FR donor required')
        out=ghost_candidate(a.candidate.read_bytes(),a.firered.read_bytes(),a.ghost.read_bytes())
    else:out=hns_candidate(a.candidate.read_bytes(),a.ghost.read_bytes())
    with a.output.open('xb') as f:f.write(out)
    print(digest(out))
