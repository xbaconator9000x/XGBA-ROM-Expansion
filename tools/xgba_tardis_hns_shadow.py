#!/usr/bin/env python3
"""Native New Bark ground shadow for the TARDIS, derived from actual mailbox.

Source-only map/tileset operation. Does not edit the approved object PNG or
change its palette. Four new metatiles use existing palette 2 index 5; the
shadow sits on covered ground below actors, not floating on the object.
"""
from pathlib import Path
import argparse,hashlib,json,struct,subprocess,re
from PIL import Image
from xgba_tardis_hns_source import PIN
PRIMARY='data/tilesets/primary/johto_general_hns';SECONDARY='data/tilesets/secondary/new_bark_town_hns';MAP='data/layouts/NewBarkTown_hns/map.bin';MAPJSON='data/maps/NewBarkTown_hns/map.json'
BASE=640;SHADOW_PAL=2;GRAY_IDX=5;ORIGINAL_MIDS=144;ORIGINAL_TILES=384;LAYER_COVERED=0x1000
# Existing mailbox native shadow: flat neutral grey, mostly below base,
# one-pixel stepped taper. TARDIS is slightly wider; mostly under its base,
# with a discreet two-pixel bias right and two rows on the ground below.
RUNS={12:(2,15),13:(1,16),14:(0,17),15:(1,17),16:(2,16),17:(3,14)}

def without_automatic_shadow(source):
    """Disable only the TARDIS's blended OBJ shadow, now painted in the ground."""
    pattern=r'(const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaTardis = \{[\s\S]*?\n\};)'
    matches=list(re.finditer(pattern,source))
    if len(matches)!=1:
        raise ValueError('Reviewed TARDIS graphics record missing or ambiguous')
    record=matches[0].group(1)
    old='.shadowSize = SHADOW_SIZE_S, .inanimate = TRUE'
    new='.shadowSize = SHADOW_SIZE_NONE, .inanimate = TRUE'
    if record.count(old)!=1:
        raise ValueError('Reviewed automatic TARDIS shadow setting changed')
    return source[:matches[0].start()]+record.replace(old,new,1)+source[matches[0].end():]

def apply(root):
    root=Path(root).resolve()
    if subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()!=PIN:raise ValueError('Wrong H&S source pin')
    m=json.loads((root/MAPJSON).read_text());objs=[o for o in m['object_events'] if o['graphics_id']=='OBJ_EVENT_GFX_XGBA_TARDIS']
    if len(objs)!=1 or (objs[0]['x'],objs[0]['y'])!=(23,13):raise ValueError('Apply the reviewed TARDIS object first, at (23,13)')
    graphics=root/'src/data/object_events/object_event_graphics_info.h'
    shadowless_graphics=without_automatic_shadow(graphics.read_text())
    p=root/PRIMARY;s=root/SECONDARY;mp=root/MAP
    srcmap=mp.read_bytes();cells=list(x for x, in struct.iter_unpack('<H',srcmap));
    if len(cells)!=30*39:raise ValueError('New Bark geometry drift')
    expect={(23,13):0x3000,(24,13):0x3001,(23,14):0x3008,(24,14):0x3009}
    for (x,y),v in expect.items():
        if cells[y*30+x]!=v:raise ValueError('Ground tile has changed or already has a shadow')
    mprimary=(p/'metatiles.bin').read_bytes();msecondary=(s/'metatiles.bin').read_bytes();attrs=(s/'metatile_attributes.bin').read_bytes();pa=(p/'metatile_attributes.bin').read_bytes()
    if len(mprimary)!=640*16 or len(msecondary)!=ORIGINAL_MIDS*16 or len(attrs)!=ORIGINAL_MIDS*2:raise ValueError('Tileset allocation drift')
    mob=struct.unpack_from('<8H',mprimary,0x169*16)
    if mob[4:]!=(0x2160,0x2161,0x2170,0x2171):raise ValueError('Mailbox reference drift')
    palette=(p/'palettes/02.pal').read_text().splitlines()[3:];rgb=tuple(map(int,palette[GRAY_IDX].split()))
    if tuple(x>>3 for x in rgb)!=(15,15,16):raise ValueError('Expected native mailbox gray RGB555 15,15,16')
    # Same secondary tileset is also used on Routes 27 and 29. Confirm that
    # they do not refer to newly allocated metatiles or different primaries.
    layouts=json.loads((root/'data/layouts/layouts.json').read_text())['layouts']
    peers=[q for q in layouts if q.get('secondary_tileset')=='gTileset_NewBarkTown_Hns']
    if {q['name'] for q in peers}!={'NewBarkTown_hns_Layout','Route27_hns_Layout','Route29_hns_Layout'}:raise ValueError('Secondary tileset peer set changed')
    for peer in peers:
        if peer['primary_tileset']!='gTileset_Johto_General_Hns' or any((v&1023)>=BASE+ORIGINAL_MIDS for v, in struct.iter_unpack('<H',(root/peer['blockdata_filepath']).read_bytes())):raise ValueError('Existing layout references new allocation')
    used={word&1023 for word, in struct.iter_unpack('<H',mprimary+msecondary)}
    img=Image.open(s/'tiles.png');img.load()
    if img.mode!='P' or img.size!=(128,192):raise ValueError('Expected indexed 384-tile sheet')
    def tile_xy(n):j=n-BASE;return (j%16*8,j//16*8)
    blank=[]
    for n in range(BASE+240,BASE+ORIGINAL_TILES):
        x,y=tile_xy(n)
        if n not in used and not any(img.crop((x,y,x+8,y+8)).getdata()):blank.append(n)
    scratch=img.copy();added={};newmetas=[];newattrs=[]
    # Gray pixels are indexed existing palette values. Empty overlay slots
    # reuse the original transparent tile 0; deduplicate identical masks.
    for (mx,my),orig in expect.items():
        base=orig&1023;lower=struct.unpack_from('<8H',mprimary,base*16)
        if any(lower[4:]) or struct.unpack_from('<H',pa,base*2)[0]!=0:raise ValueError('Original native grass behavior/layers changed')
        overlay=[]
        for j in range(4):
            mask=[]
            for yy in range(8):
                for xx in range(8):
                    gx=(mx-23)*16+(j%2)*8+xx;gy=(my-13)*16+(j//2)*8+yy;lohi=RUNS.get(gy)
                    mask.append(GRAY_IDX if lohi and lohi[0]<=gx<=lohi[1] else 0)
            key=tuple(mask)
            if not any(key):overlay.append(0);continue
            if key not in added:
                if not blank:raise ValueError('No safe unused native graphics tile')
                n=blank.pop(0);added[key]=n;tx,ty=tile_xy(n)
                for i,idx in enumerate(key):scratch.putpixel((tx+i%8,ty+i//8),idx)
            overlay.append((SHADOW_PAL<<12)|added[key])
        new_id=BASE+ORIGINAL_MIDS+len(newmetas);cells[my*30+mx]=(orig&~1023)|new_id
        newmetas.append(struct.pack('<8H',*lower[:4],*overlay));newattrs.append(struct.pack('<H',LAYER_COVERED))
    newmap=struct.pack('<'+'H'*len(cells),*cells)
    scratch.save(s/'tiles.png');(s/'metatiles.bin').write_bytes(msecondary+b''.join(newmetas));(s/'metatile_attributes.bin').write_bytes(attrs+b''.join(newattrs));mp.write_bytes(newmap);graphics.write_text(shadowless_graphics)
    return {'mailbox_gray_rgb555':(15,15,16),'palette':2,'index':5,'new_metatiles':len(newmetas),'new_tiles':list(added.values()),'collision_unchanged':True,'object_png_unchanged':True,'peer_maps_unchanged':True,'automatic_tardis_shadow_disabled':True}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);a=p.parse_args();print(json.dumps(apply(a.source)))
