"""Native opt-in Burned Tower encounter overlay. No original game bytes here."""
import json
import re

from xgba_expansion_source_adapter import _one
from xgba_expansion_rocket_fixture import ROCKET_SPRITE_DECLARATIONS

OBJ_TAG = "0x11F4"
OBJ_TAG_2 = "0x11F5"
SCRIPTS = """
XgbaImportedTrainerTalk::
    lock
    faceplayer
    callnative XgbaImportedTrainerCheck
    goto_if_eq VAR_RESULT, FALSE, XgbaImportedTrainerRelease
    callnative XgbaImportedTrainerPrepare
    goto_if_eq VAR_RESULT, FALSE, XgbaImportedTrainerUnavailable
    msgbox gXgbaImportedTrainerText, MSGBOX_DEFAULT
    callnative XgbaImportedTrainerStart
    goto_if_eq VAR_RESULT, FALSE, XgbaImportedTrainerUnavailable
    waitstate
XgbaImportedTrainerRelease::
    release
    end
XgbaImportedTrainerUnavailable::
    msgbox XgbaImportedTrainerUnavailableText, MSGBOX_DEFAULT
    goto XgbaImportedTrainerRelease
XgbaImportedTrainerUnavailableText:
    .string "The expansion battle is unavailable.$"
"""

# World slot and native trainer slot are assigned by the fixture. The source
# trainer number is provenance, not the engine index or the persistent flag.
TRAINERS = (
    dict(world=1, local=2, engine="TRAINER_XGBA_SAJADI", pic="TRAINER_PIC_KINDLER",
         prefix="tre.burned.sajadi", indoor=True, source=751),
)


BRYAN = dict(world=4, local=1, engine="TRAINER_XGBA_BRYAN", pic="TRAINER_PIC_BIRD_KEEPER",
             prefix="hns.route35.bryan", indoor=False, source=31)


KIM = dict(world=4, local=2, slot=1, engine="TRAINER_XGBA_KIM", pic="TRAINER_PIC_PICNICKER",
           prefix="hns.route35.kim", indoor=False, source=321)


def runtime_rows(rows, field_slots=1):
    if not 1 <= field_slots <= 2:
        raise ValueError("Unsupported count of field art slots")
    if len({(r["world"], r["local"]) for r in rows}) != len(rows):
        raise ValueError("Duplicate local object in the same import room")
    external = [r for r in rows if not r.get("stock_field")]
    if len({(r["world"], r.get("slot", 0)) for r in external}) != len(external):
        raise ValueError("Duplicate field art slot in the same import room")
    if any(len({r[k] for r in rows})!=len(rows) for k in ("engine","prefix")):
        raise ValueError("Imported trainers must use distinct native flags and namespaces")
    for r in rows:
        if not 0<r["world"]<=255 or not 0<r["local"]<=255 or not 0<r["source"]<=65535:
            raise ValueError("Out-of-range imported trainer identity")
        if not r.get("stock_field") and not 0 <= r.get("slot", 0) < field_slots:
            raise ValueError("Unallocated field art slot")
        if not re.fullmatch(r"[a-z0-9]+(?:\.[a-z0-9]+)+",r["prefix"]):
            raise ValueError("Invalid imported trainer resource namespace")
    def row(r):
        prefix = r["prefix"]
        field = "NULL" if r.get("stock_field") else f'"{prefix}.field.00"'
        return (f'    {{ {r["world"]}, {r["local"]}, {r.get("slot", 0)}, {r["engine"]}, {r["pic"]}, '
                f'{int(r["indoor"])}, {r["source"]}, {field}, '
                f'"{prefix}.text.00", "{prefix}.portrait.00" }},\n')
    return "".join(map(row, rows))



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

BRYAN_ENTRY = """
    [DIFFICULTY_NORMAL][TRAINER_XGBA_BRYAN] =
    {
        .trainerClass = TRAINER_CLASS_BIRD_KEEPER,
        .trainerPic = TRAINER_PIC_BIRD_KEEPER,
        .trainerName = _("BRYAN"),
        .gender = TRAINER_GENDER_MALE,
        .battleType = TRAINER_BATTLE_TYPE_SINGLES,
        .multiTeamSize = MULTI_TEAM_SIZE_FULL,
        .partySize = 3,
        .party = (const struct TrainerMon[])
        {
            { .species = SPECIES_MURKROW, .lvl = 23, .iv = 0x3fffffff, .gender = TRAINER_MON_RANDOM_GENDER },
            { .species = SPECIES_PIDGEY, .lvl = 16, .iv = 0x3fffffff, .gender = TRAINER_MON_RANDOM_GENDER },
            { .species = SPECIES_PIDGEOTTO, .lvl = 18, .iv = 0x3fffffff, .gender = TRAINER_MON_RANDOM_GENDER },
        },
    },
"""


KIM_ENTRY = """
    [DIFFICULTY_NORMAL][TRAINER_XGBA_KIM] =
    {
        .trainerClass = TRAINER_CLASS_PICNICKER,
        .trainerPic = TRAINER_PIC_PICNICKER,
        .trainerName = _("KIM"),
        .gender = TRAINER_GENDER_FEMALE,
        .battleType = TRAINER_BATTLE_TYPE_SINGLES,
        .multiTeamSize = MULTI_TEAM_SIZE_FULL,
        .partySize = 1,
        .party = (const struct TrainerMon[])
        {
            { .species = SPECIES_TENTACRUEL, .lvl = 57, .iv = 0x3fffffff, .gender = TRAINER_MON_RANDOM_GENDER },
        },
    },
"""

def map_event(text):
    row=json.loads(text)
    trainer=dict(row["object_events"][0],graphics_id="OBJ_EVENT_GFX_XGBA_SAJADI",
                 x=1,y=10,script="XgbaImportedTrainerTalk",movement_type="MOVEMENT_TYPE_FACE_RIGHT")
    row["object_events"].append(trainer)
    return json.dumps(row,indent=2)+"\n"


def field_graphics(text, name, second=False):
    pattern = ROCKET_SPRITE_DECLARATIONS[name]
    if name=="object_event_graphics.h":
        pattern=r"^EWRAM_DATA ALIGNED\(4\) u16 gObjectEventPic_RocketM\[[^\n]*;\n"
    match,=list(re.finditer(pattern,text,re.M))
    new=match[0].replace("RocketM","XgbaImportedTrainer").replace(
        "OBJ_EVENT_GFX_ROCKET_M","OBJ_EVENT_GFX_XGBA_SAJADI").replace("OBJ_EVENT_PAL_TAG_NPC_WHITE",OBJ_TAG)
    if second:
        new+=new.replace("XgbaImportedTrainer","XgbaImportedTrainer2").replace(
            "OBJ_EVENT_GFX_XGBA_SAJADI","OBJ_EVENT_GFX_XGBA_KIM").replace(OBJ_TAG,OBJ_TAG_2)
    result=text[:match.end()]+new+text[match.end():]
    if name=="object_event_graphics_info_pointers.h":
        result="extern const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaImportedTrainer;\n"+result
        if second:
            result="extern const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaImportedTrainer2;\n"+result
    return result


def portrait(text):
    signature="void DecompressTrainerFrontPic(enum TrainerPicID trainerPicId, enum BattlerId battler)"
    anchor="    enum BattlerPosition position = GetBattlerPosition(battler);"
    i=text.index(signature)
    tail=_one(text[i:text.index("\n}",i)],anchor,anchor+"""
    u16 xgbaPalette[16];
    if ((gBattleTypeFlags & BATTLE_TYPE_TRAINER) &&
        XgbaImportedTrainerPortrait(trainerPicId,gMonSpritesGfxPtr->spritesGfx[position],xgbaPalette))
    {
        LoadSpritePaletteWithTag(xgbaPalette,GetTrainerPicTag(trainerPicId,TRUE));
        return;
    }""","Sajadi's external trainer portrait")
    return text[:i]+"extern bool8 XgbaImportedTrainerPortrait(enum TrainerPicID trainerPicId,void *dest,u16 *palette);\n"+tail+text[text.index("\n}",i):]


def environment(text):
    anchor = "enum BattleEnvironments BattleSetup_GetEnvironmentId(void)\n{"
    return _one(text, anchor, """extern bool8 XgbaImportedTrainerUsesIndoorArena(void);

""" + anchor + """
    if ((gBattleTypeFlags & BATTLE_TYPE_TRAINER) && XgbaImportedTrainerUsesIndoorArena())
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


MIXED_KIM_ENTRY = (
    KIM_ENTRY[:KIM_ENTRY.index("        .party =")]
    + """        .party = &gXgbaMixedKimParty,
    },
""")

def mixed_move_observer(text):
    anchor = "    PrepareStringBattle(STRINGID_USEDMOVE, gBattlerAttacker);"
    index = text.index("static void Cmd_printattackstring(void)\n{")
    tail = text[index:].replace(anchor, """    extern void XgbaMixedObserveMove(void);
    XgbaMixedObserveMove();
""" + anchor, 1)
    if tail == text[index:]:
        raise ValueError("Missing battle attack text hook")
    return text[:index] + tail

def changes(src,camp,bryan=False,kim=False,mixed=False):
    out={
      src/"data/maps"/camp.name/"map.json":map_event,
      src/"include/constants/opponents.h":lambda s:_one(s,"#define TRAINERS_COUNT_EMERALD     855",
         "#define TRAINER_XGBA_SAJADI         855\n"+(
             "#define TRAINER_XGBA_BRYAN          856\n"+(
                 "#define TRAINER_XGBA_KIM            857\n#define TRAINERS_COUNT_EMERALD     858"
                 if kim else "#define TRAINERS_COUNT_EMERALD     857")
             if bryan else "#define TRAINERS_COUNT_EMERALD     856"),"Isolated native trainer IDs"),
      src/"include/constants/event_objects.h":lambda s:_one(s,"    NUM_OBJ_EVENT_GFX",
         "    OBJ_EVENT_GFX_XGBA_SAJADI,\n"+("    OBJ_EVENT_GFX_XGBA_KIM,\n" if kim and not mixed else "")+"    NUM_OBJ_EVENT_GFX","Isolated field graphics ID"),
      src/"include/constants/trainers.h":lambda s:_one(s,"    TRAINER_CLASS_COUNT,",
         "    TRAINER_CLASS_XGBA_FIREBREATHER,\n    TRAINER_CLASS_COUNT,","Isolated source class"),
      src/"src/battle_main.c":lambda s:_one(s,'    [TRAINER_CLASS_KINDLER] = { _("KINDLER"), 8 },',
         '    [TRAINER_CLASS_KINDLER] = { _("KINDLER"), 8 },\n    [TRAINER_CLASS_XGBA_FIREBREATHER] = { _("FIREBREATHER"), 8 },',"Retain source class name"),
      src/"src/data.c":lambda s:_one(s,'#include "data/trainers.h"','#include "data/trainers.h"\n'+ENTRY+(BRYAN_ENTRY if bryan else '')+((MIXED_KIM_ENTRY if mixed else KIM_ENTRY) if kim else ''),"Compile private trainer fixture entry"),
      src/"src/battle_gfx_sfx_util.c":portrait,
      src/"src/battle_setup.c":environment,
    }
    for name in ROCKET_SPRITE_DECLARATIONS:
        out[src/"src/data/object_events"/name]=lambda s,n=name:field_graphics(s,n,kim and not mixed)
    if mixed:
        p=src/"src/data.c"
        add_entry=out[p]
        anchor="const struct Trainer gTrainers[DIFFICULTY_COUNT][TRAINERS_COUNT] ="
        out[p]=lambda s:_one(add_entry(s),anchor,
            "EWRAM_DATA struct TrainerMon gXgbaMixedKimParty = {0};\n"+anchor,
            "Allocate one mutable mixed trainer party member")
        out[src/"src/battle_script_commands.c"] = mixed_move_observer
    return out
