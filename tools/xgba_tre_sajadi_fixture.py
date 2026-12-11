"""Native opt-in Burned Tower encounter overlay. No original game bytes here."""
import json
import re

from xgba_expansion_source_adapter import _one
from xgba_expansion_rocket_fixture import ROCKET_SPRITE_DECLARATIONS

OBJ_TAG = "0x11F4"
SCRIPTS = """
XgbaBurned_Sajadi::
    lock
    faceplayer
    goto_if_defeated TRAINER_XGBA_SAJADI, XgbaSajadiRelease
    msgbox gXgbaSajadiText, MSGBOX_DEFAULT
    callnative XgbaSajadiStartBattle
    goto_if_eq VAR_RESULT, FALSE, XgbaSajadiUnavailable
    waitstate
XgbaSajadiRelease::
    release
    end
XgbaSajadiUnavailable::
    msgbox XgbaSajadiUnavailableText, MSGBOX_DEFAULT
    goto XgbaSajadiRelease
XgbaSajadiUnavailableText:
    .string "The expansion battle is unavailable.$"
"""
ENTRY = """
    [DIFFICULTY_NORMAL][TRAINER_XGBA_SAJADI] =
    {
        .trainerClass = TRAINER_CLASS_XGBA_FIREBREATHER,
        .trainerPic = TRAINER_PIC_KINDLER,
        .trainerName = _("SAJADI"),
        .gender = TRAINER_GENDER_MALE,
        .encounterMusic = TRAINER_ENCOUNTER_MUSIC_HIKER,
        .battleType = TRAINER_BATTLE_TYPE_SINGLES,
        .multiTeamSize = MULTI_TEAM_SIZE_FULL,
        .partySize = 4,
        .party = (const struct TrainerMon[])
        {
            { .species = SPECIES_MAGMAR, .lvl = 72, .iv = 0x3fffffff, .gender = TRAINER_MON_RANDOM_GENDER },
            { .species = SPECIES_MAGCARGO, .lvl = 73, .iv = 0x3fffffff, .gender = TRAINER_MON_RANDOM_GENDER },
            { .species = SPECIES_WEEZING, .lvl = 73, .iv = 0x3fffffff, .gender = TRAINER_MON_RANDOM_GENDER },
            { .species = SPECIES_MAGMAR, .lvl = 74, .iv = 0x3fffffff, .gender = TRAINER_MON_RANDOM_GENDER },
        },
    },
"""


def map_event(text):
    row=json.loads(text)
    trainer=dict(row["object_events"][0],graphics_id="OBJ_EVENT_GFX_XGBA_SAJADI",
                 x=1,y=10,script="XgbaBurned_Sajadi",movement_type="MOVEMENT_TYPE_FACE_RIGHT")
    row["object_events"].append(trainer)
    return json.dumps(row,indent=2)+"\n"


def field_graphics(text, name):
    pattern = ROCKET_SPRITE_DECLARATIONS[name]
    if name=="object_event_graphics.h":
        pattern=r"^EWRAM_DATA ALIGNED\(4\) u16 gObjectEventPic_RocketM\[[^\n]*;\n"
    match,=list(re.finditer(pattern,text,re.M))
    new=match[0].replace("RocketM","XgbaSajadi").replace(
        "OBJ_EVENT_GFX_ROCKET_M","OBJ_EVENT_GFX_XGBA_SAJADI").replace("OBJ_EVENT_PAL_TAG_NPC_WHITE",OBJ_TAG)
    result=text[:match.end()]+new+text[match.end():]
    if name=="object_event_graphics_info_pointers.h":
        result="extern const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaSajadi;\n"+result
    return result


def portrait(text):
    signature="void DecompressTrainerFrontPic(enum TrainerPicID trainerPicId, enum BattlerId battler)"
    anchor="    enum BattlerPosition position = GetBattlerPosition(battler);"
    i=text.index(signature)
    tail=_one(text[i:text.index("\n}",i)],anchor,anchor+"""
    u16 xgbaPalette[16];
    if (trainerPicId==TRAINER_PIC_KINDLER &&
        XgbaSajadiPortrait(gMonSpritesGfxPtr->spritesGfx[position],xgbaPalette))
    {
        LoadSpritePaletteWithTag(xgbaPalette,GetTrainerPicTag(trainerPicId,TRUE));
        return;
    }""","Sajadi's external trainer portrait")
    return text[:i]+"extern bool8 XgbaSajadiPortrait(void *dest,u16 *palette);\n"+tail+text[text.index("\n}",i):]


def environment(text):
    anchor = "enum BattleEnvironments BattleSetup_GetEnvironmentId(void)\n{"
    return _one(text, anchor, """extern bool8 XgbaSajadiUsesIndoorArena(void);

""" + anchor + """
    if ((gBattleTypeFlags & BATTLE_TYPE_TRAINER) && XgbaSajadiUsesIndoorArena())
        return BATTLE_ENVIRONMENT_BUILDING;""", "Keep Burned Tower trainer arena indoors")


def lead(text):
    return _one(text.replace("ScriptGiveMon(SPECIES_TAILLOW, 5, ITEM_NONE);","ScriptGiveMon(SPECIES_RAYQUAZA, 5, ITEM_CHOICE_SPECS);"),"        SetMonMoveSlot(&gPlayerParty[0], MOVE_FLY, 1);",
    """        /* Test-only trained lead. Keep ordinary controls, PP and opponent damage. */
        {
            const u32 exp = gExperienceTables[gSpeciesInfo[SPECIES_RAYQUAZA].growthRate][100];
            SetMonData(&gPlayerParty[0], MON_DATA_EXP, &exp);
            CalculateMonStats(&gPlayerParty[0]);
            SetMonMoveSlot(&gPlayerParty[0], MOVE_PSYCHIC, 0);
        }
        SetMonMoveSlot(&gPlayerParty[0], MOVE_FLY, 1);""","Battle-ready native Fly lead")


def changes(src,camp):
    out={
      src/"data/maps"/camp.name/"map.json":map_event,
      src/"include/constants/opponents.h":lambda s:_one(s,"#define TRAINERS_COUNT_EMERALD     855",
         "#define TRAINER_XGBA_SAJADI         855\n#define TRAINERS_COUNT_EMERALD     856","Isolated native trainer ID"),
      src/"include/constants/event_objects.h":lambda s:_one(s,"    NUM_OBJ_EVENT_GFX",
         "    OBJ_EVENT_GFX_XGBA_SAJADI,\n    NUM_OBJ_EVENT_GFX","Isolated field graphics ID"),
      src/"include/constants/trainers.h":lambda s:_one(s,"    TRAINER_CLASS_COUNT,",
         "    TRAINER_CLASS_XGBA_FIREBREATHER,\n    TRAINER_CLASS_COUNT,","Isolated source class"),
      src/"src/battle_main.c":lambda s:_one(s,'    [TRAINER_CLASS_KINDLER] = { _("KINDLER"), 8 },',
         '    [TRAINER_CLASS_KINDLER] = { _("KINDLER"), 8 },\n    [TRAINER_CLASS_XGBA_FIREBREATHER] = { _("FIREBREATHER"), 8 },',"Retain source class name"),
      src/"src/data.c":lambda s:_one(s,'#include "data/trainers.h"','#include "data/trainers.h"\n'+ENTRY,"Compile private trainer fixture entry"),
      src/"src/battle_gfx_sfx_util.c":portrait,
      src/"src/battle_setup.c":environment,
    }
    for name in ROCKET_SPRITE_DECLARATIONS:
        out[src/"src/data/object_events"/name]=lambda s,n=name:field_graphics(s,n)
    return out
