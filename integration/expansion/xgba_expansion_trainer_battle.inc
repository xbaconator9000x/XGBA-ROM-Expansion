/*
 * Native trainer battle entry for the pinned RHH pokeemerald-expansion build.
 * Included into src/main.c only by the explicit --trainer-battle build.
 *
 * The real overworld runs first. The trigger then configures the original
 * trainer-battle parameters and calls the original BattleSetup_StartTrainerBattle,
 * which schedules the stock transition and CB2_InitBattle. Nothing here draws
 * or loads trainer graphics: the witnesses only observe the original engine.
 */
#include "battle_main.h"
#include "battle_setup.h"
#include "battle.h"
#include "malloc.h"
#include "palette.h"
#include "pokemon.h"
#include "script.h"
#include "script_pokemon_util.h"
#include "sprite.h"
#include "constants/items.h"
#include "constants/moves.h"
#include "constants/opponents.h"
#include "constants/species.h"

/* Original Hiker per target: trainer id 1 is a Youngster in FRLG, so FRLG uses
 * its own Hiker (TRAINER_PIC_HIKER_FRLG) and Emerald uses TRAINER_PIC_HIKER. */
#if IS_FRLG
#define XGBA_TRAINER_BATTLE_OPPONENT TRAINER_HIKER_MARCOS
#else
#define XGBA_TRAINER_BATTLE_OPPONENT TRAINER_SAWYER_1
#endif
#define XGBA_TRAINER_BATTLE_FIELD_FRAMES 40u
/* Train a locally obtained starter to level 100, rather than giving a new
 * level-100 catch: the pinned engine's GEN_LATEST obedience rules use the
 * met level even for the player's own Pokemon. No badge or obedience bypass. */
#define XGBA_TRAINER_BATTLE_MET_LEVEL 5u
#define XGBA_TRAINER_BATTLE_LEAD_LEVEL 100u
#define XGBA_TRAINER_BATTLE_MOVE MOVE_VINE_WHIP
static u32 sXgbaBattleLeadPP;
static u32 sXgbaTrainerAttemptsAtStart;
static u32 sXgbaMonAttemptsAtStart[2];
static u32 sXgbaChurnTransitionBase;
static u32 sXgbaChurnStableFrames;
extern void XgbaExpansionAuthenticateResumedMap(const struct MapHeader *header, bool8 external);

static void XgbaExpansionTrainerBattlePrepareLead(void)
{
    struct Pokemon *lead = &gParties[B_TRAINER_PLAYER][0];
    const u32 exp = gExperienceTables[gSpeciesInfo[SPECIES_BULBASAUR].growthRate]
                                     [XGBA_TRAINER_BATTLE_LEAD_LEVEL];

    ZeroPlayerPartyMons();
    ScriptGiveMon(SPECIES_BULBASAUR, XGBA_TRAINER_BATTLE_MET_LEVEL, ITEM_NONE);
    SetMonData(lead, MON_DATA_EXP, &exp);
    CalculateMonStats(lead);
    ScriptSetMonMoveSlot(0, XGBA_TRAINER_BATTLE_MOVE, 0);
    for (u32 slot = 1; slot < MAX_MON_MOVES; ++slot)
        ScriptSetMonMoveSlot(0, MOVE_NONE, slot);
    /* Use the stock Set battle style so A can advance the single-member
     * party through a trainer's next Pokemon without a switch prompt. */
    gSaveBlock2Ptr->optionsBattleStyle = OPTIONS_BATTLE_STYLE_SET;
}

static void XgbaExpansionTrainerBattleStart(void)
{
    TRAINER_BATTLE_PARAM.opponentA = XGBA_TRAINER_BATTLE_OPPONENT;
    gXgbaExpansionProof.battle_opponent_id = XGBA_TRAINER_BATTLE_OPPONENT;
    gXgbaExpansionProof.battle_outcome = 0u;
    gXgbaExpansionProof.battle_opponent_damaged = 0u;
    /* Fresh sprite witnesses per original battle, not stale OAM or a previous
     * load's cumulative counters. The host also checks post-exit deltas. */
    sXgbaTrainerAttemptsAtStart = gXgbaExpansionProof.battle_attempt_count;
    sXgbaMonAttemptsAtStart[0] = gXgbaExpansionProof.mon_back_attempts;
    sXgbaMonAttemptsAtStart[1] = gXgbaExpansionProof.mon_front_attempts;
    gXgbaExpansionProof.battle_sprite_arrived = 0u;
    gXgbaExpansionProof.battle_sprite_visible = 0u;
    gXgbaExpansionProof.mon_front_sprite_ok = 0u;
    gXgbaExpansionProof.mon_back_sprite_ok = 0u;
    gXgbaExpansionProof.mon_front_sprite_live = 0u;
    gXgbaExpansionProof.mon_back_sprite_live = 0u;
    sXgbaBattleLeadPP = GetMonData(&gParties[B_TRAINER_PLAYER][0], MON_DATA_PP1);
    ++gXgbaExpansionProof.battle_started_count;
    gXgbaExpansionProof.battle_flow_state = 1u;
    BattleSetup_StartTrainerBattle();
}

/* Inspect the pinned original allocator's contiguous circular block list.
 * Validate every header and payload before dereferencing the next pointer.
 * No test allocation is allowed to include the protected 16-KiB page. */
static bool32 XgbaExpansionPressureFree(u32 *total, u32 *largest)
{
    const struct MemBlock *head = HeapHead(), *block = head, *previous = head;
    const uintptr_t start = (uintptr_t)gHeap;
    const uintptr_t limit = (uintptr_t)XGBA_EXPANSION_PAGE;
    *total = *largest = 0u;
    if ((uintptr_t)head != start)
        return FALSE;
    for (;;)
    {
        uintptr_t address = (uintptr_t)block, end;
        if (address < start || address > limit - sizeof(*block) || (address & 3u)
            || block->magic != MALLOC_SYSTEM_ID || (block->size & 3u)
            || block->size > limit - address - sizeof(*block)
            || (block != head && block->prev != previous))
            return FALSE;
        end = address + sizeof(*block) + block->size;
        if (!block->allocated)
        {
            *total += block->size;
            if (block->size > *largest)
                *largest = block->size;
        }
        if (end == limit)
            return block->next == head;
        if (end > limit - sizeof(*block) || (uintptr_t)block->next != end)
            return FALSE;
        previous = block;
        block = block->next;
    }
}

static bool32 XgbaExpansionPressurePageIntact(u32 generation)
{
    if (XgbaExpansionPageGeneration() != generation || XgbaExpansionPageResidentBytes()
        || XgbaExpansionPageData() != NULL || gXgbaExpansionProof.lease_owner)
        return FALSE;
    for (u32 i = 0; i < XGBA_EXPANSION_PAGE_BYTES; ++i)
        if (XGBA_EXPANSION_PAGE[i] != 0xA5u)
            return FALSE;
    return TRUE;
}

/* One synchronous stress pass on the actual game's free heap, only after
 * battle 2 left the original field controls unlocked. Original allocator
 * calls and no live engine blocks are modified. Free every owned allocation
 * in reverse order before returning to the original overworld callback. */
static void XgbaExpansionBattlePressure(void)
{
    enum { MAX_BLOCKS = 64 };
    u8 *blocks[MAX_BLOCKS];
    u32 sizes[MAX_BLOCKS];
    u32 count = 0, allocated = 0, initial = 0, initialLargest = 0, freeBytes, largest;
    u32 generation = XgbaExpansionPageGeneration();
    bool32 ok = TRUE;
    gXgbaExpansionProof.pressure_state = 1u;
    /* A later pass must never reuse an earlier successful witness. */
    gXgbaExpansionProof.pressure_bytes = 0u;
    gXgbaExpansionProof.pressure_blocks = 0u;
    gXgbaExpansionProof.pressure_exhausted = 0u;
    gXgbaExpansionProof.pressure_free_restored = 0u;
    gXgbaExpansionProof.pressure_generation = generation;
    if (!XgbaExpansionPressurePageIntact(generation)
        || !XgbaExpansionPressureFree(&initial, &initialLargest)
        || initial < XGBA_EXPANSION_PAGE_BYTES)
    {
        gXgbaExpansionProof.pressure_state = 3u;
        return;
    }
    for (;;)
    {
        u8 *data;
        if (!XgbaExpansionPressureFree(&freeBytes, &largest))
        {
            ok = FALSE;
            break;
        }
        if (!largest)
            break;
        if (count == MAX_BLOCKS || largest < 4u)
        {
            ok = FALSE;
            break;
        }
        data = AllocUnchecked(largest);
        if (!data || (uintptr_t)data < (uintptr_t)gHeap + sizeof(struct MemBlock)
            || (uintptr_t)data > (uintptr_t)XGBA_EXPANSION_PAGE - largest
            || ((uintptr_t)data & 3u))
        {
            /* Never write or free a suspect out-of-range pointer. */
            ok = FALSE;
            break;
        }
        /* Largest free span must be allocated exactly by the pinned first-fit
         * allocator; its header cannot claim a larger or different payload. */
        const struct MemBlock *header = (const struct MemBlock *)data - 1;
        if (header->magic != MALLOC_SYSTEM_ID || !header->allocated || header->size != largest)
        {
            ok = FALSE;
            break;
        }
        blocks[count] = data;
        sizes[count] = largest;
        for (u32 i = 0; i < largest; ++i)
            data[i] = (u8)(0x3Cu ^ count ^ i);
        allocated += largest;
        ++count;
    }
    if (ok)
    {
        void *extra = AllocUnchecked(4u);
        if (extra == NULL)
            gXgbaExpansionProof.pressure_exhausted = 1u;
        else
        {
            /* The scan found no free block. A surprising allocation is a
             * failure; only release it when still inside the safe heap. */
            if ((uintptr_t)extra >= (uintptr_t)gHeap + sizeof(struct MemBlock)
                && (uintptr_t)extra <= (uintptr_t)XGBA_EXPANSION_PAGE - 4u)
                Free(extra);
            ok = FALSE;
        }
    }
    if (!XgbaExpansionPressurePageIntact(generation) || allocated != initial)
        ok = FALSE;
    for (u32 b = 0; b < count; ++b)
        for (u32 i = 0; i < sizes[b]; ++i)
            if (blocks[b][i] != (u8)(0x3Cu ^ b ^ i))
                ok = FALSE;
    gXgbaExpansionProof.pressure_bytes = allocated;
    gXgbaExpansionProof.pressure_blocks = count;
    while (count != 0u)
        Free(blocks[--count]);
    if (XgbaExpansionPressureFree(&freeBytes, &largest))
    {
        gXgbaExpansionProof.pressure_free_restored = freeBytes;
        if (freeBytes != initial || largest != initialLargest)
            ok = FALSE;
    }
    else
        ok = FALSE;
    if (!XgbaExpansionPressurePageIntact(generation))
        ok = FALSE;
    if (ok)
        ++gXgbaExpansionProof.pressure_passes;
    gXgbaExpansionProof.pressure_state = ok ? 2u : 3u;
}

/* The original field must remain unlocked in its initial town after four
 * real connection round trips. Establish a stable movement baseline before
 * accepting an additional real D-pad movement as the third battle trigger.
 * This test-only state machine cannot start a battle during a map load. */
static bool32 XgbaExpansionChurnReentryReady(bool32 unlocked)
{
    if (!unlocked || gXgbaExpansionProof.live_layout != gXgbaExpansionProof.live_first_layout
        || gXgbaExpansionProof.live_transitions - sXgbaChurnTransitionBase < 8u
        || gXgbaExpansionProof.pressure_state != 2u
        || gXgbaExpansionProof.pressure_passes != 1u)
    {
        sXgbaChurnStableFrames = 0u;
        gXgbaExpansionProof.churn_ready = 0u;
        return FALSE;
    }
    if (sXgbaChurnStableFrames < 60u)
    {
        if (++sXgbaChurnStableFrames == 60u)
        {
            gXgbaExpansionProof.churn_ready_moves = gXgbaExpansionProof.live_movements;
            gXgbaExpansionProof.churn_ready = 1u;
        }
        return FALSE;
    }
    return gXgbaExpansionProof.live_movements > gXgbaExpansionProof.churn_ready_moves;
}

/* Runs only from the real CB2_Overworld. Battle 1 starts after the field has
 * run; battle 2 starts only after the engine returned to the field, released
 * player controls and the host's real D-pad input moved the player. Battle 3
 * requires eight field transitions and another movement in the original town. */
void XgbaExpansionTrainerBattleTick(void)
{
    u32 state = gXgbaExpansionProof.battle_flow_state;

    if (state == 2u
        && gXgbaExpansionProof.battle_started_count > gXgbaExpansionProof.battle_exit_count)
    {
        ++gXgbaExpansionProof.battle_exit_count;
        gXgbaExpansionProof.battle_exit_layout = gXgbaExpansionProof.live_layout;
        gXgbaExpansionProof.battle_exit_x = gXgbaExpansionProof.live_x;
        gXgbaExpansionProof.battle_exit_y = gXgbaExpansionProof.live_y;
        gXgbaExpansionProof.battle_exit_movements = gXgbaExpansionProof.live_movements;
        gXgbaExpansionProof.battle_controls_unlocked = 0u;
        gXgbaExpansionProof.battle_flow_state = 3u;
        return;
    }
    if (state == 3u)
    {
        if (!gXgbaExpansionProof.battle_controls_unlocked
            && !ScriptContext_IsEnabled()
            && !ArePlayerFieldControlsLocked()
            && !gPaletteFade.active)
            gXgbaExpansionProof.battle_controls_unlocked = 1u;
        if (gXgbaExpansionProof.battle_controls_unlocked
            && gXgbaExpansionProof.battle_started_count == 2u
            && gXgbaExpansionProof.battle_exit_count == 2u
            && gXgbaExpansionProof.pressure_state == 0u
            && !gPaletteFade.active)
        {
            XgbaExpansionBattlePressure();
            sXgbaChurnTransitionBase = gXgbaExpansionProof.live_transitions;
        }
        if (gXgbaExpansionProof.battle_started_count == 2u
            && gXgbaExpansionProof.battle_exit_count == 2u
            && XgbaExpansionChurnReentryReady(gXgbaExpansionProof.battle_controls_unlocked
                && !ScriptContext_IsEnabled() && !ArePlayerFieldControlsLocked()
                && !gPaletteFade.active))
        {
            gXgbaExpansionProof.battle_reentry_movements = gXgbaExpansionProof.live_movements;
            XgbaExpansionTrainerBattleStart();
        }
        if (gXgbaExpansionProof.battle_controls_unlocked
            && gXgbaExpansionProof.battle_started_count == 3u
            && gXgbaExpansionProof.battle_exit_count == 3u
            && gXgbaExpansionProof.pressure_passes == 1u
            && gXgbaExpansionProof.pressure_state == 2u
            && !gXgbaExpansionProof.resume_map_state
            && !ScriptContext_IsEnabled() && !ArePlayerFieldControlsLocked()
            && !gPaletteFade.active)
        {
            gXgbaExpansionProof.resume_map_state = 1u;
            XgbaExpansionAuthenticateResumedMap(&gMapHeader, gXgbaExpansionProof.churn_map_external);
            if (gXgbaExpansionProof.resume_map_state == 2u)
                XgbaExpansionBattlePressure();
        }
        if (gXgbaExpansionProof.battle_controls_unlocked
            && gXgbaExpansionProof.battle_started_count == 1u
            && gXgbaExpansionProof.live_movements > gXgbaExpansionProof.battle_exit_movements)
        {
            gXgbaExpansionProof.battle_reentry_movements = gXgbaExpansionProof.live_movements;
            XgbaExpansionTrainerBattleStart();
        }
        return;
    }
    if (state != 0u || gXgbaExpansionProof.live_frames < XGBA_TRAINER_BATTLE_FIELD_FRAMES)
        return;
    XgbaExpansionTrainerBattlePrepareLead();
    XgbaExpansionTrainerBattleStart();
}

/* A latched chosen move persists for many frames, including disobedience.
 * Count an actual PP-consuming execution once, and observe opponent damage. */
static void XgbaExpansionBattleActionWitness(void)
{
    enum BattlerId player, opponent;

    /* BattleMainCB2 becomes active BEFORE BeginBattleIntro clears the old
     * outcome, and before DoBattleIntro copies the new battlers' party data.
     * The original trainer-pic load follows both stock initialization steps.
     * Until this battle's own load occurs, none of those engine globals is
     * a current-battle observation. Do not write to the engine to clear them. */
    if (gXgbaExpansionProof.battle_attempt_count <= sXgbaTrainerAttemptsAtStart)
        return;
    player = GetBattlerAtPosition(B_POSITION_PLAYER_LEFT);
    opponent = GetBattlerAtPosition(B_POSITION_OPPONENT_LEFT);

    /* Mirror the current original outcome, including zero. A nonzero-only
     * latch can otherwise keep a previous battle's victory into the intro. */
    gXgbaExpansionProof.battle_outcome = gBattleOutcome;
    gXgbaExpansionProof.battle_turn = gBattleTurnCounter;
    if ((u32)player < MAX_BATTLERS_COUNT && gBattleMons[player].species != SPECIES_NONE)
    {
        gXgbaExpansionProof.battle_player_hp = gBattleMons[player].hp;
        gXgbaExpansionProof.battle_player_met_level = gBattleMons[player].metLevel;
        gXgbaExpansionProof.battle_player_level = gBattleMons[player].level;
        if (gBattleMons[player].moves[0] == XGBA_TRAINER_BATTLE_MOVE)
        {
            u32 pp = gBattleMons[player].pp[0];
            gXgbaExpansionProof.battle_player_pp = pp;
            if (pp < sXgbaBattleLeadPP
                && gChosenMoveByBattler[player] == XGBA_TRAINER_BATTLE_MOVE)
                ++gXgbaExpansionProof.battle_action_count;
            sXgbaBattleLeadPP = pp;
        }
    }
    if ((u32)opponent < MAX_BATTLERS_COUNT && gBattleMons[opponent].species != SPECIES_NONE)
    {
        gXgbaExpansionProof.battle_opponent_hp = gBattleMons[opponent].hp;
        if (gBattleMons[opponent].maxHP != 0 && gBattleMons[opponent].hp < gBattleMons[opponent].maxHP)
            gXgbaExpansionProof.battle_opponent_damaged = 1u;
    }
}

static void XgbaExpansionTrainerBattleWitness(void)
{
    enum BattlerId battler;
    struct Sprite *sprite;
    s32 x;

    if (gXgbaExpansionProof.battle_flow_state == 0u
        || !(gBattleTypeFlags & BATTLE_TYPE_TRAINER)
        || gMain.callback2 != BattleMainCB2
        || gBattleMainFunc == NULL || gBattleStruct == NULL)
        return;
    gXgbaExpansionProof.battle_flow_state = 2u;
    ++gXgbaExpansionProof.battle_main_frames;
    XgbaExpansionBattleActionWitness();
    gXgbaExpansionProof.battle_sprite_visible = 0u;
    /* Sprite state is meaningful only after the original trainer-pic loader ran. */
    if (gXgbaExpansionProof.battle_attempt_count <= sXgbaTrainerAttemptsAtStart)
        return;
    battler = GetBattlerAtPosition(B_POSITION_OPPONENT_LEFT);
    if ((u32)battler >= MAX_BATTLERS_COUNT
        || gBattleStruct->trainerSlideSpriteIds[battler] >= MAX_SPRITES)
        return;
    sprite = &gSprites[gBattleStruct->trainerSlideSpriteIds[battler]];
    /* oam.affineParam is assigned only by the original trainer-pic draw. */
    if (!sprite->inUse || sprite->invisible
        || sprite->oam.affineParam != gXgbaExpansionProof.battle_attempt_last_id)
        return;
    x = sprite->x + sprite->x2;
    gXgbaExpansionProof.battle_sprite_pic = sprite->oam.affineParam;
    if (x >= 16 && x <= 224)
        gXgbaExpansionProof.battle_sprite_visible = 1u;
    if (sprite->x2 == 0 && x >= 140 && x <= 230)
        gXgbaExpansionProof.battle_sprite_arrived = 1u;
}

static u32 XgbaExpansionPokemonSliceHash(const void *data, u32 bytes)
{
    const u8 *p = data;
    u32 hash = 2166136261u;
    u32 i;
    for (i = 0; i < bytes; ++i)
        hash = (hash ^ p[i]) * 16777619u;
    return hash;
}

/* Observe one battler's live sprite. A latch is set only once the sprite's
 * OBJ VRAM tiles equal the engine-owned buffer and its OBJ palette equals the
 * original species palette; sprite_live is refreshed every frame. */
static void XgbaExpansionPokemonSideWitness(u32 isFront)
{
    enum BattlerId battler = GetBattlerAtPosition(isFront ? B_POSITION_OPPONENT_LEFT : B_POSITION_PLAYER_LEFT);
    enum BattlerPosition position;
    volatile u32 *live = isFront ? &gXgbaExpansionProof.mon_front_sprite_live : &gXgbaExpansionProof.mon_back_sprite_live;
    volatile u32 *ok = isFront ? &gXgbaExpansionProof.mon_front_sprite_ok : &gXgbaExpansionProof.mon_back_sprite_ok;
    struct Sprite *sprite;
    const u8 *buffer;
    const u16 *palette;
    u32 spriteId, tile, species, frame = 0u;
    s32 x;

    *live = 0u;
    if ((isFront ? gXgbaExpansionProof.mon_front_attempts : gXgbaExpansionProof.mon_back_attempts)
        <= sXgbaMonAttemptsAtStart[isFront ? 1u : 0u])
        return;
    if (gMonSpritesGfxPtr == NULL || (u32)battler >= (u32)MAX_BATTLERS_COUNT)
        return;
    position = GetBattlerPosition(battler);
    if ((u32)position >= (u32)MAX_BATTLERS_COUNT)
        return;
    species = gBattleMons[battler].species;
    spriteId = gBattlerSpriteIds[battler];
    if (species == SPECIES_NONE || spriteId >= MAX_SPRITES)
        return;
    sprite = &gSprites[spriteId];
    x = sprite->x + sprite->x2;
    if (!sprite->inUse || sprite->invisible || x < 16 || x > 224)
        return;
    *live = 1u;
    if (*ok)
        return;
    tile = sprite->oam.tileNum;
    if (tile > 1024u - 64u)
        return;
    buffer = gMonSpritesGfxPtr->spritesGfx[position];
    if (XgbaExpansionPokemonSliceHash((const u8 *)OBJ_VRAM0 + tile * 32u, 2048u)
        == XgbaExpansionPokemonSliceHash(buffer, 2048u))
        frame = 1u;
    else if (isFront && XgbaExpansionPokemonSliceHash((const u8 *)OBJ_VRAM0 + tile * 32u, 2048u)
        == XgbaExpansionPokemonSliceHash(buffer + 2048u, 2048u))
        frame = 2u;
    if (frame == 0u)
        return;
    palette = GetMonFrontSpritePal(GetBattlerMon(battler));
    if (palette == NULL
        || XgbaExpansionPokemonSliceHash(&gPlttBufferUnfaded[OBJ_PLTT_ID(battler)], 32u)
           != XgbaExpansionPokemonSliceHash(palette, 32u))
        return;
    if (isFront)
    {
        gXgbaExpansionProof.mon_front_sprite_species = species;
        gXgbaExpansionProof.mon_front_sprite_tile = tile;
        gXgbaExpansionProof.mon_front_palette_hash = XgbaExpansionPokemonSliceHash(palette, 32u);
        gXgbaExpansionProof.mon_front_vram_frame = frame;
    }
    else
    {
        gXgbaExpansionProof.mon_back_sprite_species = species;
        gXgbaExpansionProof.mon_back_sprite_tile = tile;
        gXgbaExpansionProof.mon_back_palette_hash = XgbaExpansionPokemonSliceHash(palette, 32u);
        gXgbaExpansionProof.mon_back_vram_frame = frame;
    }
    *ok = 1u;
}

static void XgbaExpansionPokemonBattleWitness(void)
{
    if (gXgbaExpansionProof.battle_flow_state == 0u
        || !(gBattleTypeFlags & BATTLE_TYPE_TRAINER)
        || gMain.callback2 != BattleMainCB2
        || gBattleMainFunc == NULL || gBattleStruct == NULL)
        return;
    XgbaExpansionPokemonSideWitness(1u);
    XgbaExpansionPokemonSideWitness(0u);
}
