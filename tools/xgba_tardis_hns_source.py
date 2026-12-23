#!/usr/bin/env python3
"""Apply the authored TARDIS New Bark native event to a pristine pinned H&S source tree.

Only local source-project changes; no ROM distribution, no extracted upstream art.
The capability gate refuses unreviewed/unmounted cartridges rather than guessing
save offsets. Native travel coordinator still needs implementing.
"""
import argparse,json,struct,subprocess
from pathlib import Path

PIN='167aa6d537b109bb229c231ddce4616974c4da71'
LABELS=('Past: Kanto','Past: Hoenn','Future: Kanto','Dimension: Borrius','Dimension: Talrega','Dimension: Kanto')
ROUTE_IDS=(1,2,3,4,5,6)
def native_art(root):
    """Compose locally from actual New Bark tiles; no donor pixels in this source.

    Use the lab's blue glazed door (metatile 0x2cb) as the native base and the actual roof
    shingle texture (0x283) recoloured to the native door palette. New authored
    roof silhouette, sign and lamp are tiny, matching the adjacent building.
    """
    from PIL import Image, ImageDraw
    primary=root/'data/tilesets/primary/johto_general_hns'
    secondary=root/'data/tilesets/secondary/new_bark_town_hns'
    tiles=[Image.open(p/'tiles.png') for p in (primary,secondary)]
    meta=[(p/'metatiles.bin').read_bytes() for p in (primary,secondary)]
    def palette(i):
        p=(primary if i<7 else secondary)/'palettes'/f'{i:02}.pal'
        colors=[tuple(int(v) for v in line.split()) for line in p.read_text().splitlines()[3:]]
        if len(colors)!=16:raise ValueError('Unexpected local palette size')
        return colors
    def render(mid):
        idx=int(mid>=640);m=mid-640*idx
        vals=struct.unpack_from('<8H',meta[idx],m*16);result=Image.new('RGBA',(16,16))
        for j,v in enumerate(vals):
            tid=v&1023;idx=int(tid>=640);tid-=640*idx;src=tiles[idx]
            x,y=tid%16*8,tid//16*8;tile=src.crop((x,y,x+8,y+8));pal=palette(v>>12)
            im=Image.new('RGBA',(8,8));im.putdata([(*pal[k],255 if k or j<4 else 0) for k in tile.getdata()])
            if v&1024:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if v&2048:im=im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            result.alpha_composite(im,((j%2)*8,((j%4)//2)*8))
        return result
    pal=palette(11)[:12]+[palette(8)[i] for i in (9,10,8,6)]
    lookup={c:i for i,c in enumerate(pal[1:],1)}
    img=Image.new('P',(32,32),0);img.putpalette([n for c in pal for n in c]+[0]*720)
    d=ImageDraw.Draw(img)
    # Use the exact existing lab door tile as a native frame/shading reference.
    door=render(0x2cb);src=Image.new('P',(16,16));src.putdata([lookup[c[:3]] for c in door.getdata()]);img.paste(src,(8,15))
    # Match the H&S camera: the rear-to-front roof depth is almost as tall
    # on screen as the foreshortened facade. Keep the footprint and foot anchor.
    d.rectangle((8,15,23,30),fill=2)
    d.rectangle((9,18,22,29),fill=9)
    d.line((9,18,9,28),fill=6)
    d.line((15,18,15,29),fill=2);d.line((22,18,22,29),fill=11)
    for x in (10,17):
        d.rectangle((x,19,x+4,22),fill=2)
        d.rectangle((x+1,20,x+3,21),fill=10)
        d.point((x+1,20),fill=8)
        d.line((x+2,20,x+2,21),fill=6)
        d.rectangle((x,24,x+4,27),fill=11)
        d.rectangle((x+1,25,x+3,26),fill=9)
        d.line((x+1,25,x+3,25),fill=6)
    d.point((16,24),fill=7);d.point((16,23),fill=3)
    d.line((9,28,22,28),fill=6);d.line((9,29,22,29),fill=2)
    # The name board belongs directly underneath the eave, not on the roof.
    d.rectangle((8,15,23,17),fill=2);d.line((9,15,22,15),fill=1)
    for x in (10,12,14,17,19,21):d.point((x,16),fill=10)
    # Deeper visible roof plane, straight native-style rows, a thin shaded
    # right bevel and a horizontal eave. Avoid a front-on triangular gable.
    roof=render(0x283);green=palette(10);remap={green[10]:6,green[7]:9,green[4]:10,green[15]:1}
    mask=Image.new('1',(32,32));md=ImageDraw.Draw(mask)
    md.polygon([(7,13),(9,4),(22,4),(24,13)],fill=1)
    for y in range(4,14):
        for x in range(7,25):
            if mask.getpixel((x,y)):img.putpixel((x,y),remap[roof.getpixel(((x-7)%16,(y-4)%16))[:3]])
    d.line([(7,13),(9,4),(22,4),(24,13)],fill=2,width=1)
    d.line((10,5,21,5),fill=10)
    d.line((22,5,23,12),fill=11)
    d.rectangle((7,13,24,15),fill=2)
    d.line((8,13,23,13),fill=10);d.line((8,14,23,14),fill=6)
    d.rectangle((14,2,17,5),fill=2);d.rectangle((15,2,16,4),fill=8);d.point((15,2),fill=3)
    if img.size!=(32,32) or len(set(img.getdata()))>16:raise ValueError('Object art exceeds native limits')
    img.info['transparency']=0
    return img,pal


def supplied_art(path):
    """Import a local user-authored 32x32 sprite exactly, without bundling it.

    Reject semitransparency or excess colours rather than rescaling, smoothing,
    or quantizing the user's artwork. Native conversion uses the game's 4bpp
    tile and BGR555 palette tools.
    """
    from PIL import Image
    with Image.open(path) as source:
        if source.format != 'PNG' or source.size != (32,32):
            raise ValueError('Supply one native-size 32x32 PNG')
        rgba=source.convert('RGBA')
    palette=[(0,0,0)]
    pixels=[]
    for r,g,b,a in rgba.getdata():
        if a==0:
            pixels.append(0)
            continue
        if a!=255:raise ValueError('Use fully transparent or fully opaque pixels')
        c=(r,g,b)
        if c not in palette:palette.append(c)
        # Index zero is reserved: opaque black must occupy its own palette entry.
        if c==(0,0,0):
            cindex=next((i for i in range(1,len(palette)) if palette[i]==c),None)
            if cindex is None:palette.append(c);cindex=len(palette)-1
            pixels.append(cindex)
        else:pixels.append(palette.index(c))
        if len(palette)>16:raise ValueError('Use at most 15 visible colours plus transparency')
    if not any(pixels) or 0 not in pixels:raise ValueError('Sprite must contain artwork and transparency')
    palette.extend([(0,0,0)]*(16-len(palette)))
    im=Image.new('P',(32,32),0)
    im.putpalette([n for c in palette for n in c]+[0]*720)
    im.putdata(pixels);im.info['transparency']=0
    return im,palette

HANDSHAKE_C='''#include "global.h"
#include "event_data.h"

/* Separate proposed, versioned TARDIS host MMIO lane, not real hardware.
 * Stock emulators and unarmed cores never accept a route. */
#define TARDIS_REG(n) (*(volatile u32 *)(0x04FF8040u + (n)))
#define TARDIS_MAGIC 0x54415244u
void XgbaTardisRequest(void)
{
    u32 target = gSpecialVar_0x8000;
    gSpecialVar_Result = 0;
    if (target < 1 || target > 6 || TARDIS_REG(0) != TARDIS_MAGIC || TARDIS_REG(4) != 1)
        return;
    if (!(TARDIS_REG(8) & (1u << target)))
        return;
    TARDIS_REG(12) = target;
    TARDIS_REG(16) = 1;
    gSpecialVar_Result = TARDIS_REG(20) == 1;
}
'''

def event_script():
    options=', '.join('XgbaTardis_Text_Route'+str(n) for n in ROUTE_IDS)
    s=f'''\n@ Authored XGBA TARDIS native interaction, no home events replaced.
XgbaTardis_Interact::
\tlock
\tmsgbox XgbaTardis_Text_Intro, MSGBOX_DEFAULT
\tclosemessage
\tdynmultichoice 0, 0, FALSE, 6, 0, DYN_MULTICHOICE_CB_NONE, {options}, XgbaTardis_Text_Cancel
'''
    for i,n in enumerate(ROUTE_IDS):s+=f'\tgoto_if_eq VAR_RESULT, {i}, XgbaTardis_Choose{n}\n'
    s+='\trelease\n\tend\n'
    for n in ROUTE_IDS:s+=f'\nXgbaTardis_Choose{n}::\n\tsetvar VAR_0x8000, {n}\n\tgoto XgbaTardis_Confirm\n'
    s+='''
XgbaTardis_Confirm::
\tmsgbox XgbaTardis_Text_Confirm, MSGBOX_YESNO
\tgoto_if_eq VAR_RESULT, NO, XgbaTardis_Exit
\tclosemessage
\tcallnative XgbaTardisRequest
\tgoto_if_eq VAR_RESULT, 0, XgbaTardis_Unavailable
\tmsgbox XgbaTardis_Text_Ready, MSGBOX_DEFAULT
\tgoto XgbaTardis_Exit
XgbaTardis_Unavailable::
\tmsgbox XgbaTardis_Text_Unavailable, MSGBOX_DEFAULT
XgbaTardis_Exit::
\tclosemessage
\trelease
\tend

XgbaTardis_Text_Intro:
\t.string "You found a strange phonebox!\\p"
\t.string "It can travel through space, time,\\n"
\t.string "and even other dimensions!\\p"
\t.string "Where would you like to go?$"
XgbaTardis_Text_Confirm:
\t.string "Travel to this world?$"
XgbaTardis_Text_Unavailable:
\t.string "This destination is not ready.\\n"
\t.string "Your adventure is safe.$"
XgbaTardis_Text_Ready:
\t.string "The phonebox hums...$"
XgbaTardis_Text_Cancel:
\t.string "Cancel$"
'''
    for n,label in zip(ROUTE_IDS,LABELS):s+=f'XgbaTardis_Text_Route{n}:\n\t.string "{label}$"\n'
    return s

def apply(root,sprite=None):
    from PIL import Image
    root=Path(root).resolve()
    if subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()!=PIN:raise ValueError('Wrong H&S source revision')
    if subprocess.check_output(['git','-C',str(root),'status','--porcelain'],text=True).strip():raise ValueError('Use a pristine local H&S source checkout')
    changes={}
    def read(f):return (root/f).read_text()
    def replace(f,old,new):
        v=changes.get(f,read(f));
        if v.count(old)!=1:raise ValueError(f'Unexpected unique anchor: {f}')
        changes[f]=v.replace(old,new)
    map_path='data/maps/NewBarkTown_hns/map.json'; m=json.loads(read(map_path))
    if m['layout']!='LAYOUT_NEW_BARK_TOWN_HNS' or not any(w['x']==20 and w['y']==11 and w['dest_map']=='MAP_NEW_BARK_TOWN_PLAYERS_HOUSE_1F_HNS' for w in m['warp_events']):raise ValueError('House exit changed')
    lay=next(x for x in json.loads(read('data/layouts/layouts.json'))['layouts'] if x['id']==m['layout'])
    cells=struct.unpack('<'+'H'*(lay['width']*lay['height']),(root/lay['blockdata_filepath']).read_bytes())
    for x,y,expected in ((23,11,0x3000),(23,12,0x3008),(24,11,0x3001),(24,12,0x3009)):
        if cells[y*lay['width']+x]!=expected or any((e.get('x'),e.get('y'))==(x,y) for k in ('object_events','warp_events','coord_events','bg_events') for e in m[k]):raise ValueError('Phonebox placement blocked')
    m['object_events'].append(dict(graphics_id='OBJ_EVENT_GFX_XGBA_TARDIS',x=23,y=11,elevation=0,movement_type='MOVEMENT_TYPE_NONE',movement_range_x=0,movement_range_y=0,trainer_type='TRAINER_TYPE_NONE',trainer_sight_or_berry_tree_id='0',script='XgbaTardis_Interact',flag='0'))
    changes[map_path]=json.dumps(m,indent=2)+'\n'
    p='data/maps/NewBarkTown_hns/scripts.inc';changes[p]=read(p)+event_script()
    replace('include/constants/event_objects.h','#define NUM_OBJ_EVENT_GFX                        548','#define OBJ_EVENT_GFX_XGBA_TARDIS               548\n#define NUM_OBJ_EVENT_GFX                        549')
    replace('include/constants/event_objects.h','#define OBJ_EVENT_PAL_TAG_BALL_STRANGE            0x116A','#define OBJ_EVENT_PAL_TAG_BALL_STRANGE            0x116A\n#define OBJ_EVENT_PAL_TAG_XGBA_TARDIS             0x116B')
    p='src/data/object_events/object_event_graphics.h';changes[p]=read(p)+'\nconst u16 gObjectEventPic_XgbaTardis[] = INCBIN_U16("graphics/object_events/pics/misc/xgba_tardis.4bpp");\nconst u16 gObjectEventPal_XgbaTardis[] = INCBIN_U16("graphics/object_events/palettes/xgba_tardis.gbapal");\n'
    replace('src/event_object_movement.c','    {gObjectEventPal_AlolaOak_hns, OBJ_EVENT_PAL_TAG_ALOLA_OAK_HNS},','    {gObjectEventPal_AlolaOak_hns, OBJ_EVENT_PAL_TAG_ALOLA_OAK_HNS},\n    {gObjectEventPal_XgbaTardis, OBJ_EVENT_PAL_TAG_XGBA_TARDIS},')
    p='src/data/object_events/object_event_pic_tables.h';changes[p]=read(p)+'\nstatic const struct SpriteFrameImage sPicTable_XgbaTardis[] = {\n    overworld_frame(gObjectEventPic_XgbaTardis, 4, 4, 0),\n};\n'
    p='src/data/object_events/object_event_graphics_info.h';changes[p]=read(p)+'''\nconst struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaTardis = {
    .tileTag = TAG_NONE, .paletteTag = OBJ_EVENT_PAL_TAG_XGBA_TARDIS,
    .reflectionPaletteTag = OBJ_EVENT_PAL_TAG_NONE, .size = 512,
    .width = 32, .height = 32, .paletteSlot = PALSLOT_NPC_1,
    .shadowSize = SHADOW_SIZE_S, .inanimate = TRUE, .compressed = FALSE,
    .tracks = TRACKS_NONE, .oam = &gObjectEventBaseOam_32x32,
    .subspriteTables = sOamTables_32x32, .anims = sAnimTable_Inanimate,
    .images = sPicTable_XgbaTardis, .affineAnims = gDummySpriteAffineAnimTable,
};\n'''
    p='src/data/object_events/object_event_graphics_info_pointers.h'
    replace(p,'extern const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_GymSign;','extern const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_GymSign;\nextern const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaTardis;')
    replace(p,'    [OBJ_EVENT_GFX_ALOLA_OAK_HNS] =         &gObjectEventGraphicsInfo_AlolaOak_hns,','    [OBJ_EVENT_GFX_ALOLA_OAK_HNS] =         &gObjectEventGraphicsInfo_AlolaOak_hns,\n    [OBJ_EVENT_GFX_XGBA_TARDIS] = &gObjectEventGraphicsInfo_XgbaTardis,')
    changes['src/xgba_tardis.c']=HANDSHAKE_C
    img,pal=native_art(root) if sprite is None else supplied_art(sprite)
    changes['graphics/object_events/palettes/xgba_tardis.pal']='JASC-PAL\n0100\n16\n'+''.join(' '.join(map(str,c))+'\n' for c in pal)
    asset=root/'graphics/object_events/pics/misc/xgba_tardis.png'
    if asset.exists() or (root/'src/xgba_tardis.c').exists():raise ValueError('Unexpected prior TARDIS assets')
    for f,v in changes.items():(root/f).write_text(v)
    img.save(asset,transparency=0)
    return len(changes)+1

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--sprite',type=Path,help='Optional local 32x32 transparent PNG');a=p.parse_args();print('Applied',apply(a.source,a.sprite),'local source paths; no travel armed')


