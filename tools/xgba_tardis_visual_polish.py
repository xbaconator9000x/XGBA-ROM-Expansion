"""Exact post-build TARDIS presentation adjustments (private owner carts).

No save or gameplay changes. Shadow is currently an automatically generated
blended field-effect OBJ in H&S, distinct from the 64x64 box sprite. Disable
that effect at its reviewed graphics record; the map itself is unmodified.
Ghost's washed-out grayscale is mapped monotonically across BGR555 0..31.
Old runtime SHA pins remain separate until a new variant is natively tested.
"""
import argparse, hashlib, struct
from pathlib import Path

HNS='e7b36d4afd54fd1f0e4b11693e68a75e16daab07daeb6e22fec5f3714706c6cc'
GG='f1fb4efab4367b78a6c7647b6084e3e25575aea7bce7ce90943a9fc43f6c0c0c'
HNS_SHADOW=0x504178
GG_PALETTE=0x1fd0c84
GRAY=(0,28,23,24,19,11,22,12,18,21,15,9,15,20,29,22)

def check(ok,info):
    if not ok: raise ValueError(info)
def sha(data):return hashlib.sha256(data).hexdigest()
def colors(shades):return struct.pack('<16H',*(v*0x421 for v in shades))
def contrast(palette):
    """Stretch only visible shades; transparency slot zero is unchanged."""
    check(len(palette)==32,'Expected 16 BGR555 entries')
    raw=struct.unpack('<16H',palette)
    check(all(v<0x8000 and v&31==(v>>5)&31==(v>>10)&31 for v in raw),'Expected grayscale palette')
    values=[v&31 for v in raw[1:]]
    lo,hi=min(values),max(values)
    check(lo<hi,'Palette has no contrast range')
    span=hi-lo
    return struct.pack('<16H',raw[0],*(((v-lo)*31+span//2)//span*0x421 for v in values))

def hns_shadowless(raw):
    check(sha(raw)==HNS,'Exact reviewed framed H&S candidate required')
    check(raw[HNS_SHADOW]==0x42,'Object graphics flag drift')
    # Bitfield: paletteSlot bits0..3, shadowSize bits4..5, inanimate bit6,
    # compressed bit7. Set SHADOW_SIZE_NONE (3), preserving all other bits.
    # New Bark ground entries are the original grass, not the old baked map.
    grid=0x1217d84
    for x,y,v in ((23,13,0x3000),(24,13,0x3001),(23,14,0x3008),(24,14,0x3009)):
        check(struct.unpack_from('<H',raw,grid+2*(y*30+x))[0]==v,'Ground tile drift')
    out=bytearray(raw);out[HNS_SHADOW]=(raw[HNS_SHADOW]&~0x30)|0x30
    return bytes(out)

def ghost_contrast(raw):
    check(sha(raw)==GG,'Exact reviewed framed Ghost candidate required')
    check(raw[GG_PALETTE:GG_PALETTE+32]==colors(GRAY),'TARDIS palette drift')
    out=bytearray(raw);out[GG_PALETTE:GG_PALETTE+32]=contrast(colors(GRAY))
    return bytes(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('world',choices=('ghost','heart-soul'))
    p.add_argument('candidate',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();out=(ghost_contrast if a.world=='ghost' else hns_shadowless)(a.candidate.read_bytes())
    with a.output.open('xb') as f:f.write(out)
    print(sha(out))
