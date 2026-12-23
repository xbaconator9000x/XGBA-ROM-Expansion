#!/usr/bin/env python3
"""Add the reviewed TARDIS return object to pristine Emerald Expansion source.
The same guest-authenticated route 7 is used; no story or save flags are modified.
The user supplies the approved local sprite. No original ROM/art is distributed.
"""
import argparse,json,struct,subprocess
from pathlib import Path
from xgba_tardis_hns_source import supplied_art
from xgba_tardis_firered_source import C_SOURCE,SCRIPT
PIN='79dd436920845ebc145577649de624f65298c209'

def apply(root,sprite):
    root=Path(root).resolve()
    if subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()!=PIN or subprocess.check_output(['git','-C',str(root),'status','--porcelain'],text=True).strip():raise ValueError('Use pristine exact Emerald Expansion source pin')
    art,pal=supplied_art(Path(sprite));changes={}
    def read(f):return (root/f).read_text()
    def replace(f,a,b):
        old=changes.get(f,read(f))
        if old.count(a)!=1:raise ValueError('Unexpected source anchor '+f)
        changes[f]=old.replace(a,b)
    mpath='data/maps/LittlerootTown/map.json';m=json.loads(read(mpath))
    layout=next(x for x in json.loads(read('data/layouts/layouts.json'))['layouts'] if x.get('id')==m['layout'])
    w,h=layout['width'],layout['height'];cells=struct.unpack('<'+'H'*(w*h),(root/layout['blockdata_filepath']).read_bytes());x,y=2,16
    if (w,h)!=(20,20) or any(cells[cy*w+cx]!=0x3001 for cx,cy in [(x,y),(2,17),(2,18),(1,16)]):raise ValueError('Littleroot Town ground differs')
    if any((o.get('x'),o.get('y')) in {(2,16),(2,17),(2,18),(1,16)} for k in ('object_events','bg_events','warp_events','coord_events') for o in m[k]):raise ValueError('Return object would overwrite a native event')
    if len(m['object_events'])!=8:raise ValueError('Unexpected Littleroot object layout')
    m['object_events'].append({'local_id':'LOCALID_LITTLEROOT_XGBA_TARDIS','graphics_id':'OBJ_EVENT_GFX_XGBA_TARDIS','x':x,'y':y,'elevation':3,'movement_type':'MOVEMENT_TYPE_FACE_DOWN','movement_range_x':0,'movement_range_y':0,'trainer_type':'TRAINER_TYPE_NONE','trainer_sight_or_berry_tree_id':'0','script':'LittlerootTown_EventScript_XgbaTardis','flag':'0'})
    changes[mpath]=json.dumps(m,indent=2)+'\n';sp='data/maps/LittlerootTown/scripts.inc';changes[sp]=read(sp)+SCRIPT.replace('PalletTown','LittlerootTown')
    con='include/constants/event_objects.h'
    replace(con,'    NUM_OBJ_EVENT_GFX,','    OBJ_EVENT_GFX_XGBA_TARDIS,\n    NUM_OBJ_EVENT_GFX,')
    replace(con,'#define OBJ_EVENT_PAL_TAG_NONE                    0x11FF','#define OBJ_EVENT_PAL_TAG_XGBA_TARDIS             0x116B\n#define OBJ_EVENT_PAL_TAG_NONE                    0x11FF')
    ptr='src/data/object_events/object_event_graphics_info_pointers.h'
    replace(ptr,'extern const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_GymSign;','extern const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_GymSign;\nextern const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaTardis;')
    replace(ptr,'    [OBJ_EVENT_GFX_BRENDAN_NORMAL] =           &gObjectEventGraphicsInfo_BrendanNormal,','    [OBJ_EVENT_GFX_BRENDAN_NORMAL] =           &gObjectEventGraphicsInfo_BrendanNormal,\n    [OBJ_EVENT_GFX_XGBA_TARDIS]               = &gObjectEventGraphicsInfo_XgbaTardis,')
    g='src/data/object_events/object_event_graphics.h';changes[g]=read(g)+'\nconst u32 gObjectEventPic_XgbaTardis[] = INCGFX_U32("graphics/object_events/pics/misc/xgba_tardis.png", ".4bpp");\nconst u16 gObjectEventPal_XgbaTardis[] = INCGFX_U16("graphics/object_events/palettes/xgba_tardis.pal", ".gbapal");\n'
    pic='src/data/object_events/object_event_pic_tables.h';changes[pic]=read(pic)+'\nstatic const struct SpriteFrameImage sPicTable_XgbaTardis[] = {\n    overworld_frame(gObjectEventPic_XgbaTardis, 4, 4, 0),\n};\n'
    info='src/data/object_events/object_event_graphics_info.h';changes[info]=read(info)+'''
const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaTardis = {
    .tileTag = TAG_NONE, .paletteTag = OBJ_EVENT_PAL_TAG_XGBA_TARDIS,
    .reflectionPaletteTag = OBJ_EVENT_PAL_TAG_NONE, .size = 512,
    .width = 32, .height = 32, .paletteSlot = PALSLOT_NPC_1,
    .shadowSize = SHADOW_SIZE_S, .inanimate = TRUE, .compressed = FALSE,
    .tracks = TRACKS_NONE, .oam = &gObjectEventBaseOam_32x32,
    .subspriteTables = sOamTables_32x32, .anims = sAnimTable_Inanimate,
    .images = sPicTable_XgbaTardis, .affineAnims = gDummySpriteAffineAnimTable,
};
'''
    replace('src/event_object_movement.c','    {gObjectEventPal_Truck,                 OBJ_EVENT_PAL_TAG_TRUCK},','    {gObjectEventPal_Truck,                 OBJ_EVENT_PAL_TAG_TRUCK},\n    {gObjectEventPal_XgbaTardis,             OBJ_EVENT_PAL_TAG_XGBA_TARDIS},')
    changes['src/xgba_tardis_return.c']=C_SOURCE
    changes['graphics/object_events/palettes/xgba_tardis.pal']='JASC-PAL\n0100\n16\n'+''.join(' '.join(map(str,c))+'\n' for c in pal)
    for f,v in changes.items():(root/f).write_text(v)
    out=root/'graphics/object_events/pics/misc/xgba_tardis.png';out.parent.mkdir(parents=True,exist_ok=True);art.save(out)
    print('Applied reviewed Littleroot return object and route 7 handshake; native rendering and route must be tested.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--sprite',type=Path,required=True);a=p.parse_args();apply(a.source,a.sprite)

