"""Convert the user's exact 144x32 RGBA overworld sheet into native indexed
9 x 16x32 frames. No pixel changes, no quantization, transparent index 0.
Reject any input exceeding a single native 4bpp palette."""
import argparse
from pathlib import Path
from PIL import Image
def convert(src):
    rgba=Image.open(src).convert('RGBA')
    if rgba.size!=(144,32):raise ValueError('Expected native 9-frame sheet')
    colors=[(0,0,0)];index={};out=Image.new('P',rgba.size)
    for y in range(rgba.height):
        for x in range(rgba.width):
            r,g,b,a=rgba.getpixel((x,y))
            if a==0:continue
            if a!=255:raise ValueError('Nonbinary source alpha')
            rgb=(r,g,b)
            if rgb not in index:
                if len(colors)==16:raise ValueError('More than 15 visible colors')
                index[rgb]=len(colors);colors.append(rgb)
            out.putpixel((x,y),index[rgb])
    out.putpalette([v for rgb in colors for v in rgb]+[0]*(768-3*len(colors)));out.info['transparency']=0
    if out.convert('RGBA').tobytes()!=rgba.tobytes():raise ValueError('Lossless indexed roundtrip failed')
    for i in range(9):
        if not rgba.crop((16*i,0,16*i+16,32)).getbbox():raise ValueError('Empty animation frame')
    # User revision groups all three poses in each direction; original H&S
    # descriptor animates standing down/up/side, then down walk, up walk,
    # side walk. Keep each native frame's bytes unchanged, reorder only.
    order=(0,3,6,1,2,4,5,7,8)
    native=Image.new('P',out.size);native.putpalette(out.getpalette())
    native.info['transparency']=0
    for k,i in enumerate(order):
        frame=out.crop((i*16,0,(i+1)*16,32));native.paste(frame,(k*16,0))
        assert native.crop((k*16,0,(k+1)*16,32)).tobytes()==frame.tobytes()
    return native
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('output',type=Path);a=p.parse_args();convert(a.sheet).save(a.output,transparency=0,bits=4)
