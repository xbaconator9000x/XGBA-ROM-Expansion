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
# 32x32 native object canvas; 20x28 visible art with a shaded side and roof.
PIXELS=(
    '................................',
    '................................',
    '................................',
    '................................',
    '..............eg................',
    '.............cggc...............',
    '.............cggc...............',
    '..........ccc8888cccc...........',
    '.........cc8888888888cc.........',
    '.......cc888888888888888cc......',
    '......c888888888888888cc9c......',
    '......c999999999999999999c......',
    '......c999999999999999cccc......',
    '......ccccccccccccccccccc.......',
    '........cccccccccccccc9cc.......',
    '........c99999c999999c9cc.......',
    '........cce8c9c9ce8c9c9cc.......',
    '........cc88c9c9c88c9c9cc.......',
    '........cc88c9c9c88c9c9cc.......',
    '........ccccc9c9cccc9c9cc.......',
    '........c99999c999999c9cc.......',
    '........cc99c9c9c99c9c9cc.......',
    '........cc99cgc9c99c9c9cc.......',
    '........cc99c9c9c99c9c9cc.......',
    '........ccccc9c9cccc9c9cc.......',
    '........cc99c9c9c99c9c9cc.......',
    '........cc99c9c9c99c9c9cc.......',
    '........ccccc9c9cccc9cccc.......',
    '........c99999c999999cc9c.......',
    '.......ccccccccccccccc9c........',
    '.......c999999999999999c........',
    '.......cccccccccccccccc.........',
)
PIXEL_INDEX={'.':0,'8':8,'9':9,'c':10,'g':11,'e':14}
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

def apply(root):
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
    for x,y,expected in ((23,13,0x3000),(23,14,0x3008),(22,13,0x3001),(24,13,0x3001)):
        if cells[y*lay['width']+x]!=expected or any((e.get('x'),e.get('y'))==(x,y) for k in ('object_events','warp_events','coord_events','bg_events') for e in m[k]):raise ValueError('Phonebox placement blocked')
    m['object_events'].append(dict(graphics_id='OBJ_EVENT_GFX_XGBA_TARDIS',x=23,y=13,elevation=0,movement_type='MOVEMENT_TYPE_NONE',movement_range_x=0,movement_range_y=0,trainer_type='TRAINER_TYPE_NONE',trainer_sight_or_berry_tree_id='0',script='XgbaTardis_Interact',flag='0'))
    changes[map_path]=json.dumps(m,indent=2)+'\n'
    p='data/maps/NewBarkTown_hns/scripts.inc';changes[p]=read(p)+event_script()
    replace('include/constants/event_objects.h','#define NUM_OBJ_EVENT_GFX                        548','#define OBJ_EVENT_GFX_XGBA_TARDIS               548\n#define NUM_OBJ_EVENT_GFX                        549')
    p='src/data/object_events/object_event_graphics.h';changes[p]=read(p)+'\nconst u16 gObjectEventPic_XgbaTardis[] = INCBIN_U16("graphics/object_events/pics/misc/xgba_tardis.4bpp");\n'
    p='src/data/object_events/object_event_pic_tables.h';changes[p]=read(p)+'\nstatic const struct SpriteFrameImage sPicTable_XgbaTardis[] = {\n    overworld_frame(gObjectEventPic_XgbaTardis, 4, 4, 0),\n};\n'
    p='src/data/object_events/object_event_graphics_info.h';changes[p]=read(p)+'''\nconst struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaTardis = {
    .tileTag = TAG_NONE, .paletteTag = OBJ_EVENT_PAL_TAG_NPC_1,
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
    pal=[int(v) for line in read('graphics/object_events/palettes/npc_1.pal').splitlines()[3:] for v in line.split()]
    assert len(pal)==48 and len(PIXELS)==32 and all(len(row)==32 for row in PIXELS)
    img=Image.new('P',(32,32));img.putpalette(pal+[0]*(768-len(pal)));img.putdata([PIXEL_INDEX[c] for row in PIXELS for c in row]);img.info['transparency']=0
    asset=root/'graphics/object_events/pics/misc/xgba_tardis.png'
    if asset.exists() or (root/'src/xgba_tardis.c').exists():raise ValueError('Unexpected prior TARDIS assets')
    for f,v in changes.items():(root/f).write_text(v)
    img.save(asset,transparency=0)
    return len(changes)+1

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);print('Applied',apply(p.parse_args().source),'local source paths; no travel armed')
