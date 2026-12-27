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
# Exact independently reconstructed, disjoint R88 composite candidates.
HNS_DOOR_ONLY='da91b4cf1ad3743ce8c814889a19e9cae32d23a4ce996c10e38c910e46debb0b'
HNS_COMBINED_DOOR='cbbc1bd836cb13a707a292768213305d981870894e0fa1d770ce047ee6a93410'
GG_COMBINED_DOOR='0d691726481bf716532a7d40cd708ef28700824a63a66d58f92220f6568e8e34'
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

# Door frames use the exact approved 64x64 native 4bpp art. Only the
# double-door panel changes; roof, trim, lamp and all transparent pixels
# are preserved. Frame index 1 is a recessed dark opening between hinges.
def open_door(closed):
    check(len(closed)==2048,'Expected native 64x64 art')
    def addr(x,y):return ((y//8)*8+x//8)*32+(y%8)*4+(x%8)//2
    def get(x,y):return (closed[addr(x,y)]>>(4*(x%2)))&15
    out=bytearray(closed)
    def setp(x,y,v):
        a=addr(x,y);s=4*(x%2)
        out[a]=(out[a]&~(15<<s))|(v<<s)
    # Measured approved bitmap: x24..40 outer frame, rows 44..62.
    # Fold the left/right six-pixel panels toward their original hinges.
    # Index 11 is the native dark door seam; all changes stay inside panels.
    for y in range(45,62):
        check(get(24,y)==11 and get(39,y)==11 and get(31,y)==11,'Door panel geometry drift')
        for x in range(25,39):
            v=get(25+(x-25)*2,y) if x<=27 else get(33+(x-36)*2,y) if x>=36 else 11
            setp(x,y,v)
    return bytes(out)

def door_install(raw,world):
    # Run on exact output of the shadow or grayscale transform above.
    # Both variants use identical original 64x64 billboard and walk script.
    check(world in ('heart-soul','ghost'),'Unsupported native door world')
    hns=world=='heart-soul'
    expected='d68a5a8783d2f9277d59b0f9f835d99d88371487adb4daa242c337827f6643a6' if hns else '08ca9f38c1a99f78e627b22815779a735561f8099aeb50ec5f195c9d839f8fdd'
    check(sha(raw)==expected,'Exact shadow/contrast variant required')
    out=bytearray(raw);base=0x08000000;free=0x1ffe000;limit=0x1fff000
    check(raw[free:limit]==b'\xff'*(limit-free),'Private door allocation occupied')
    def ptr(at):return struct.unpack_from('<I',raw,at)[0]-base
    d=0x50416c if hns else ptr(ptr(0x5f2f4)+152*4)
    frame=ptr(ptr(d+28));closed=raw[frame:frame+2048]
    pack=bytearray()
    def add(data):
        while len(pack)%4:pack.append(0xff)
        a=base+free+len(pack);pack.extend(data);return a
    def word(n):return struct.pack('<I',n)
    def move(local,at):return b'\x4f'+struct.pack('<H',local)+word(at)+b'\x51'+struct.pack('<H',local)
    def pause(n):return b'\x28'+struct.pack('<H',n)
    opened=add(open_door(closed))
    frames=add(struct.pack('<IHxxIHxx',base+frame,2048,opened,2048))
    closed_anim=add(bytes.fromhex('00000100ffff0000'))
    open_anim=add(bytes.fromhex('01000100ffff0000'))
    # Native standard facing/movement animation IDs north 1/5, south 0/4.
    # All unused animation indices remain closed. A static frame is enough;
    # native event advances the animation when the door is commanded.
    anims=add(b''.join(word(open_anim if i in (1,5) else closed_anim) for i in range(32)))
    struct.pack_into('<II',out,d+24,anims,frames)
    check(raw[d+12]&0x40,'Native inanimate flag drift')
    out[d+12]&=~0x40
    # FRLG native save may restore a cached inanimate ObjectEvent. Its
    # 0x5f reloads the live flag from the new graphics record before facing;
    # the native StartAnimInDirection action is 0x45, not H&S's 0x39.
    face_open=add(b'\x01\x39\xfe' if hns else b'\x5f\x01\x45\xfe');face_close=add(b'\x00\x39\xfe' if hns else b'\x5f\x00\x45\xfe')
    local=10 if hns else 6
    # Native script has exactly two player applymovement instructions:
    # input hide/boarding and output reveal/walk. Replace each instruction
    # with a native CALL of equal padded length. Original WAITMOVEMENT
    # remains; wrapper does its own wait before closing.
    script=0x1fff038
    src=raw[script:script+0x300]
    matches=[script+i for i in range(len(src)-7) if src[i:i+3]==b'\x4f\xff\x00']
    check(len(matches)==2,'Expected exactly two native player movement commands')
    for i,at in enumerate(matches):
        native=struct.unpack_from('<I',raw,at+3)[0];a=native-base
        expected_move=(b'\x09\x54\xfe' if i==0 else b'\x00\x55\x08\xfe') if hns else (b'\x11\x60\xfe' if i==0 else b'\x00\x61\x10\xfe')
        check(raw[a:a+len(expected_move)]==expected_move,'Native boarding/exit movement drift')
        wrapped=add(move(local,face_open)+pause(6)+move(255,native)+pause(3)+move(local,face_close)+b'\x03')
        out[at:at+7]=b'\x04'+word(wrapped)+b'\x00\x00'
    check(len(pack)<limit-free,'Door allocation capacity exceeded')
    out[free:free+len(pack)]=pack
    return bytes(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('world',choices=('ghost','heart-soul'))
    p.add_argument('candidate',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--door',action='store_true',help='Native H&S/Ghost boarding and exit door')
    a=p.parse_args();out=(ghost_contrast if a.world=='ghost' else hns_shadowless)(a.candidate.read_bytes())
    if a.door:
        out=door_install(out,a.world)
    with a.output.open('xb') as f:f.write(out)
    print(sha(out))
