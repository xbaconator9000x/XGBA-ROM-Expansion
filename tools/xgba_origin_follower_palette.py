"""Origin-bound follower palette adaptation for the reviewed Ghost Rowlet in H&S.

The origin has no verified compatible overworld sheet; preserve the destination's
native character-specific animated frames, perspective, render geometry and
palette indices. Allocate standalone monochrome palettes only for the imported
foreign species record, leaving the ordinary destination species untouched.
"""
from pathlib import Path
import struct
from xgba_foreign_ghost_rowlet_pages import SOURCE as GG_SOURCE,check,digest
from xgba_battle_sprite_framing import HEART_SOUL_FRAMED
from xgba_shared_dex_extract import graphics
from xgba_hns_foreign_rowlet import SPECIES,SLOT,BASE

NORMAL=0xf8
SHINY=0xfc
FREE=0x1f1fe00
TEMPLATE=722
HEART_SOUL_GHOST_FOLLOWER="ec451f9d413660549cf927bf9f5ac0fd5601163dbb21496969b7773b82fe4189"

def high_contrast_gray(raw):
    """Preserve transparent index and unused slots; stretch visible luminance."""
    check(len(raw)==32,'exact BGR555 palette required')
    a=struct.unpack('<16H',raw)
    check(all(v<0x8000 for v in a),'unsupported BGR555 entry')
    lum=lambda v:3*(v&31)+6*((v>>5)&31)+((v>>10)&31)
    active=[lum(v) for v in a[1:] if v]
    check(active and min(active)<max(active),'no visible palette contrast')
    low,high=min(active),max(active)
    # Distinct source luminances remain distinct where possible. Preserve
    # relative light/dark role rather than collapsing every shade to 4 colors.
    ordered=sorted(set(active));levels={};prev=-1
    for i,y in enumerate(ordered):
        ideal=((y-low)*31+(high-low)//2)//(high-low)
        level=max(prev+1,min(ideal,31-(len(ordered)-i-1)))
        levels[y]=level;prev=level
    out=[a[0]]+[0 if v==0 else levels[lum(v)]*1057 for v in a[1:]]
    return struct.pack('<16H',*out)

def candidate(hns,ghost):
    check(digest(hns)==HEART_SOUL_FRAMED and digest(ghost)==GG_SOURCE,'exact reviewed H&S/Ghost origin required')
    # Verify source visible normal palette is entirely grayscale; unused
    # source entries are not evidence of on-screen color.
    pages,_=graphics(ghost,1)
    used={((v>>s)&15) for k in ('front.tiles','back.tiles') for v in pages[k] for s in (0,4)}-{0}
    colors=struct.unpack('<16H',pages['normal.palette'])
    check(all((colors[i]&31)==((colors[i]>>5)&31)==((colors[i]>>10)&31) for i in used),'origin monochrome policy drift')
    at=SPECIES+SLOT*268;normal=SPECIES+TEMPLATE*268
    # Native exact 32x32 4bpp object metadata, 512-byte compressed frames
    # and independent raw palette pointers from original destination template.
    check(hns[at+0xb0:at+0xd4]==hns[normal+0xb0:normal+0xd4] and
          struct.unpack_from('<HHH',hns,at+0xb6)==(512,32,32),'native follower geometry/animation drift')
    check(hns[at+NORMAL:at+SHINY+4]==hns[normal+NORMAL:normal+SHINY+4],'ordinary follower palette binding drift')
    check(hns[FREE:FREE+64]==b'\xff'*64,'reserved origin palette space occupied')
    out=bytearray(hns)
    for i,offset in enumerate((NORMAL,SHINY)):
        ptr=struct.unpack_from('<I',hns,at+offset)[0]-BASE
        check(ptr%4==0 and 0<=ptr<=len(hns)-32,'bad native palette pointer')
        out[FREE+i*32:FREE+(i+1)*32]=high_contrast_gray(hns[ptr:ptr+32])
        struct.pack_into('<I',out,at+offset,BASE+FREE+i*32)
    check(out[normal:normal+268]==hns[normal:normal+268],'ordinary Rowlet changed')
    check(digest(out)==HEART_SOUL_GHOST_FOLLOWER,'reviewed follower output mismatch')
    return bytes(out)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('hns','ghost','output'):p.add_argument(n,type=Path)
    a=p.parse_args();data=candidate(a.hns.read_bytes(),a.ghost.read_bytes())
    with a.output.open('xb') as f:f.write(data)
    print(digest(data))
