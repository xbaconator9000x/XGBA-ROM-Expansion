"""Install The Professor's one-time New Bark introduction on the reviewed H&S source.

Requires the already installed TARDIS and a local user-supplied indexed
144x32 nine-frame overworld sheet. No artwork or ROM included.
"""
import argparse,json,struct,subprocess
from pathlib import Path
from PIL import Image
from xgba_tardis_hns_source import PIN
VAR='VAR_XGBA_PROFESSOR_INTRO'
EVENT_SCRIPT='''
@ The Professor: original one-time phonebox introduction.
XgbaProfessor_Introduce::
\tlockall
\tgetplayerxy VAR_0x8000, VAR_0x8001
\tgoto_if_ne VAR_0x8000, 20, XgbaProfessor_Abort
\tgoto_if_eq VAR_0x8001, 11, XgbaProfessor_Doorstep
\tgoto_if_eq VAR_0x8001, 12, XgbaProfessor_Greet
\tgoto_if_eq VAR_0x8001, 13, XgbaProfessor_Greet
\tgoto XgbaProfessor_Abort
XgbaProfessor_Doorstep::
\tapplymovement OBJ_EVENT_ID_PLAYER, XgbaProfessor_StepOutside
\twaitmovement 0
XgbaProfessor_Greet::
\tapplymovement LOCALID_XGBA_PROFESSOR, Common_Movement_ExclamationMark
\twaitmovement 0
\tmsgbox XgbaProfessor_Text_Greeting, MSGBOX_DEFAULT
\tclosemessage
\tapplymovement LOCALID_XGBA_PROFESSOR, XgbaProfessor_WalkToBox
\twaitmovement 0
\tgetplayerxy VAR_0x8000, VAR_0x8001
\tgoto_if_eq VAR_0x8001, 12, XgbaProfessor_PlayerFromDoor
\tapplymovement OBJ_EVENT_ID_PLAYER, XgbaProfessor_PlayerFromPathMovement
\tgoto XgbaProfessor_Arrived
XgbaProfessor_PlayerFromDoor::
\tapplymovement OBJ_EVENT_ID_PLAYER, XgbaProfessor_PlayerFromDoorMovement
XgbaProfessor_Arrived::
\twaitmovement 0
\tmsgbox XgbaProfessor_Text_Box, MSGBOX_DEFAULT
\tclosemessage
\tmsgbox XgbaProfessor_Text_Research, MSGBOX_DEFAULT
\tclosemessage
\tmsgbox XgbaProfessor_Text_Farewell, MSGBOX_DEFAULT
\tclosemessage
\tsetobjectxyperm LOCALID_XGBA_PROFESSOR, 24, 12
\tsetvar VAR_XGBA_PROFESSOR_INTRO, 1
XgbaProfessor_Exit::
\treleaseall
\tend

XgbaProfessor_Abort::
\tsetvar VAR_XGBA_PROFESSOR_INTRO, 0
\tgoto XgbaProfessor_Exit

XgbaProfessor_CheckArrival::
\tgetplayerxy VAR_0x8000, VAR_0x8001
\tgoto_if_ne VAR_0x8000, 20, XgbaProfessor_ArrivalReturn
\tgoto_if_eq VAR_0x8001, 11, XgbaProfessor_QueueArrival
\tgoto_if_eq VAR_0x8001, 12, XgbaProfessor_QueueArrival
XgbaProfessor_ArrivalReturn::
\treturn
XgbaProfessor_QueueArrival::
\tsetvar VAR_XGBA_PROFESSOR_INTRO, 2
\treturn

XgbaProfessor_Reposition::
\tsetobjectxyperm LOCALID_XGBA_PROFESSOR, 24, 12
\treturn

XgbaProfessor_Talk::
\tlock
\tfaceplayer
\tmsgbox XgbaProfessor_Text_Again, MSGBOX_DEFAULT
\trelease
\tend

XgbaProfessor_StepOutside:
\twalk_down
\tstep_end

XgbaProfessor_WalkToBox:
\twalk_right
\twalk_right
\tface_left
\tstep_end

XgbaProfessor_PlayerFromDoorMovement:
\twalk_right
\twalk_right
\twalk_right
\tface_up
\tstep_end

XgbaProfessor_PlayerFromPathMovement:
\twalk_right
\twalk_right
\twalk_right
\twalk_up
\tface_up
\tstep_end

XgbaProfessor_Text_Greeting:
	.string "Hey!\\p"
	.string "You!\\p"
	.string "Yeah, you! With the face!\\p"
	.string "Boy, am I glad to see you.\\n"
	.string "Just landed a minute ago, actually.\\l"
	.string "\\p"
	.string "Timing's immaculate.\\n"
	.string "Completely intentional.\\p"
	.string "The Name's D. Short for professor.\\p"
	.string "Don't worry about it.\\p"
	.string "C'mere a minute.\\n"
	.string "Got somethin' to show ya.$"

XgbaProfessor_Text_Box:
	.string "Pretty neat, huh? It's a phonebox.\\n"
	.string "Terrible for making phone calls.\\p"
	.string "Outstanding for everything else.\\p"
	.string "I've been poking around the\\n"
	.string "multiverse, and this particular reality\\p"
	.string "has some seriously impressive stuff\\n"
	.string "going on. Creatures that can bend time,\\p"
	.string "space, reality itself. Absolutely\\n"
	.string "bonkers.\\p"
	.string "Problem is, there's a lot of reality to\\n"
	.string "go around, and only one of me. Well,\\p"
	.string "technically… Never mind.\\p"
	.string "So how'd you like to help me out?\\n"
	.string "Wouldn't you like the chance to see the\\p"
	.string "future, the past, or even the fu-past?\\p"
	.string "Don't ask me what that last one's\\n"
	.string "about. We're still workshopping it.$"

XgbaProfessor_Text_Research:
	.string "All you've gotta do is hop in the box,\\n"
	.string "pick somewhere, and go exploring.\\p"
	.string "Catch stuff, meet people, see what\\n"
	.string "makes their world tick. Science!\\p"
	.string "Now, here's where it gets a little weird.\\n"
	.string "When you arrive, everyone will think\\p"
	.string "you're someone who already belongs\\n"
	.string "there.\\p"
	.string "Some lady might call you her kid. She'll\\n"
	.string "have memories of raising you, and\\p"
	.string "everything. That's normal.\\p"
	.string "Well, not NORMAL normal. But normal for\\n"
	.string "what we're doing.\\p"
	.string "You're still you. They just won't know\\n"
	.string "the difference. So don't think too hard\\p"
	.string "about it. Be cool, my guy. Just try to\\n"
	.string "blend in.$"

XgbaProfessor_Text_Farewell:
	.string "Anyway, the box is yours to use\\n"
	.string "whenever you want. Don't press\\p"
	.string "anything marked 'do not press'. Or do.\\n"
	.string "What do I care? I'm not your mother.\\p"
	.string "Probably.$"

XgbaProfessor_Text_Again:
	.string "Hey, traveller! Seen anything that\\n"
	.string "makes you question the fundamental\\p"
	.string "nature of existence? No? Get back out\\n"
	.string "there!$"
'''
def supplied_ow(path):
    im=Image.open(path)
    if im.size!=(144,32) or im.mode!='P' or im.info.get('transparency')!=0:raise ValueError('Need indexed native nine 16x32 frames, transparent index 0')
    used=set(im.get_flattened_data())
    if not used or min(used)!=0 or max(used)>15:raise ValueError('Invalid native 4bpp indices')
    for i in range(9):
        if im.crop((16*i,0,16*(i+1),32)).convert('RGBA').getbbox() is None:raise ValueError('Empty walking frame')
    palette=im.getpalette()[:48]
    if len(palette)!=48:raise ValueError('Expected complete 16-entry palette')
    return im,palette

def apply(root,sprite):
    root=Path(root)
    if subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()!=PIN:raise ValueError('Wrong H&S source pin')
    if subprocess.run(['git','-C',str(root),'grep','-l','VAR_UNUSED_HNS_0x40F7','--',':!include/constants/vars_hns.h'],capture_output=True,text=True).stdout.strip():raise ValueError('Reviewed unused variable now referenced')
    im,palette=supplied_ow(sprite);changes={}
    def read(p):return (root/p).read_text()
    def replace(p,a,b):
        old=changes.get(p,read(p))
        if old.count(a)!=1:raise ValueError('Unexpected source anchor '+p)
        changes[p]=old.replace(a,b)
    mp='data/maps/NewBarkTown_hns/map.json';m=json.loads(read(mp))
    if len(m['object_events'])!=10 or not any(o['graphics_id']=='OBJ_EVENT_GFX_XGBA_TARDIS' and (o['x'],o['y'])==(23,11) for o in m['object_events']):raise ValueError('Install reviewed TARDIS first')
    layout=next(x for x in json.loads(read('data/layouts/layouts.json'))['layouts'] if x['id']==m['layout'])
    w,h=layout['width'],layout['height'];cells=struct.unpack('<'+'H'*(w*h),(root/layout['blockdata_filepath']).read_bytes())
    path_cells={(20,12),(20,13),(21,12),(22,12),(23,12),(24,12),(21,13),(22,13),(23,13)}
    for x,y in path_cells:
        if (cells[y*w+x]>>10)&3 or any((o.get('x'),o.get('y'))==(x,y) for k in ('object_events','bg_events','warp_events','coord_events') for o in m[k]):raise ValueError(f'Intro path blocked at {x},{y}')
    m['object_events'].append({'local_id':'LOCALID_XGBA_PROFESSOR','graphics_id':'OBJ_EVENT_GFX_XGBA_PROFESSOR','x':22,'y':12,'elevation':0,'movement_type':'MOVEMENT_TYPE_FACE_LEFT','movement_range_x':0,'movement_range_y':0,'trainer_type':'TRAINER_TYPE_NONE','trainer_sight_or_berry_tree_id':'0','script':'XgbaProfessor_Talk','flag':'0'})
    for y in (12,13):m['coord_events'].append({'type':'trigger','x':20,'y':y,'elevation':0,'var':VAR,'var_value':'0','script':'XgbaProfessor_Introduce'})
    changes[mp]=json.dumps(m,indent=2)+'\n'
    s='data/maps/NewBarkTown_hns/scripts.inc'
    replace(s,'NewBarkTown_OnTransition::\n','NewBarkTown_OnTransition::\n\tcall_if_eq VAR_XGBA_PROFESSOR_INTRO, 1, XgbaProfessor_Reposition\n\tcall_if_eq VAR_XGBA_PROFESSOR_INTRO, 0, XgbaProfessor_CheckArrival\n')
    replace(s,'\tmap_script_2 VAR_NEWBARK_TOWN_STATE, 6, NewBarkTown_EventScript_ElmCallAfterLeague','\tmap_script_2 VAR_NEWBARK_TOWN_STATE, 6, NewBarkTown_EventScript_ElmCallAfterLeague\n\tmap_script_2 VAR_XGBA_PROFESSOR_INTRO, 2, XgbaProfessor_Introduce')
    changes[s]+=EVENT_SCRIPT
    replace('include/constants/vars_hns.h','#define VAR_UNUSED_HNS_0x40F7                            0x40F7 // Emerald VAR_UNUSED_0x40F7 - no references in any build','#define VAR_XGBA_PROFESSOR_INTRO                        0x40F7 // XGBA one-time introduction')
    replace('include/constants/event_objects.h','#define NUM_OBJ_EVENT_GFX                        549','#define OBJ_EVENT_GFX_XGBA_PROFESSOR             549\n#define NUM_OBJ_EVENT_GFX                        550')
    replace('include/constants/event_objects.h','#define OBJ_EVENT_PAL_TAG_XGBA_TARDIS             0x116B','#define OBJ_EVENT_PAL_TAG_XGBA_TARDIS             0x116B\n#define OBJ_EVENT_PAL_TAG_XGBA_PROFESSOR          0x116C')
    p='src/data/object_events/object_event_graphics.h';changes[p]=read(p)+'\nconst u32 gObjectEventPic_XgbaProfessor[] = INCBIN_U32("graphics/object_events/pics/people/special/xgba_professor.4bpp");\nconst u16 gObjectEventPal_XgbaProfessor[] = INCBIN_U16("graphics/object_events/palettes/xgba_professor.gbapal");\n'
    replace('src/event_object_movement.c','    {gObjectEventPal_XgbaTardis, OBJ_EVENT_PAL_TAG_XGBA_TARDIS},','    {gObjectEventPal_XgbaTardis, OBJ_EVENT_PAL_TAG_XGBA_TARDIS},\n    {gObjectEventPal_XgbaProfessor, OBJ_EVENT_PAL_TAG_XGBA_PROFESSOR},')
    p='src/data/object_events/object_event_pic_tables.h';changes[p]=read(p)+'\nstatic const struct SpriteFrameImage sPicTable_XgbaProfessor[] = {\n'+''.join(f'    overworld_frame(gObjectEventPic_XgbaProfessor, 2, 4, {i}),\n' for i in range(9))+'};\n'
    p='src/data/object_events/object_event_graphics_info.h'
    changes[p]=read(p)+'''
const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaProfessor = {
    .tileTag = TAG_NONE, .paletteTag = OBJ_EVENT_PAL_TAG_XGBA_PROFESSOR,
    .reflectionPaletteTag = OBJ_EVENT_PAL_TAG_NONE, .size = 256,
    .width = 16, .height = 32, .paletteSlot = PALSLOT_NPC_3,
    .shadowSize = SHADOW_SIZE_M, .inanimate = FALSE, .compressed = FALSE,
    .tracks = TRACKS_FOOT, .oam = &gObjectEventBaseOam_16x32,
    .subspriteTables = sOamTables_16x32, .anims = sAnimTable_Standard,
    .images = sPicTable_XgbaProfessor, .affineAnims = gDummySpriteAffineAnimTable,
};
'''
    p='src/data/object_events/object_event_graphics_info_pointers.h'
    replace(p,'extern const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaTardis;','extern const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaTardis;\nextern const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaProfessor;')
    replace(p,'    [OBJ_EVENT_GFX_XGBA_TARDIS] = &gObjectEventGraphicsInfo_XgbaTardis,','    [OBJ_EVENT_GFX_XGBA_TARDIS] = &gObjectEventGraphicsInfo_XgbaTardis,\n    [OBJ_EVENT_GFX_XGBA_PROFESSOR] = &gObjectEventGraphicsInfo_XgbaProfessor,')
    p='spritesheet_rules.mk';a='$(OBJEVENTGFXDIR)/people/special/elm_hns.4bpp: %.4bpp: %.png\n\t$(GFX) $< $@ -mwidth 2 -mheight 4'
    replace(p,a,a+'\n\n$(OBJEVENTGFXDIR)/people/special/xgba_professor.4bpp: %.4bpp: %.png\n\t$(GFX) $< $@ -mwidth 2 -mheight 4')
    changes['graphics/object_events/palettes/xgba_professor.pal']='JASC-PAL\n0100\n16\n'+''.join(' '.join(map(str,palette[i:i+3]))+'\n' for i in range(0,48,3))
    for p,d in changes.items():(root/p).write_text(d)
    im.save(root/'graphics/object_events/pics/people/special/xgba_professor.png',bits=4,transparency=0)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('sprite',type=Path);a=p.parse_args();apply(a.root,a.sprite)
