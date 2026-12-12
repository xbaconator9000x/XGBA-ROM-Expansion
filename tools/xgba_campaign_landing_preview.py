"""Private affine Fly preview made from a donor's authentic static room tiles.

This is a landing preview, not a regional chart. It does not include NPCs,
map animation, dynamic palette changes, text or action markers.
"""
import struct

from PIL import Image

BACKGROUND = (44, 58, 71)


def _rgb15(v):
    return tuple(((v >> n) & 31) * 255 // 31 for n in (0, 5, 10))


def room_image(pages, width, height):
    if len(pages["grid"]) != width * height * 2 or len(pages["layers"]) != 512 * 24:
        raise ValueError("Unexpected packed donor terrain")
    tiles=pages["primary"]+pages["secondary"]
    pal=tuple(_rgb15(v) for v, in struct.iter_unpack("<H",pages["palette"]))
    if len(tiles)!=32768 or len(pal)!=208:
        raise ValueError("Unexpected room graphics size")
    room=Image.new("RGB",(16*width,16*height),BACKGROUND)
    image=room.load()
    for i,(record,) in enumerate(struct.iter_unpack("<H",pages["grid"])):
        left,top=(i%width)*16,(i//width)*16
        refs=struct.unpack_from("<12H",pages["layers"],(record&1023)*24)
        for j,ref in enumerate(refs):
            px,py=left+(j&1)*8,top+((j&2)>>1)*8
            idx,p=(ref&1023)*32,ref>>12
            if p>=13: raise ValueError("Invalid source palette bank")
            for y in range(8):
                for x in range(8):
                    sx,sy=7-x if ref&0x400 else x,7-y if ref&0x800 else y
                    colour=(tiles[idx+4*sy+sx//2]>>(4*(sx%2)))&15
                    if colour:
                        image[px+x,py+y]=pal[p*16+colour]
    return room


def preview_pages(pages,width,height):
    room=room_image(pages,width,height)
    # Whole-tile art dominates a tiny overview; nearest fractional sampling
    # aliases leaves/brick texture into checker noise. Average exact power-of-two
    # pixel blocks, with a small balanced border crop only when necessary.
    w,h=room.size
    factors=(1,2,4,8,16,32)
    factor=next(k for k in factors if min(w,152*k)*10>=w*9 and min(h,104*k)*10>=h*9)
    new_w,new_h=min(w//factor,152),min(h//factor,104)
    crop_w,crop_h=new_w*factor,new_h*factor
    x,y=((w-crop_w)//(2*factor))*factor,((h-crop_h)//(2*factor))*factor
    surface=room.crop((x,y,x+crop_w,y+crop_h))
    picture=Image.new("RGB",(152,104),BACKGROUND)
    picture.paste(surface.resize((new_w,new_h),Image.Resampling.BOX),
                  ((152-new_w)//2,(104-new_h)//2))
    img=picture.quantize(colors=48,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    palette=img.getpalette()
    palette=palette+[0]*max(0,144-len(palette))
    colours=[(palette[i]>>3)|((palette[i+1]>>3)<<5)|((palette[i+2]>>3)<<10) for i in range(0,144,3)]
    gfx=bytearray(64)
    unique={}
    grid=bytearray(64*64)
    for y in range(13):
        for x in range(19):
            tile=bytes(v+112 for v in img.crop((x*8,y*8,x*8+8,y*8+8)).tobytes())
            if tile not in unique:
                if len(unique)==255:
                    raise ValueError("Affine preview exceeds native tile address space")
                unique[tile]=len(unique)+1
                gfx.extend(tile)
            grid[(y+1)*64+x+5]=unique[tile]
    # A fixed bank length keeps the bounded MMIO ABI simple. Highly detailed
    # donor previews must be simplified explicitly rather than overflow VRAM.
    return {"preview_gfx":bytes(gfx).ljust(16384,b"\0"),"preview_grid":bytes(grid),
            "preview_palette":struct.pack("<48H",*colours)}
