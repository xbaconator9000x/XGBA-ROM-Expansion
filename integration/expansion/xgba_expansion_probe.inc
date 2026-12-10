/*
 * XGBA on RH-Hideout pokeemerald-expansion (Emerald / FireRed / LeafGreen).
 *
 * Phase 2: a reusable protected 16KiB external-resource page leased from the
 * existing RH-Hideout heap, not a new unbudgeted EWRAM allocation.  Each
 * versioned resource is fetched by the REAL game CPU using the shared MMIO.
 * Gameplay map/tileset/battle hooks remain separate acceptance work.
 */
#if (defined(EMERALD) + defined(FIRERED) + defined(LEAFGREEN)) != 1
#error "XGBA expansion adapter requires exactly one game build target"
#endif

#include "__XGBA_SHARED_GUEST__"
#include "__XGBA_PAGE_API__"

#define XGBA_EXPANSION_PROBE_MAGIC 0x58474241u
#define XGBA_EXPANSION_PAGE_BYTES 0x4000u
#if XGBA_EXPANSION_PAGE_CAPACITY != XGBA_EXPANSION_PAGE_BYTES
#error "XGBA runtime page size diverged from public ABI"
#endif
#if HEAP_SIZE <= XGBA_EXPANSION_PAGE_BYTES
#error "XGBA protected page exceeds RH-Hideout allocator"
#endif
#define XGBA_EXPANSION_HEAP_BYTES (HEAP_SIZE - XGBA_EXPANSION_PAGE_BYTES)
#define XGBA_EXPANSION_PAGE (gHeap + XGBA_EXPANSION_HEAP_BYTES)

#if defined(EMERALD)
#define XGBA_EXPANSION_RESOURCE_ID "expansion.emerald.bridge"
#define XGBA_EXPANSION_GAME_MARKER 0x454D5244u
#elif defined(FIRERED)
#define XGBA_EXPANSION_RESOURCE_ID "expansion.firered.bridge"
#define XGBA_EXPANSION_GAME_MARKER 0x46525244u
#else
#define XGBA_EXPANSION_RESOURCE_ID "expansion.leafgreen.bridge"
#define XGBA_EXPANSION_GAME_MARKER 0x4C464752u
#endif

struct XgbaExpansionProof {
    volatile u32 magic;
    volatile u32 build_marker;
    volatile u32 state;          /* 1 before fetch; 3 after fetch */
    volatile u32 received;
    volatile u32 valid;
    volatile u32 buffer_address; /* native guest EWRAM pointer */
    volatile u32 main_loop_ticks;
    volatile u32 arena_capacity; /* exact bounded hardware-facing page */
    volatile u32 heap_usable_bytes;
    volatile u32 page_generation;
    volatile u32 page_resident;
    /* Only the explicit --map-smoke source-build calls the real map loader
     * at boot. The ordinary game build leaves these values zero. */
    volatile u32 map_smoke_state;   /* 3 after original loader execution */
    volatile u32 map_smoke_layout;
    volatile u32 map_smoke_map_used;
    volatile u32 map_smoke_tiles_used;
    volatile u32 map_smoke_map_hash;     /* FNV-1a over copied live grid */
    volatile u32 map_smoke_tiles_hash;   /* FNV-1a over physical BG VRAM */
    volatile u32 map_smoke_map_bytes;
    volatile u32 map_smoke_tiles_bytes;
    /* Test-only real overworld witness. Appended: all legacy offsets stable. */
    volatile u32 live_state;
    volatile u32 live_frames;
    volatile u32 live_layout;
    volatile u32 live_first_layout;
    volatile u32 live_x;
    volatile u32 live_y;
    volatile u32 live_movements;
    volatile u32 live_transitions;
    volatile u32 live_source_maps;
    volatile u32 live_source_primary;
    volatile u32 live_source_secondary;
    volatile u32 live_source_bytes;
    volatile u32 live_stage; /* opt-in deterministic native startup checkpoints */
    /* Diagnostics appended after stable acceptance ABI fields. */
    volatile u32 live_map_bind_accepted;
    volatile u32 live_map_bind_rejected;
    volatile u32 live_tileset_blank_rejected;
    volatile u32 battle_trainer_count;
    volatile u32 battle_trainer_bytes;
    volatile u32 battle_trainer_last_id;
    volatile u32 battle_trainer_hash;
    volatile u32 battle_trainer_generation;
    volatile u32 battle_trainer_resident;
    /* Counts every entry of the original trainer-pic loader, enabled or not. */
    volatile u32 battle_attempt_count;
    volatile u32 battle_attempt_last_id;
    /* Original-engine trainer battle witnesses (--trainer-battle only). */
    volatile u32 battle_flow_state;       /* 1 original start called; 2 BattleMainCB2 running */
    volatile u32 battle_opponent_id;      /* TRAINER_BATTLE_PARAM.opponentA at entry */
    volatile u32 battle_main_frames;      /* frames spent in the real BattleMainCB2 */
    volatile u32 battle_sprite_pic;       /* TrainerPicID of the live opponent sprite */
    volatile u32 battle_sprite_arrived;   /* sprite finished its original slide-in */
    volatile u32 battle_sprite_visible;   /* sprite is on screen this frame */
    volatile u32 battle_fallback_count;   /* original decompressor ran for a trainer pic */
    volatile u32 battle_fallback_hash;    /* FNV-1a over original-decompressed tiles */
    volatile u32 battle_fallback_id;
    volatile u32 battle_fallback_bytes;
    /* Original Pokemon battle sprite witnesses. Front is the opponent's pic,
     * back is the player's pic. Appended: all legacy offsets stay stable. */
    volatile u32 mon_front_attempts;
    volatile u32 mon_front_attempt_species;
    volatile u32 mon_front_transfers;
    volatile u32 mon_front_transfer_species;
    volatile u32 mon_front_transfer_bytes;
    volatile u32 mon_front_transfer_hash;
    volatile u32 mon_front_transfer_generation;
    volatile u32 mon_front_transfer_resident;
    volatile u32 mon_front_fallback_count;
    volatile u32 mon_front_fallback_species;
    volatile u32 mon_front_fallback_bytes;
    volatile u32 mon_front_fallback_hash;
    volatile u32 mon_front_sprite_ok;       /* latched: live sprite matches buffer, VRAM, palette */
    volatile u32 mon_front_sprite_species;
    volatile u32 mon_front_sprite_tile;
    volatile u32 mon_front_palette_hash;
    volatile u32 mon_front_vram_frame;      /* 1 + animation frame whose tiles are in OBJ VRAM */
    volatile u32 mon_front_sprite_live;     /* sprite on screen this frame */
    volatile u32 mon_back_attempts;
    volatile u32 mon_back_attempt_species;
    volatile u32 mon_back_transfers;
    volatile u32 mon_back_transfer_species;
    volatile u32 mon_back_transfer_bytes;
    volatile u32 mon_back_transfer_hash;
    volatile u32 mon_back_transfer_generation;
    volatile u32 mon_back_transfer_resident;
    volatile u32 mon_back_fallback_count;
    volatile u32 mon_back_fallback_species;
    volatile u32 mon_back_fallback_bytes;
    volatile u32 mon_back_fallback_hash;
    volatile u32 mon_back_sprite_ok;
    volatile u32 mon_back_sprite_species;
    volatile u32 mon_back_sprite_tile;
    volatile u32 mon_back_palette_hash;
    volatile u32 mon_back_vram_frame;
    volatile u32 mon_back_sprite_live;
    /* Battle lifecycle (--trainer-battle): original start, real action, exit
     * to the original map, then a second original battle. Appended. */
    volatile u32 battle_started_count;
    volatile u32 battle_exit_count;       /* returns to CB2_Overworld after a battle */
    volatile u32 battle_outcome;          /* original current-battle gBattleOutcome */
    volatile u32 battle_action_count;     /* observed PP-consuming move executions */
    volatile u32 battle_opponent_damaged; /* opponent HP fell below its maximum */
    volatile u32 battle_exit_layout;
    volatile u32 battle_exit_x;
    volatile u32 battle_exit_y;
    volatile u32 battle_exit_movements;   /* live_movements when the field returned */
    volatile u32 battle_controls_unlocked;/* engine released field controls after exit */
    volatile u32 battle_reentry_movements;/* live_movements when a repeat battle started */
    /* Page lease ownership: 0 none, 1 field map/tileset, 2 battle sprite, 3 boot. */
    volatile u32 lease_owner;
    volatile u32 lease_field_granted;
    volatile u32 lease_battle_granted;
    volatile u32 lease_cross_owner;       /* acquire over a different, unreleased owner */
    volatile u32 battle_turn;
    volatile u32 battle_player_hp;
    volatile u32 battle_opponent_hp;
    volatile u32 battle_player_pp;
    volatile u32 battle_player_met_level;
    volatile u32 battle_player_level;
    /* Native peak allocator stress, after the second original battle exits. */
    volatile u32 pressure_state;         /* 1 running, 2 passed, 3 failed */
    volatile u32 pressure_bytes;
    volatile u32 pressure_blocks;
    volatile u32 pressure_exhausted;     /* original AllocUnchecked(4) returned NULL */
    volatile u32 pressure_free_restored;
    volatile u32 pressure_generation;
    /* Actual row-major backup-grid witness after post-battle map reloads. */
    volatile u32 churn_map_serial;
    volatile u32 churn_map_layout;
    volatile u32 churn_map_bytes;
    volatile u32 churn_map_hash;
    volatile u32 churn_map_external;
    volatile u32 churn_map_generation;
    volatile u32 pressure_passes;        /* successful complete allocator passes */
    volatile u32 churn_ready;            /* stable original town after 8 transitions */
    volatile u32 churn_ready_moves;      /* movement baseline before battle 3 */
    /* Separate resume audit: a retained grid is not a new map load. */
    volatile u32 resume_map_state;
    volatile u32 resume_map_layout;
    volatile u32 resume_map_bytes;
    volatile u32 resume_map_hash;
    volatile u32 resume_map_external;
    volatile u32 resume_map_generation;
    /* Graphics staging leases: the heap block feeding an enqueued BG DMA is
     * owned until the DMA manager reports completion. */
    volatile u32 gfx_lease_granted;
    volatile u32 gfx_lease_released;
    volatile u32 gfx_lease_pending;      /* granted - released; zero when idle */
    volatile u32 gfx_lease_refused;      /* both slots busy: original loader used */
};

/* Small metadata only. The 16KiB payload itself resides inside the
 * existing gHeap EWRAM region, outside the allocator's reduced ownership. */
EWRAM_DATA volatile struct XgbaExpansionProof gXgbaExpansionProof = {0};
EWRAM_DATA ALIGNED(4) char gXgbaExpansionId[40] = {0};

static void XgbaExpansionPageReset(void)
{
    u32 i;
    for (i = 0; i < XGBA_EXPANSION_PAGE_BYTES; ++i)
        XGBA_EXPANSION_PAGE[i] = 0xA5u;
    gXgbaExpansionProof.page_resident = 0u;
    gXgbaExpansionProof.lease_owner = 0u;
    ++gXgbaExpansionProof.page_generation;
}

static u32 XgbaExpansionLeaseKind(const char *id)
{
    if (id[0] != 'r' || id[1] != 'h' || id[2] != 'h' || id[3] != '.')
        return 3u;
    if (id[4] == 't' || (id[4] == 'm' && id[5] == 'o'))
        return 2u;
    if (id[4] == 'm' || id[4] == 'p' || id[4] == 's')
        return 1u;
    return 3u;
}

/* Reusable one-page ownership API for runtime graphics/map integrations.
 * Never disclose a page as valid after a short, missing or corrupt fetch.
 * The host manifest validates source and SHA-256 before writing into EWRAM.
 * Each acquire explicitly invalidates prior residency/cache generations. */
u32 XgbaExpansionPageAcquire(const char *resource, u32 length)
{
    u32 i;
    u32 got;
    u32 kind;
    u32 previous = gXgbaExpansionProof.page_resident ? gXgbaExpansionProof.lease_owner : 0u;
    if (!resource || length == 0u || length > XGBA_EXPANSION_PAGE_BYTES)
    {
        XgbaExpansionPageReset();
        return 0u;
    }
    for (i = 0; i < sizeof(gXgbaExpansionId); ++i)
        gXgbaExpansionId[i] = 0;
    for (i = 0; i < sizeof(gXgbaExpansionId)-1u && resource[i]; ++i)
        gXgbaExpansionId[i] = resource[i];
    if (resource[i])
    {
        XgbaExpansionPageReset();
        return 0u; /* reject truncation/ambiguous source resource ID */
    }
    kind = XgbaExpansionLeaseKind(gXgbaExpansionId);
    if (previous != 0u && previous != 3u && previous != kind)
        ++gXgbaExpansionProof.lease_cross_owner;
    XgbaExpansionPageReset();
    got = XgbaGuestFetch(gXgbaExpansionId, XGBA_EXPANSION_PAGE, length);
    if (got != length)
    {
        XgbaExpansionPageReset();
        return 0u;
    }
    gXgbaExpansionProof.page_resident = length;
    gXgbaExpansionProof.lease_owner = kind;
    if (kind == 1u)
        ++gXgbaExpansionProof.lease_field_granted;
    else if (kind == 2u)
        ++gXgbaExpansionProof.lease_battle_granted;
    return got;
}

void XgbaExpansionPageRelease(void)
{
    XgbaExpansionPageReset();
}

const u8 *XgbaExpansionPageData(void)
{
    return gXgbaExpansionProof.page_resident ? XGBA_EXPANSION_PAGE : NULL;
}

u32 XgbaExpansionPageResidentBytes(void)
{
    return gXgbaExpansionProof.page_resident;
}

u32 XgbaExpansionPageGeneration(void)
{
    return gXgbaExpansionProof.page_generation;
}

void XgbaExpansionMapSmokeReport(u32 layout, u32 mapUsed, u32 tilesUsed,
                                 u32 mapHash, u32 tilesHash,
                                 u32 mapBytes, u32 tilesBytes)
{
    gXgbaExpansionProof.map_smoke_layout = layout;
    gXgbaExpansionProof.map_smoke_map_used = mapUsed;
    gXgbaExpansionProof.map_smoke_tiles_used = tilesUsed;
    gXgbaExpansionProof.map_smoke_map_hash = mapHash;
    gXgbaExpansionProof.map_smoke_tiles_hash = tilesHash;
    gXgbaExpansionProof.map_smoke_map_bytes = mapBytes;
    gXgbaExpansionProof.map_smoke_tiles_bytes = tilesBytes;
    gXgbaExpansionProof.map_smoke_state = 3u;
}


/* Updated ONLY by the genuine CB2_Overworld and actual fieldmap loaders.
 * The emulator never injects game state, memory or a fake controller event. */
void XgbaExpansionLiveTick(u32 layout, s32 x, s32 y)
{
    if (!layout || !gXgbaExpansionProof.state)
        return;
    if (!gXgbaExpansionProof.live_state)
    {
        gXgbaExpansionProof.live_first_layout = layout;
        gXgbaExpansionProof.live_state = 1u;
    }
    else
    {
        if (gXgbaExpansionProof.live_x != (u32)x ||
            gXgbaExpansionProof.live_y != (u32)y)
            ++gXgbaExpansionProof.live_movements;
        if (gXgbaExpansionProof.live_layout != layout)
            ++gXgbaExpansionProof.live_transitions;
    }
    ++gXgbaExpansionProof.live_frames;
    gXgbaExpansionProof.live_layout = layout;
    gXgbaExpansionProof.live_x = (u32)x;
    gXgbaExpansionProof.live_y = (u32)y;
}

void XgbaExpansionLiveStage(u32 stage)
{
    gXgbaExpansionProof.live_stage = stage;
}

/* Publish only after the native read-only audit has finished. */
void XgbaExpansionResumedMapReport(u32 state, u32 layout, u32 bytes, u32 hash, u32 external)
{
    gXgbaExpansionProof.resume_map_layout = layout;
    gXgbaExpansionProof.resume_map_bytes = bytes;
    gXgbaExpansionProof.resume_map_hash = hash;
    gXgbaExpansionProof.resume_map_external = external;
    gXgbaExpansionProof.resume_map_generation = XgbaExpansionPageGeneration();
    gXgbaExpansionProof.resume_map_state = state;
}

/* event: 1 granted, 2 released, 3 refused because no slot was free. */
void XgbaExpansionGraphicsLeaseEvent(u32 event)
{
    if (event == 1u)
        ++gXgbaExpansionProof.gfx_lease_granted;
    else if (event == 2u)
        ++gXgbaExpansionProof.gfx_lease_released;
    else if (event == 3u)
        ++gXgbaExpansionProof.gfx_lease_refused;
    gXgbaExpansionProof.gfx_lease_pending = gXgbaExpansionProof.gfx_lease_granted
        - gXgbaExpansionProof.gfx_lease_released;
}

/* Limit the extra map hashing to the native post-pressure acceptance path;
 * ordinary playable builds do not populate the pressure witness. */
bool8 XgbaExpansionMapChurnActive(void)
{
    return gXgbaExpansionProof.pressure_state == 2u;
}

void XgbaExpansionMapChurnReport(u32 layout, u32 bytes, u32 hash, u32 external)
{
    gXgbaExpansionProof.churn_map_layout = layout;
    gXgbaExpansionProof.churn_map_bytes = bytes;
    gXgbaExpansionProof.churn_map_hash = hash;
    gXgbaExpansionProof.churn_map_external = external;
    gXgbaExpansionProof.churn_map_generation = gXgbaExpansionProof.page_generation;
    ++gXgbaExpansionProof.churn_map_serial;
}

void XgbaExpansionSourceTransfer(u32 kind, u32 bytes)
{
    if (kind == 1u)
        ++gXgbaExpansionProof.live_source_maps;
    else if (kind == 2u)
        ++gXgbaExpansionProof.live_source_primary;
    else if (kind == 3u)
        ++gXgbaExpansionProof.live_source_secondary;
    else if (kind == 10u)
    {
        ++gXgbaExpansionProof.live_map_bind_rejected;
        return;
    }
    else if (kind == 11u)
    {
        ++gXgbaExpansionProof.live_map_bind_accepted;
        return;
    }
    else if (kind == 12u)
    {
        ++gXgbaExpansionProof.live_tileset_blank_rejected;
        return;
    }
    else
        return;
    gXgbaExpansionProof.live_source_bytes += bytes;
}

/* Witness the engine-owned destination AFTER releasing the resource lease. */
void XgbaExpansionTrainerTransfer(u32 id, const void *dest, u32 bytes)
{
    const u8 *data = dest;
    u32 hash = 2166136261u;
    u32 i;
    for (i = 0; i < bytes; ++i)
        hash = (hash ^ data[i]) * 16777619u;
    ++gXgbaExpansionProof.battle_trainer_count;
    gXgbaExpansionProof.battle_trainer_bytes += bytes;
    gXgbaExpansionProof.battle_trainer_last_id = id;
    gXgbaExpansionProof.battle_trainer_hash = hash;
    gXgbaExpansionProof.battle_trainer_generation = XgbaExpansionPageGeneration();
    gXgbaExpansionProof.battle_trainer_resident = XgbaExpansionPageResidentBytes();
}

void XgbaExpansionTrainerAttempt(u32 id)
{
    ++gXgbaExpansionProof.battle_attempt_count;
    gXgbaExpansionProof.battle_attempt_last_id = id;
}

/* Witness the tiles produced by the ORIGINAL decompressor (fallback path). */
void XgbaExpansionTrainerFallback(u32 id, const void *dest, u32 bytes)
{
    const u8 *data = dest;
    u32 hash = 2166136261u;
    u32 i;
    for (i = 0; i < bytes; ++i)
        hash = (hash ^ data[i]) * 16777619u;
    ++gXgbaExpansionProof.battle_fallback_count;
    gXgbaExpansionProof.battle_fallback_id = id;
    gXgbaExpansionProof.battle_fallback_bytes = bytes;
    gXgbaExpansionProof.battle_fallback_hash = hash;
}

/* Original Pokemon battle sprite loader witnesses; the guest records them. */
void XgbaExpansionMonAttempt(u32 isFront, u32 species)
{
    if (isFront)
    {
        ++gXgbaExpansionProof.mon_front_attempts;
        gXgbaExpansionProof.mon_front_attempt_species = species;
    }
    else
    {
        ++gXgbaExpansionProof.mon_back_attempts;
        gXgbaExpansionProof.mon_back_attempt_species = species;
    }
}

static u32 XgbaExpansionMonWitnessHash(const void *dest, u32 bytes)
{
    const u8 *data = dest;
    u32 hash = 2166136261u;
    u32 i;
    for (i = 0; i < bytes; ++i)
        hash = (hash ^ data[i]) * 16777619u;
    return hash;
}

void XgbaExpansionMonTransfer(u32 isFront, u32 species, const void *dest, u32 bytes)
{
    u32 hash = XgbaExpansionMonWitnessHash(dest, bytes);
    u32 generation = XgbaExpansionPageGeneration();
    u32 resident = XgbaExpansionPageResidentBytes();
    if (isFront)
    {
        ++gXgbaExpansionProof.mon_front_transfers;
        gXgbaExpansionProof.mon_front_transfer_species = species;
        gXgbaExpansionProof.mon_front_transfer_bytes += bytes;
        gXgbaExpansionProof.mon_front_transfer_hash = hash;
        gXgbaExpansionProof.mon_front_transfer_generation = generation;
        gXgbaExpansionProof.mon_front_transfer_resident = resident;
    }
    else
    {
        ++gXgbaExpansionProof.mon_back_transfers;
        gXgbaExpansionProof.mon_back_transfer_species = species;
        gXgbaExpansionProof.mon_back_transfer_bytes += bytes;
        gXgbaExpansionProof.mon_back_transfer_hash = hash;
        gXgbaExpansionProof.mon_back_transfer_generation = generation;
        gXgbaExpansionProof.mon_back_transfer_resident = resident;
    }
}

void XgbaExpansionMonFallback(u32 isFront, u32 species, const void *dest, u32 bytes)
{
    u32 hash = XgbaExpansionMonWitnessHash(dest, bytes);
    if (isFront)
    {
        ++gXgbaExpansionProof.mon_front_fallback_count;
        gXgbaExpansionProof.mon_front_fallback_species = species;
        gXgbaExpansionProof.mon_front_fallback_bytes = bytes;
        gXgbaExpansionProof.mon_front_fallback_hash = hash;
    }
    else
    {
        ++gXgbaExpansionProof.mon_back_fallback_count;
        gXgbaExpansionProof.mon_back_fallback_species = species;
        gXgbaExpansionProof.mon_back_fallback_bytes = bytes;
        gXgbaExpansionProof.mon_back_fallback_hash = hash;
    }
}

static void XgbaExpansionProbeBoot(void)
{
    static const char resourceId[] = XGBA_EXPANSION_RESOURCE_ID;
    u32 got;

    gXgbaExpansionProof.magic = XGBA_EXPANSION_PROBE_MAGIC;
    gXgbaExpansionProof.build_marker = XGBA_EXPANSION_GAME_MARKER;
    gXgbaExpansionProof.state = 1u;
    gXgbaExpansionProof.received = 0u;
    gXgbaExpansionProof.valid = 0u;
    gXgbaExpansionProof.buffer_address = (u32)XGBA_EXPANSION_PAGE;
    gXgbaExpansionProof.main_loop_ticks = 0u;
    gXgbaExpansionProof.arena_capacity = XGBA_EXPANSION_PAGE_BYTES;
    gXgbaExpansionProof.heap_usable_bytes = XGBA_EXPANSION_HEAP_BYTES;
    gXgbaExpansionProof.page_generation = 0u;
    gXgbaExpansionProof.page_resident = 0u;

    got = XgbaExpansionPageAcquire(resourceId, XGBA_EXPANSION_PAGE_BYTES);
    gXgbaExpansionProof.received = got;
    gXgbaExpansionProof.valid = (got == XGBA_EXPANSION_PAGE_BYTES);
    gXgbaExpansionProof.state = 3u;

    /* Continue unmodified RHH game boot, even if the provider is disabled. */
}

static void XgbaExpansionProbeTick(void)
{
    ++gXgbaExpansionProof.main_loop_ticks;
}
