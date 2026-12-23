"""A palette-only orange variant of Wade's exact local phonebox art.
No source pixels shipped, no resampling; neutral baked shadow stays unchanged.
"""
from pathlib import Path
import argparse,hashlib
from PIL import Image
PIN='c0ae5a88fda8c718085b17ffa43c3b51bd5e7dd3e4a30cffcf82eccadfc9e676'
RAMP={
(25,41,99):(88,40,24),
(58,66,156):(200,96,32),
(58,90,181):(232,128,48),
(49,49,132):(144,64,24),
(156,173,255):(248,176,80),
(206,214,255):(248,224,168),
(107,140,239):(248,152,48),
(33,66,255):(248,192,40),
(0,41,255):(232,120,16),
(115,123,230):(224,128,64),
}
MUTED_RAMP={
(25,41,99):(128,88,64),(58,66,156):(200,128,80),
(58,90,181):(216,152,104),(49,49,132):(160,104,72),
(156,173,255):(232,176,120),(206,214,255):(248,224,176),
(107,140,239):(232,160,96),(33,66,255):(232,192,112),
(0,41,255):(216,136,72),(115,123,230):(208,144,96),
(49,49,74):(64,72,104),
}
def recolour(source,muted=False):
    ramp=MUTED_RAMP if muted else RAMP
    raw=Path(source).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError('Expected exact approved local 32x48 sprite')
    original=Image.open(source).convert('RGBA');out=original.copy()
    assert original.size==(32,48)
    for y in range(48):
        for x in range(32):
            r,g,b,a=original.getpixel((x,y))
            if a not in (0,255):raise ValueError('Nonbinary alpha')
            if a and (r,g,b) in ramp:out.putpixel((x,y),(*ramp[r,g,b],a))
    if out.getchannel('A').tobytes()!=original.getchannel('A').tobytes() or len({p[:3] for p in out.get_flattened_data() if p[3]})!=15:raise ValueError('Geometry or palette changed unexpectedly')
    return out

def patch_palette(rom,source,muted=False):
    """Exact native palette only; no artwork geometry or program changes."""
    import struct
    from xgba_tardis_tall_art import tall_art
    allowed={
      'aeb8682cfadacfdd9db9395a4140f6b75141e1bf8573b337a97e2cf39ce37dc1':0x49515c,
      'fcf389e92a3b8aeccb097e8852159b74874b76d7343c7816f2d337029d8319cf':0x49515c,
      'a4c63532c555e9d1549de948fd673860f6d5483af9500bfba1cee4633f3330c2':0x27effc,
      '19456f3b73fe97b92a5d0043c13436d1f77ed7c5a6c38ad8fffb2c02ed62e0dc':0x27effc,
    }
    sha=hashlib.sha256(rom).hexdigest()
    if sha not in allowed:raise ValueError('Unreviewed local cartridge')
    recolour(source,muted) # exact art authorization and validation
    _,palette,_=tall_art(source)
    def bgr555(p):return b''.join(struct.pack('<H',(r>>3)|((g>>3)<<5)|((b>>3)<<10)) for r,g,b in p)
    old=bgr555(palette);ramp=MUTED_RAMP if muted else RAMP;new=bgr555([ramp.get(c,c) for c in palette])
    off=allowed[sha]
    if rom.count(old)!=1 or rom[off:off+32]!=old:raise ValueError('Exact palette anchor drift')
    return rom[:off]+new+rom[off+32:]

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--rom',type=Path);p.add_argument('--muted',action='store_true');a=p.parse_args()
    if a.output.exists():raise ValueError("Won't overwrite original")
    if a.rom:a.output.write_bytes(patch_palette(a.rom.read_bytes(),a.source,a.muted))
    else:recolour(a.source,a.muted).save(a.output)
