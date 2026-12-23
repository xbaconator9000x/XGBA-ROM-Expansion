#!/usr/bin/env python3
"""Preserve a user-authored 32x48 transparent TARDIS (including its shadow).
Pad it without resampling into the engine's native 64x64 object frame.
Apply after the original local object installer, before any painted ground-only
shadow installer. No upstream art is included or changed; no automatic shadow.
"""
from pathlib import Path
import argparse,re,json,struct,subprocess
from PIL import Image
PINS={'167aa6d537b109bb229c231ddce4616974c4da71','79dd436920845ebc145577649de624f65298c209','ce6406d8c2eaf46d543c8a2606de0c3cb1951982'}

def tall_art(path):
    with Image.open(path) as src:
        if src.format!='PNG' or src.size!=(32,48):raise ValueError('Use the 32x48 transparent revised TARDIS PNG')
        im=src.convert('RGBA')
    bbox=im.getbbox()
    if not bbox:raise ValueError('No visible sprite')
    # Keep the user's bottom shadow at the native footline; center the original
    # 32-pixel canvas in 64. No resample, no palette quantization.
    ox=16;oy=64-bbox[3]
    palette=[(0,0,0)];out=Image.new('P',(64,64),0)
    mapping={}
    for y in range(48):
        for x in range(32):
            r,g,b,a=im.getpixel((x,y))
            if not a:continue
            if a!=255:raise ValueError('Semi-transparent art unsupported')
            rgb=(r,g,b)
            if rgb not in mapping:
                if len(palette)==16:raise ValueError('More than 15 visible colours')
                mapping[rgb]=len(palette);palette.append(rgb)
            out.putpixel((ox+x,oy+y),mapping[rgb])
    palette.extend([(0,0,0)]*(16-len(palette)))
    out.putpalette([n for c in palette for n in c]+[0]*720);out.info['transparency']=0
    return out,palette,(ox,oy)

def apply(root,source):
    root=Path(root).resolve();pin=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
    if pin not in PINS:raise ValueError('Unreviewed local source')
    if pin.startswith('167aa6d'):
        # Refuse the old ground overlay: caller must use original source ground.
        b=(root/'data/layouts/NewBarkTown_hns/map.bin').read_bytes()
        for x,y,v in [(23,13,0x3000),(24,13,0x3001),(23,14,0x3008),(24,14,0x3009)]:
            if struct.unpack_from('<H',b,(y*30+x)*2)[0]!=v:raise ValueError('Remove the prior dedicated ground shadow in the disposable local checkout before applying the new combined artwork')
    info=root/'src/data/object_events/object_event_graphics_info.h'
    data=info.read_text();m=list(re.finditer(r'const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaTardis = \{[\s\S]*?\n\};',data))
    if len(m)!=1:raise ValueError('Missing reviewed object graphics record')
    old=m[0].group();new=old
    for a,b in [('.size = 512','.size = 2048'),('.width = 32','.width = 64'),('.height = 32','.height = 64'),('gObjectEventBaseOam_32x32','gObjectEventBaseOam_64x64')]:
        if new.count(a)!=1:raise ValueError('Object geometry drift')
        new=new.replace(a,b)
    new2=re.sub(r'(sOamTables_|gObjectEventSpriteOamTables_)32x32',r'\g<1>64x64',new)
    if new2==new:raise ValueError('Object subsprite geometry drift')
    new=new2
    if not pin.startswith('ce6406'):
        new=re.sub(r'\.shadowSize = SHADOW_SIZE_(S|NONE)', '.shadowSize = SHADOW_SIZE_NONE',new)
        if new.count('.shadowSize = SHADOW_SIZE_NONE')!=1:raise ValueError('Shadow setting drift')
    elif new.count('.shadowSize = SHADOW_SIZE_S')!=1:raise ValueError('FireRed jump-shadow setting drift')
    pic=root/'src/data/object_events/object_event_pic_tables.h';text=pic.read_text();a='overworld_frame(gObjectEventPic_XgbaTardis, 4, 4, 0)'
    if text.count(a)!=1:raise ValueError('Native frame geometry drift')
    art,palette,offset=tall_art(source)
    asset=root/'graphics/object_events/pics/misc/xgba_tardis.png'
    if not asset.exists():raise ValueError('Base TARDIS missing')
    pal=root/('graphics/object_events/pics/misc/xgba_tardis.pal' if pin.startswith('ce6406') else 'graphics/object_events/palettes/xgba_tardis.pal')
    # In the reviewed FR source, .gbapal is generated directly from the PNG.
    # Explicit PAL file only needed for H&S/EE source declaration.
    if not pin.startswith('ce6406'):
        if not pal.exists():raise ValueError('Explicit native TARDIS palette missing')
        pal.write_text('JASC-PAL\n0100\n16\n'+''.join(' '.join(map(str,c))+'\n' for c in palette))
    art.save(asset,transparency=0,bits=4)
    info.write_text(data[:m[0].start()]+new+data[m[0].end():])
    pic.write_text(text.replace(a,'overworld_frame(gObjectEventPic_XgbaTardis, 8, 8, 0)'))
    return {'frame':[64,64],'source':[32,48],'offset':offset,'visible_colors':len(set(art.get_flattened_data()))-1,'automatic_shadow_disabled':not pin.startswith('ce6406'),'ground_shadow_not_applied':True}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('sprite',type=Path);a=p.parse_args();print(json.dumps(apply(a.checkout,a.sprite)))
