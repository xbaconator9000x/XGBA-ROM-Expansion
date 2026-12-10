/*
 * Opt-in native Flash witness for every RHH target. It uses the original
 * game-owned save, load and continue callbacks; the host acceptance phase
 * creates separate mGBA processes and independently compares observations.
 */
#include "battle_pyramid.h"
#include "event_data.h"
#include "new_game.h"
#include "overworld.h"
#include "save.h"
#include "constants/game_stat.h"

#define XGBA_EXPANSION_FLASH_MAGIC 0x58464C31u /* XFL1 */

enum {
    XGBA_FLASH_LOADING = 1u,
    XGBA_FLASH_NEW_GAME = 2u,
    XGBA_FLASH_CONTINUED = 3u,
    XGBA_FLASH_WRITING = 4u,
    XGBA_FLASH_WRITTEN = 5u,
    XGBA_FLASH_FAILED = 6u,
};

struct XgbaExpansionFlashProof {
    volatile u32 magic;
    volatile u32 state;
    volatile u32 load_result;
    volatile u32 write_result;
    volatile u32 write_requests;
    volatile u32 save_type;
    volatile u32 layout;
    volatile u32 group;
    volatile u32 map;
    volatile s32 x;
    volatile s32 y;
    volatile u32 party_count;
    volatile u32 party_identity;
    volatile u32 field_flags;
    volatile u32 post_battle;
    volatile u32 post_continue_field;
};
EWRAM_DATA volatile struct XgbaExpansionFlashProof gXgbaExpansionFlashProof = {0};

/* Hash of every saved flag and variable, not a hand-picked subset. */
static u32 XgbaExpansionFlashDataHash(void)
{
    const u8 *flags = gSaveBlock1Ptr->flags;
    const u8 *vars = (const u8 *)gSaveBlock1Ptr->vars;
    u32 hash = 2166136261u;
    u32 i;
    for (i = 0; i < sizeof(gSaveBlock1Ptr->flags); ++i)
        hash = (hash ^ flags[i]) * 16777619u;
    for (i = 0; i < sizeof(gSaveBlock1Ptr->vars); ++i)
        hash = (hash ^ vars[i]) * 16777619u;
    return hash ? hash : 1u;
}

static void XgbaExpansionFlashSnapshot(void)
{
    const u8 count = gPartiesCount[B_TRAINER_PLAYER];
    const struct Pokemon *party = gParties[B_TRAINER_PLAYER];
    u32 hash = 2166136261u;
    struct Pokemon lead;
    gXgbaExpansionFlashProof.layout = gMapHeader.mapLayoutId;
    gXgbaExpansionFlashProof.group = gSaveBlock1Ptr->location.mapGroup;
    gXgbaExpansionFlashProof.map = gSaveBlock1Ptr->location.mapNum;
    gXgbaExpansionFlashProof.x = gSaveBlock1Ptr->pos.x;
    gXgbaExpansionFlashProof.y = gSaveBlock1Ptr->pos.y;
    gXgbaExpansionFlashProof.party_count = count;
    if (count > PARTY_SIZE)
        return;
    for (u8 i = 0; i < count; ++i)
    {
        // Personality is RNG-derived per process, so identity is species and level.
        // GetMonData's API is non-const. Read an owned copy, not live party state.
        lead = party[i];
        hash = (hash ^ GetMonData(&lead, MON_DATA_SPECIES)) * 16777619u;
        hash = (hash ^ GetMonData(&lead, MON_DATA_LEVEL)) * 16777619u;
    }
    gXgbaExpansionFlashProof.party_identity = hash;
    /* A cold process records the loaded flags before continue-time map scripts run. */
    if (gXgbaExpansionFlashProof.state != XGBA_FLASH_CONTINUED)
        gXgbaExpansionFlashProof.field_flags = XgbaExpansionFlashDataHash();
}

static void XgbaExpansionFlashBoot(void)
{
    u8 status;
    gXgbaExpansionFlashProof.magic = XGBA_EXPANSION_FLASH_MAGIC;
    gXgbaExpansionFlashProof.state = XGBA_FLASH_LOADING;
    Save_ResetSaveCounters();
    SetSaveBlocksPointers(GetSaveBlocksPointersBaseOffset());
    status = LoadGameSave(SAVE_NORMAL);
    gXgbaExpansionFlashProof.load_result = status;
    if (status == SAVE_STATUS_OK)
    {
        gXgbaExpansionFlashProof.field_flags = XgbaExpansionFlashDataHash();
        gXgbaExpansionFlashProof.state = XGBA_FLASH_CONTINUED;
        SetMainCallback2(CB2_ContinueSavedGame);
    }
    else if (status == SAVE_STATUS_EMPTY)
    {
        gXgbaExpansionFlashProof.state = XGBA_FLASH_NEW_GAME;
#if IS_FRLG
        // The original intro terminates this name before new-game setup reads it.
        gSaveBlock1Ptr->rivalName[0] = EOS;
#endif
        SetMainCallback2(CB2_NewGame);
    }
    else
    {
        // Never replace corrupt or absent Flash with a new game in this test.
        gXgbaExpansionFlashProof.state = XGBA_FLASH_FAILED;
    }
}

bool8 XgbaExpansionFlashContinuedField(void)
{
    return gXgbaExpansionFlashProof.state == XGBA_FLASH_CONTINUED;
}

static bool8 XgbaExpansionFlashFieldTick(void)
{
    u8 type;
    const bool8 continued = XgbaExpansionFlashContinuedField();
    if (gMain.callback2 != CB2_Overworld || !gSaveBlock1Ptr
        || ScriptContext_IsEnabled() || ArePlayerFieldControlsLocked()
        || gPaletteFade.active)
        return continued;

    if (continued)
    {
        if (!gXgbaExpansionFlashProof.post_continue_field)
        {
            XgbaExpansionFlashSnapshot();
            gXgbaExpansionFlashProof.post_continue_field = 1u;
        }
        return TRUE; // Do not restart the scripted battle fixture after cold continue.
    }
    if (gXgbaExpansionFlashProof.state != XGBA_FLASH_NEW_GAME
        || !(gMain.newKeys & SELECT_BUTTON)
        || gXgbaExpansionProof.battle_exit_count != 3u
        || gXgbaExpansionProof.pressure_passes != 2u
        || gXgbaExpansionProof.resume_map_state != 2u)
        return FALSE;
    if (!gPartiesCount[B_TRAINER_PLAYER] || gPartiesCount[B_TRAINER_PLAYER] > PARTY_SIZE)
        return FALSE;

    // Opt-in fixture owns this one SELECT edge. The original CB1 must not
    // also interpret it as the registered-item shortcut after this call.
    gMain.newKeys &= ~SELECT_BUTTON;
    XgbaExpansionFlashSnapshot();
    gXgbaExpansionFlashProof.post_battle = 1u;
    // Same pre-write bookkeeping as the original start-menu SaveDoSaveCallback.
    IncrementGameStat(GAME_STAT_SAVED_GAME);
    PausePyramidChallenge();
    gXgbaExpansionFlashProof.state = XGBA_FLASH_WRITING;
    ++gXgbaExpansionFlashProof.write_requests;
    type = gDifferentSaveFile ? SAVE_OVERWRITE_DIFFERENT_FILE : SAVE_NORMAL;
    gXgbaExpansionFlashProof.save_type = type;
    gXgbaExpansionFlashProof.write_result = TrySavingData(type);
    if (gXgbaExpansionFlashProof.write_result == SAVE_STATUS_OK)
    {
        gDifferentSaveFile = FALSE;
        gXgbaExpansionFlashProof.state = XGBA_FLASH_WRITTEN;
    }
    else
    {
        gXgbaExpansionFlashProof.state = XGBA_FLASH_FAILED;
    }
    return TRUE;
}
