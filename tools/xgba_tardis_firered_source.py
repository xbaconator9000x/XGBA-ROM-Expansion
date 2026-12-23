#!/usr/bin/env python3
"""Add a native pallet-town return TARDIS to an exact local FR source tree.

Original art remains user-supplied; only authored integration source is stored.
Home Johto is request 7, armed only by the authenticated host coordinator.
This installer does not alter ROM headers, story flags or save files.
"""
import argparse,hashlib,json,struct,subprocess
from pathlib import Path
from xgba_tardis_hns_source import supplied_art
PIN='ce6406d8c2eaf46d543c8a2606de0c3cb1951982'
C_SOURCE='''#include "global.h"
#include "event_data.h"
#define XGBA_REG(n) (*(volatile u32 *)(0x04ff8040u + (n)))
void XgbaTardisReturnRequest(void)
{
    gSpecialVar_Result = 0;
    if (XGBA_REG(0) != 0x54415244u || XGBA_REG(4) != 1 || !(XGBA_REG(8) & (1u << 7)))
        return;
    XGBA_REG(12) = 7;
    XGBA_REG(16) = 1;
    gSpecialVar_Result = XGBA_REG(20) == 1;
}
'''
SCRIPT='''
@ Authored XGBA return request, not an existing storyline event.
PalletTown_EventScript_XgbaTardis::
\tlock
\tmsgbox XgbaTardis_ReturnPrompt, MSGBOX_YESNO
\tgoto_if_eq VAR_RESULT, NO, XgbaTardis_ReturnExit
\tclosemessage
\tcallnative XgbaTardisReturnRequest
\tgoto_if_eq VAR_RESULT, 0, XgbaTardis_ReturnUnavailable
\tmsgbox XgbaTardis_ReturnReady, MSGBOX_DEFAULT
\tgoto XgbaTardis_ReturnExit
XgbaTardis_ReturnUnavailable::
\tmsgbox XgbaTardis_ReturnNotReady, MSGBOX_DEFAULT
XgbaTardis_ReturnExit::
\tclosemessage
\trelease
\tend
XgbaTardis_ReturnPrompt:
\t.string "The phonebox hums...\\p"
\t.string "Return to New Bark Town?$"
XgbaTardis_ReturnNotReady:
\t.string "Johto is not ready.\\n"
\t.string "Your adventure is safe.$"
XgbaTardis_ReturnReady:
\t.string "Home we go!$"
'''

def apply(root,sprite):
    root=Path(root).resolve();sprite=Path(sprite)
    if subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()!=PIN or subprocess.check_output(['git','-C',str(root),'status','--porcelain'],text=True).strip():raise ValueError('Use pristine exact FireRed source pin')
    art,_=supplied_art(sprite)
    changes={}
    def read(f):return (root/f).read_text()
    def replace(f,a,b):
        old=changes.get(f,read(f))
        if old.count(a)!=1:raise ValueError('Unexpected source anchor '+f)
        changes[f]=old.replace(a,b)
    mpath='data/maps/PalletTown/map.json';m=json.loads(read(mpath));layout=next(x for x in json.loads(read('data/layouts/layouts.json'))['layouts'] if x.get('id')==m['layout']);w,h=layout['width'],layout['height'];cells=struct.unpack('<'+'H'*(w*h),(root/layout['blockdata_filepath']).read_bytes());x,y=20,13
    if (w,h)!=(24,20) or any(cells[cy*w+cx]!=expected for cx,cy,expected in [(x,y,0x32ae),(20,14,0x328c),(20,15,0x3296),(21,13,0x3297)]):raise ValueError('Pallet Town ground differs')
    if any((o.get('x'),o.get('y')) in {(20,13),(20,14),(20,15)} for k in ('object_events','bg_events','warp_events','coord_events') for o in m[k]):raise ValueError('Return object would overwrite a native event')
    if len(m['object_events'])!=3:raise ValueError('Unexpected Pallet object layout')
    m['object_events'].append({'local_id':'LOCALID_PALLET_XGBA_TARDIS','type':'object','graphics_id':'OBJ_EVENT_GFX_XGBA_TARDIS','x':x,'y':y,'elevation':3,'movement_type':'MOVEMENT_TYPE_FACE_DOWN','movement_range_x':0,'movement_range_y':0,'trainer_type':'TRAINER_TYPE_NONE','trainer_sight_or_berry_tree_id':'0','script':'PalletTown_EventScript_XgbaTardis','flag':'0'})
    changes[mpath]=json.dumps(m,indent=2)+'\n';sp='data/maps/PalletTown/scripts.inc';changes[sp]=read(sp)+SCRIPT
    replace('include/constants/event_objects.h','#define NUM_OBJ_EVENT_GFX     152','#define OBJ_EVENT_GFX_XGBA_TARDIS 152\n#define NUM_OBJ_EVENT_GFX     153')
    ptr='src/data/object_events/object_event_graphics_info_pointers.h';replace(ptr,'const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_SSAnne;','const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_SSAnne;\nconst struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaTardis;');replace(ptr,'[OBJ_EVENT_GFX_SS_ANNE]                  = &gObjectEventGraphicsInfo_SSAnne,','[OBJ_EVENT_GFX_SS_ANNE]                  = &gObjectEventGraphicsInfo_SSAnne,\n    [OBJ_EVENT_GFX_XGBA_TARDIS]             = &gObjectEventGraphicsInfo_XgbaTardis,')
    g='src/data/object_events/object_event_graphics.h';changes[g]=read(g)+'\nconst u16 gObjectEventPic_XgbaTardis[] = INCBIN_U16("graphics/object_events/pics/misc/xgba_tardis.4bpp");\nconst u16 gObjectEventPal_XgbaTardis[] = INCBIN_U16("graphics/object_events/pics/misc/xgba_tardis.gbapal");\n'
    pic='src/data/object_events/object_event_pic_tables.h';changes[pic]=read(pic)+'\nstatic const struct SpriteFrameImage sPicTable_XgbaTardis[] = {\n    overworld_frame(gObjectEventPic_XgbaTardis, 4, 4, 0),\n};\n'
    info='src/data/object_events/object_event_graphics_info.h';changes[info]=read(info)+'''\nconst struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaTardis = {
    .tileTag = TAG_NONE,
    .paletteTag = OBJ_EVENT_PAL_TAG_XGBA_TARDIS,
    .reflectionPaletteTag = OBJ_EVENT_PAL_TAG_NONE,
    .size = 512, .width = 32, .height = 32,
    .paletteSlot = PALSLOT_NPC_SPECIAL, .shadowSize = SHADOW_SIZE_S,
    .inanimate = TRUE, .disableReflectionPaletteLoad = TRUE,
    .tracks = TRACKS_NONE,
    .oam = &gObjectEventBaseOam_32x32,
    .subspriteTables = gObjectEventSpriteOamTables_32x32,
    .anims = sAnimTable_Inanimate, .images = sPicTable_XgbaTardis,
    .affineAnims = gDummySpriteAffineAnimTable,
};\n'''
    move='src/event_object_movement.c';replace(move,'#define OBJ_EVENT_PAL_TAG_NONE                        0x11FF','#define OBJ_EVENT_PAL_TAG_XGBA_TARDIS                 0x111C\n#define OBJ_EVENT_PAL_TAG_NONE                        0x11FF');replace(move,'{gObjectEventPal_Seagallop,               OBJ_EVENT_PAL_TAG_SEAGALLOP},','{gObjectEventPal_Seagallop,               OBJ_EVENT_PAL_TAG_SEAGALLOP},\n    {gObjectEventPal_XgbaTardis,              OBJ_EVENT_PAL_TAG_XGBA_TARDIS},')
    changes['src/xgba_tardis_return.c']=C_SOURCE
    for f,v in changes.items():(root/f).write_text(v)
    out=root/'graphics/object_events/pics/misc/xgba_tardis.png';art.save(out)
    print('Applied reviewed Pallet return object and route 7 handshake; palette and maps must be native-tested.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--sprite',type=Path,required=True);a=p.parse_args();apply(a.source,a.sprite)

