#!/usr/bin/env python3
"""Fail-closed, reversible source adapter for RHH pokeemerald-expansion.

A single upstream repository builds Emerald AND FireRed/LeafGreen as separate
targets. This adapter reuses XGBA's existing guest MMIO ABI instead of
pretending a vanilla Emerald binary patch is compatible with an expansion.

Initial gate: source boot bridge, not full external maps/graphics/gameplay.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
TARGETS = ("emerald", "firered", "leafgreen")
UPSTREAM = "https://github.com/rh-hideout/pokeemerald-expansion"
VALIDATED_RELEASE = "expansion/1.17.2"
VALIDATED_RELEASE_SHA = "79dd436920845ebc145577649de624f65298c209"
MGBA_PIN = "fd9dc5c2cbf234365068855851107e762fc6211b"

class ExpansionDrift(RuntimeError):
    """Refuse unsupported or already-patched source instead of guessing."""


def _one(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise ExpansionDrift(f"{label}: expected 1 source anchor, found {count}")
    return text.replace(old, new, 1)


def validate_source(source: Path, target: str) -> dict:
    if target not in TARGETS:
        raise ExpansionDrift(f"unsupported game target: {target!r}")
    makefile_path = source / "Makefile"
    main_path = source / "src/main.c"
    global_path = source / "include/global.h"
    if not all(p.is_file() for p in (makefile_path, main_path, global_path)):
        raise ExpansionDrift("not an intact pokeemerald-expansion source checkout")
    makefile = makefile_path.read_text(encoding="utf-8")
    normalized_makefile = " ".join(makefile.split())
    main = main_path.read_text(encoding="utf-8")
    required_make = (
        "GAME_VERSION ?= EMERALD",
        "GAME_VERSION := FIRERED",
        "GAME_VERSION := LEAFGREEN",
        "emerald: all",
        "firered: all",
        "leafgreen: all",
    )
    missing = [s for s in required_make if s not in normalized_makefile]
    if missing:
        raise ExpansionDrift(f"unsupported expansion build matrix: {missing}")
    if "XgbaExpansionProbeBoot" in main or "gXgbaExpansionProof" in main:
        raise ExpansionDrift("upstream main.c is already patched")
    for anchor in ("void AgbMain(void)\n{",
                   "    InitHeap(gHeap, HEAP_SIZE);",
                   "    ReadKeys();"):
        if main.count(anchor) != 1:
            raise ExpansionDrift(f"expansion main ABI drift at {anchor!r}")
    fieldmap_path = source / "src/fieldmap.c"
    battle_path = source / "src/battle_gfx_sfx_util.c"
    if not battle_path.is_file():
        raise ExpansionDrift("missing original battle graphics loader")
    battle = battle_path.read_text(encoding="utf-8")
    if battle.count("void DecompressTrainerFrontPic(enum TrainerPicID trainerPicId, enum BattlerId battler)") != 1 or battle.count("    DecompressDataWithHeaderWram(GetTrainerFrontPicData(trainerPicId), gMonSpritesGfxPtr->spritesGfx[position]);") != 1:
        raise ExpansionDrift("original trainer graphics loader ABI drift")
    if battle.count(POKEMON_LOAD_SIGNATURE) != 1 or battle.count(POKEMON_LOAD_CALL) != 1:
        raise ExpansionDrift("original Pokemon battle sprite loader ABI drift")
    if "XgbaExpansionTryTrainerPic" in battle or "XgbaExpansionTryMonPic" in battle:
        raise ExpansionDrift("upstream battle graphics loader already patched")
    if not (source / "src/load_save.c").is_file():
        raise ExpansionDrift("missing original save-block heap lifecycle")
    if not fieldmap_path.is_file():
        raise ExpansionDrift("missing original fieldmap.c")
    fieldmap = fieldmap_path.read_text(encoding="utf-8")
    for anchor in (
        "static inline u16 GetBorderBlockAt(int x, int y)",
        "    InitBackupMapLayoutData(mapLayout->map, mapLayout->width, mapLayout->height);",
        "static void CopyTilesetToVram(struct Tileset const *tileset, u16 numTiles, u16 offset)",
        "static void CopyTilesetToVramUsingHeap(struct Tileset const *tileset, u16 numTiles, u16 offset)",
    ):
        if fieldmap.count(anchor) != 1:
            raise ExpansionDrift(f"expansion fieldmap ABI drift at {anchor!r}")
    if "XgbaExpansionTryMapCopy" in fieldmap:
        raise ExpansionDrift("upstream fieldmap.c already patched")
    if "EWRAM_DATA" not in main:
        raise ExpansionDrift("missing expected expansion EWRAM declaration usage")
    return {
        "framework": "rh-hideout/pokeemerald-expansion",
        "target": target,
        "source_main_sha256": hashlib.sha256(main.encode()).hexdigest(),
        "guest_mmio_abi": 1,
        "source_anchors": 3,
        "runtime_gameplay_verified": False,
    }


def patched_fieldmap(original: str) -> str:
    """Integrate original RHH fieldmap and both tileset load entrypoints."""
    bridge_path = ROOT / "integration/expansion/xgba_expansion_fieldmap.inc"
    page_api = ROOT / "integration/expansion/xgba_expansion_page.h"
    bridge = bridge_path.read_text(encoding="utf-8").replace(
        "XGBA_EXPANSION_MAP_API_PLACEHOLDER", page_api.resolve().as_posix())
    # The reusable graphics lease owns buffers across the upstream BG DMA.
    # Include its allocator declarations explicitly, not transitively.
    bridge = '#include "malloc.h"\n' + bridge
    text = _one(original,
                "static inline u16 GetBorderBlockAt(int x, int y)",
                bridge + "\nstatic inline u16 GetBorderBlockAt(int x, int y)",
                "fieldmap declaration ABI")
    text = _one(text,
                "    InitBackupMapLayoutData(mapLayout->map, mapLayout->width, mapLayout->height);",
                "    XgbaExpansionBindOriginalMap(mapHeader);\n"
                "    InitBackupMapLayoutData(mapLayout->map, mapLayout->width, mapLayout->height);\n"
                "    {\n"
                "        bool8 xgbaMapUsed = XgbaExpansionTryMapCopy(mapLayout);\n"
                "        XgbaExpansionObserveMap(mapHeader, xgbaMapUsed);\n"
                "    }",
                "original map layout copy")
    for signature in (
        "static void CopyTilesetToVram(struct Tileset const *tileset, u16 numTiles, u16 offset)",
        "static void CopyTilesetToVramUsingHeap(struct Tileset const *tileset, u16 numTiles, u16 offset)",
    ):
        text = _one(text, signature + "\n{\n    if (tileset)",
                    signature + "\n{\n    if (XgbaExpansionTryTilesetCopy(tileset, numTiles, offset))\n"
                    "        return;\n    if (tileset)",
                    signature)
    return text


POKEMON_LOAD_SIGNATURE = "void BattleLoadMonSpriteGfx(struct Pokemon *mon, enum BattlerId battler)\n{"
POKEMON_LOAD_CALL = (
    "    HandleLoadSpecialPokePic(!IsOnPlayerSide(battler),\n"
    "                             gMonSpritesGfxPtr->spritesGfx[position],\n"
    "                             species, personalityValue);")


def patched_pokemon_graphics(original: str) -> str:
    """Route original species front/back tiles through the bounded page bridge.

    The original HandleLoadSpecialPokePic stays as the fallback; the palette and
    animation setup that follows it is untouched.
    """
    bridge_path = ROOT / "integration/expansion/xgba_expansion_pokemon_battle.inc"
    page_api = ROOT / "integration/expansion/xgba_expansion_page.h"
    if not bridge_path.is_file() or not page_api.is_file():
        raise ExpansionDrift("XGBA Pokemon battle bridge source unavailable")
    bridge = bridge_path.read_text(encoding="utf-8").replace(
        "XGBA_BATTLE_PAGE_API", page_api.resolve().as_posix())
    text = _one(original, POKEMON_LOAD_SIGNATURE, bridge + POKEMON_LOAD_SIGNATURE,
                "Pokemon sprite loader ABI")
    return _one(text, POKEMON_LOAD_CALL,
                "    XgbaExpansionMonAttempt(!IsOnPlayerSide(battler), species);\n"
                "    if (!XgbaExpansionTryMonPic(!IsOnPlayerSide(battler),\n"
                "                                gMonSpritesGfxPtr->spritesGfx[position], species))\n"
                "    {\n"
                "    " + POKEMON_LOAD_CALL.replace("\n", "\n    ") + "\n"
                "        XgbaExpansionNoteMonFallback(!IsOnPlayerSide(battler), species,\n"
                "                                     gMonSpritesGfxPtr->spritesGfx[position]);\n"
                "    }",
                "Pokemon graphics fallback")


def patched_battle_graphics(original: str) -> str:
    """Load raw trainer tiles into the existing battler-owned WRAM buffer."""
    page_api = ROOT / "integration/expansion/xgba_expansion_page.h"
    bridge = r'''
#include "XGBA_BATTLE_PAGE_API"
extern void XgbaExpansionTrainerTransfer(u32 id, const void *dest, u32 bytes);
extern void XgbaExpansionTrainerAttempt(u32 id);
static bool8 XgbaExpansionTryTrainerPic(u32 id, const u32 *original, void *dest)
{
    static const char hex[] = "0123456789abcdef";
    char resource[] = "rhh.trainer.0000";
    u32 bytes;
    const u8 *page;
    /* Battle graphics are a phase boundary: discard any stale field/map
     * MMIO residency before examining the trainer source. This also covers
     * unsupported trainer IDs and malformed source streams, which continue
     * through the original decompressor without carrying a live page. */
    XgbaExpansionPageRelease();
    /* Only admit the source-verified 64x64 4bpp trainer resources.
     * Other IDs must retain the original decompressor until their
     * graphics bindings and dimensions have been independently verified. */
    if (!original || !dest || (id != TRAINER_PIC_RED && id != TRAINER_PIC_LEAF
        && id != TRAINER_PIC_HIKER && id != TRAINER_PIC_HIKER_FRLG))
        return FALSE;
    /* The page lease is invalidated immediately after the synchronous copy.
     * Refuse any destination overlapping the leased tail of gHeap, even if
     * the caller changes sprite-buffer ownership in a future RHH release. */
    /* RHH's pinned trainer pictures use SMOL, not just legacy LZ77.
     * Admit only original ROM image streams; reject tilemaps and containers. */
    if ((u32)original < 0x08000000u || (u32)original > 0x0A000000u - 8u
        || ((u32)original & 3u))
        return FALSE;
    if (((const union CompressionHeader *)original)->smol.mode > ENCODE_BOTH_DELTA_SYMS
        || !IsCompressedData(original))
        return FALSE;
    bytes = GetDecompressedDataSize(original);
    if (bytes != 64u * 64u / 2u)
        return FALSE;
    /* Trainer tiles must land entirely in engine-owned EWRAM, never VRAM,
     * ROM, I/O or a transient page. Check the end without addition overflow. */
    if (bytes != 64u * 64u / 2u || bytes > MON_PIC_SIZE
        || bytes > XGBA_EXPANSION_PAGE_CAPACITY || ((u32)dest & 3u)
        || (u32)dest < 0x02000000u
        || (u32)dest > 0x02040000u - bytes)
        return FALSE;
    /* gHeap's final 16 KiB is permanently reserved for the MMIO lease.
     * Even a provider that returns a different resident page must never
     * let a trainer destination corrupt the allocator's protected tail. */
    {
        u32 leaseStart;
        u32 leaseEnd;
        u32 destStart = (u32)dest;
        /* Check heap capacity before subtracting the lease: computing the
         * address first can wrap on a smaller upstream heap. */
        if (HEAP_SIZE < XGBA_EXPANSION_PAGE_CAPACITY)
            return FALSE;
        leaseStart = (u32)gHeap + HEAP_SIZE - XGBA_EXPANSION_PAGE_CAPACITY;
        /* Validate the start before computing the end of the lease. */
        if (leaseStart < 0x02000000u
            || leaseStart > 0x02040000u - XGBA_EXPANSION_PAGE_CAPACITY)
            return FALSE;
        leaseEnd = leaseStart + XGBA_EXPANSION_PAGE_CAPACITY;
        if (destStart < leaseEnd && leaseStart < destStart + bytes)
            return FALSE;
    }
    for (u32 i = 0; i < 4; ++i)
        resource[sizeof(resource) - 2u - i] = hex[(id >> (4 * i)) & 15u];
    if (XgbaExpansionPageAcquire(resource, bytes) != bytes)
    {
        XgbaExpansionPageRelease();
        return FALSE;
    }
    page = XgbaExpansionPageData();
    /* CpuCopy32 requires a word-aligned resident source. Refuse malformed
     * provider addresses rather than copying through an unaligned pointer. */
    /* The page API contract binds residency to the reserved heap tail.
     * A stale or misdirected provider pointer must not be treated as an
     * authenticated graphics page, even when it points to valid EWRAM.
     * Never retain a source pointer after releasing this lease. */
    if (!page || ((u32)page & 3u)
        || (u32)page != (u32)gHeap + HEAP_SIZE - XGBA_EXPANSION_PAGE_CAPACITY
        || (u32)page < 0x02000000u
        || (u32)page > 0x02040000u - XGBA_EXPANSION_PAGE_CAPACITY
        || XgbaExpansionPageResidentBytes() != bytes)
    {
        XgbaExpansionPageRelease();
        return FALSE;
    }
    /* The leased page is available only after Acquire. Compare address
     * intervals using subtraction to avoid wraparound in dest + bytes. */
    if ((u32)dest >= (u32)page
        ? (u32)dest - (u32)page < XGBA_EXPANSION_PAGE_CAPACITY
        : (u32)page - (u32)dest < bytes)
    {
        XgbaExpansionPageRelease();
        return FALSE;
    }
    /* Do not report external success until the engine-owned destination
     * contains the entire original-source page.  A failed verification
     * releases the lease and lets the original decompressor restore tiles. */
    /* A nested provider request must not replace this lease while the
     * destination is being populated. Reject a changed generation and let
     * the original compressed graphics path recover. */
    u32 generation = XgbaExpansionPageGeneration();
    u32 sourceHash = 2166136261u;
    u32 destinationHash = 2166136261u;
    /* Hash the leased source BEFORE the transfer. Comparing only against
     * the page after copying can silently accept a provider that rewrites
     * the page in place without incrementing its generation. */
    for (u32 i = 0; i < bytes; ++i)
        sourceHash = (sourceHash ^ page[i]) * 16777619u;
    if (XgbaExpansionPageGeneration() != generation
        || XgbaExpansionPageData() != page
        || XgbaExpansionPageResidentBytes() != bytes)
    {
        XgbaExpansionPageRelease();
        return FALSE;
    }
    {
        /* Transfer in bounded synchronous chunks. An interrupt-driven page
         * replacement between chunks must never allow tiles from two
         * different provider generations into a successful sprite load.
         * The original decompressor repairs the destination on failure. */
        for (u32 offset = 0; offset < bytes; offset += 256u)
        {
            u32 chunk = bytes - offset;
            if (chunk > 256u)
                chunk = 256u;
            if (XgbaExpansionPageGeneration() != generation
                || XgbaExpansionPageData() != page
                || XgbaExpansionPageResidentBytes() != bytes)
            {
                XgbaExpansionPageRelease();
                return FALSE;
            }
            CpuCopy32(page + offset, (u8 *)dest + offset, chunk);
            /* A page replacement during CpuCopy32 invalidates the source
             * pointer immediately. Check the lease BEFORE dereferencing it
             * for chunk verification, not only after comparing bytes. */
            if (XgbaExpansionPageGeneration() != generation
                || XgbaExpansionPageData() != page
                || XgbaExpansionPageResidentBytes() != bytes)
            {
                XgbaExpansionPageRelease();
                return FALSE;
            }
            /* Check the completed chunk before proceeding to the next one.
             * This catches an in-place page rewrite or torn destination at
             * the first boundary, instead of copying further untrusted data.
             * A failed chunk returns to the original RHH decompressor. */
            for (u32 j = 0; j < chunk; ++j)
            {
                if (((const u8 *)dest)[offset + j] != page[offset + j])
                {
                    XgbaExpansionPageRelease();
                    return FALSE;
                }
            }
            if (XgbaExpansionPageGeneration() != generation
                || XgbaExpansionPageData() != page
                || XgbaExpansionPageResidentBytes() != bytes)
            {
                XgbaExpansionPageRelease();
                return FALSE;
            }
        }
    }
    for (u32 i = 0; i < bytes; ++i)
    {
        destinationHash = (destinationHash ^ ((const u8 *)dest)[i]) * 16777619u;
        if (((const u8 *)dest)[i] != page[i])
        {
            XgbaExpansionPageRelease();
            return FALSE;
        }
    }
    if (destinationHash != sourceHash)
    {
        XgbaExpansionPageRelease();
        return FALSE;
    }
    /* Rehash the provider page after the transfer as well. A host that
     * rewrites the leased bytes in place without advancing its generation
     * must never turn a torn page into a successful battle graphics load. */
    {
        u32 finalSourceHash = 2166136261u;
        for (u32 i = 0; i < bytes; ++i)
            finalSourceHash = (finalSourceHash ^ page[i]) * 16777619u;
        if (finalSourceHash != sourceHash)
        {
            XgbaExpansionPageRelease();
            return FALSE;
        }
    }
    /* A provider callback can invalidate the lease during verification too.
     * Check residency again before reporting a successful transfer. */
    if (XgbaExpansionPageGeneration() != generation
        || XgbaExpansionPageData() != page
        || XgbaExpansionPageResidentBytes() != bytes)
    {
        XgbaExpansionPageRelease();
        return FALSE;
    }
    XgbaExpansionPageRelease();
    /* A release must advance the lease generation. Otherwise a stale
     * resident pointer could be reused by a subsequent battle asset load.
     * Keep the original decompressor as the safe recovery path. */
    if (XgbaExpansionPageGeneration() == generation)
        return FALSE;
    /* A successful copy must not leave the shared 16-KiB lease live into
     * battle rendering. A broken release is a failed external transfer,
     * even when the destination bytes themselves remain intact. */
    if (XgbaExpansionPageResidentBytes() != 0u
        || XgbaExpansionPageData() != NULL)
        return FALSE;
    /* Releasing the MMIO lease must not alter engine-owned sprite tiles.
     * Check the destination again after release, before reporting success.
     * On a corrupt or aliased destination, the original decompressor runs. */
    {
        u32 releasedHash = 2166136261u;
        for (u32 i = 0; i < bytes; ++i)
            releasedHash = (releasedHash ^ ((const u8 *)dest)[i]) * 16777619u;
        if (releasedHash != destinationHash)
            return FALSE;
    }
    /* A witness can acquire and release another page without leaving any
     * resident bytes behind. Capture the released generation so even this
     * transient reentry invalidates the completed graphics transfer. */
    u32 releasedGeneration = XgbaExpansionPageGeneration();
    XgbaExpansionTrainerTransfer(id, dest, bytes);
    /* The transfer witness is observational, not a new owner of the shared
     * MMIO page. A reentrant witness may acquire another page or alter the
     * engine-owned destination; neither may escape into battle rendering. */
    if (XgbaExpansionPageGeneration() != releasedGeneration
        || XgbaExpansionPageResidentBytes() != 0u
        || XgbaExpansionPageData() != NULL)
    {
        XgbaExpansionPageRelease();
        return FALSE;
    }
    {
        u32 witnessedHash = 2166136261u;
        for (u32 i = 0; i < bytes; ++i)
            witnessedHash = (witnessedHash ^ ((const u8 *)dest)[i]) * 16777619u;
        if (witnessedHash != destinationHash)
            return FALSE;
    }
    return TRUE;
}
'''.replace("XGBA_BATTLE_PAGE_API", page_api.resolve().as_posix())
    signature = "void DecompressTrainerFrontPic(enum TrainerPicID trainerPicId, enum BattlerId battler)"
    fallback_note = r'''
extern void XgbaExpansionTrainerFallback(u32 id, const void *dest, u32 bytes);
/* Observe what the ORIGINAL decompressor produced, so the disabled build is
 * proven to emit the same authentic tiles as the external source. */
static void XgbaExpansionNoteTrainerFallback(u32 id, const u32 *original, const void *dest)
{
    u32 bytes;
    if (!original || !dest || (u32)original < 0x08000000u
        || (u32)original > 0x0A000000u - 8u || ((u32)original & 3u))
        return;
    if (((const union CompressionHeader *)original)->smol.mode > ENCODE_BOTH_DELTA_SYMS
        || !IsCompressedData(original))
        return;
    bytes = GetDecompressedDataSize(original);
    if (bytes == 64u * 64u / 2u)
        XgbaExpansionTrainerFallback(id, dest, bytes);
}
'''
    text = _one(original, signature, bridge + fallback_note + "\n" + signature, "trainer loader ABI")
    # Battle sprite allocation and teardown are authentic phase boundaries.
    # Do not retain a fieldmap/tileset lease into battle heap allocation, or
    # leave a trainer page resident when battle sprite data is freed.
    phase_entries = tuple(
        f"void {name}(void)\n{{"
        for name in ("AllocateBattleSpritesData", "FreeBattleSpritesData")
    )
    present = [entry in text for entry in phase_entries]
    if any(present) and not all(present):
        raise ExpansionDrift("incomplete battle sprite phase lifecycle")
    if all(present):
        # These entry points precede the trainer bridge include in upstream RHH.
        # Declare the page-release ABI before its first call, otherwise ARM GCC
        # rejects an implicit declaration (and the later header conflicts).
        text = _one(text, phase_entries[0],
                    "extern void XgbaExpansionPageRelease(void);\n" + phase_entries[0],
                    "battle lifecycle release declaration")
        for entry in phase_entries:
            text = _one(text, entry,
                        entry + "\n    XgbaExpansionPageRelease();",
                        "battle sprite phase lease boundary")
    # The actual tile buffer has its own lifetime, independent of the
    # BattleSpriteData metadata. Invalidate the page before allocation/free,
    # including null teardown and paths that free the two objects in reverse.
    mon_entries = tuple(
        f"void {name}(void)\n{{"
        for name in ("AllocateMonSpritesGfx", "FreeMonSpritesGfx")
    )
    mon_present = [entry in text for entry in mon_entries]
    if any(mon_present) and not all(mon_present):
        raise ExpansionDrift("incomplete Pokemon sprite buffer lifecycle")
    if all(mon_present):
        text = _one(text, mon_entries[0],
                    "extern void XgbaExpansionPageRelease(void);\n" + mon_entries[0],
                    "Pokemon buffer lifecycle release declaration")
        for entry in mon_entries:
            text = _one(text, entry,
                        entry + "\n    XgbaExpansionPageRelease();",
                        "Pokemon sprite buffer lease boundary")
    call = "    DecompressDataWithHeaderWram(GetTrainerFrontPicData(trainerPicId), gMonSpritesGfxPtr->spritesGfx[position]);"
    return _one(text, call,
                "    XgbaExpansionTrainerAttempt(trainerPicId);\n"
                "    if (!XgbaExpansionTryTrainerPic(trainerPicId, GetTrainerFrontPicData(trainerPicId), gMonSpritesGfxPtr->spritesGfx[position]))\n"
                "    {\n    " + call + "\n"
                "        XgbaExpansionNoteTrainerFallback(trainerPicId, GetTrainerFrontPicData(trainerPicId), gMonSpritesGfxPtr->spritesGfx[position]);\n"
                "    }",
                "trainer graphics fallback")


def patched_save_heap(original: str) -> str:
    """Keep the external page outside the original save-block heap reset.

    RHH MoveSaveBlocks_ResetHeap restores HEAP_SIZE after save relocation.
    That would re-expose the 16-KiB leased tail to the game's allocator.
    """
    return _one(original,
                "    InitHeap(gHeap, HEAP_SIZE);",
                "    InitHeap(gHeap, HEAP_SIZE - 0x4000u);",
                "save relocation heap lease")


def patched_overworld(original: str, trainer_battle: bool = False, *,
                      flash_probe: bool = False) -> str:
    """Test-only direct new-game entry followed by unmodified overworld input."""
    if flash_probe and not trainer_battle:
        raise ExpansionDrift("native Flash probe needs the trainer battle fixture")
    field_battle_tick = ""
    if flash_probe:
        field_battle_tick = ("    if (!XgbaExpansionFlashContinuedField())\n"
                             "        XgbaExpansionTrainerBattleTick();\n")
    elif trainer_battle:
        field_battle_tick = "    XgbaExpansionTrainerBattleTick();\n"
    test_start = """    XgbaExpansionLiveStage(2u);
    NewGameInitData();
    XgbaExpansionLiveStage(3u);
    /* RHH XGBA playable test: real new-game state, no intro or scripted truck.
     * Preserve all map events, NPCs, scripts and original map/tileset IDs. */
    if (IS_FRLG)
    {
        /* Test fixture: establish the starter prerequisite through the
         * engine's normal scripted gift API before approaching Oak's exit.
         * Do not disable map scripts or force the Route 1 transition. */
        ScriptGiveMon(SPECIES_BULBASAUR, 5, ITEM_NONE);
        FlagSet(FLAG_SYS_POKEMON_GET);
        /* Pinned PalletTown_Frlg/map.json gates both north exit triggers
         * on Oak scene 0, not FLAG_SYS_POKEMON_GET. Scene 1 is the
         * original post-Oak escort state (PalletTown_Frlg/scripts.inc). */
        VarSet(VAR_MAP_SCENE_PALLET_TOWN_OAK, 1);
        FlagSet(FLAG_HIDE_OAK_IN_PALLET_TOWN);
        VarSet(VAR_MAP_SCENE_PALLET_TOWN_PROFESSOR_OAKS_LAB, 4);
        FlagSet(FLAG_BEAT_RIVAL_IN_OAKS_LAB);
        SetWarpDestination(MAP_GROUP(MAP_PALLET_TOWN),
                           MAP_NUM(MAP_PALLET_TOWN), WARP_ID_NONE, 11, 4);
    }
    else
    {
        VarSet(VAR_LITTLEROOT_TOWN_STATE, 4);
        VarSet(VAR_ROUTE101_STATE, 3);
        SetWarpDestination(MAP_GROUP(MAP_LITTLEROOT_TOWN),
                           MAP_NUM(MAP_LITTLEROOT_TOWN), WARP_ID_NONE, 10, 4);
    }
    WarpIntoMap();
    XgbaExpansionLiveStage(4u);
    ResetInitialPlayerAvatarState();"""
    text = _one(original,
                "    NewGameInitData();\n    ResetInitialPlayerAvatarState();",
                test_start, "authentic new-game-to-overworld transition")
    text = _one(text,
                "    gFieldCallback2 = NULL;\n    DoMapLoadLoop(&gMain.state);",
                "    gFieldCallback = FieldCB_WarpExitFadeFromBlack;\n"
                "    gFieldCallback2 = NULL;\n"
                "    XgbaExpansionLiveStage(5u);\n"
                "    DoMapLoadLoop(&gMain.state);\n"
                "    XgbaExpansionLiveStage(6u);",
                "original field callback")
    text = _one(text,
                "void CB2_Overworld(void)\n{\n    bool32 fading = (gPaletteFade.active != 0);\n",
                "void CB2_Overworld(void)\n{\n    bool32 fading = (gPaletteFade.active != 0);\n",
                "overworld callback entry")
    text = _one(text,
                "    OverworldBasic();\n    if (fading)\n",
                "    OverworldBasic();\n"
                "    XgbaExpansionGraphicsPoll();\n"
                "    XgbaExpansionLiveTick(gMapHeader.mapLayoutId,\n"
                "        gSaveBlock1Ptr->pos.x, gSaveBlock1Ptr->pos.y);\n"
                + field_battle_tick +
                "    if (fading)\n",
                "actual overworld movement callback")
    text = _one(text,
                "void CB2_NewGame(void)\n{",
                "extern void XgbaExpansionLiveStage(u32 stage);\n"
                "void CB2_NewGame(void)\n{",
                "native source new-game stage declaration")
    return _one(text,
                "void CB2_Overworld(void)\n{",
                "extern void XgbaExpansionGraphicsPoll(void);\n"
                "extern void XgbaExpansionLiveTick(u32 layout, s32 x, s32 y);\n"
                + ("extern void XgbaExpansionTrainerBattleTick(void);\n" if trainer_battle else "")
                + ("extern bool8 XgbaExpansionFlashContinuedField(void);\n" if flash_probe else "") +
                "void CB2_Overworld(void)\n{",
                "external witness declaration")


def patched_main(original: str, header: Path, probe: str, *, map_smoke: bool = False,
                 overworld_play: bool = False, trainer_battle: bool = False,
                 flash_probe: bool = False) -> str:
    if trainer_battle and (map_smoke or not overworld_play):
        raise ExpansionDrift("trainer battle needs the original field flow and no map smoke")
    if flash_probe and not trainer_battle:
        raise ExpansionDrift("native Flash probe needs the trainer battle fixture")
    header_name = header.resolve().as_posix()
    if '"' in header_name or "\n" in header_name:
        raise ExpansionDrift("unsafe header path")
    if probe.count("__XGBA_SHARED_GUEST__") != 1 or probe.count("__XGBA_PAGE_API__") != 1:
        raise ExpansionDrift("XGBA source ABI include drift")
    page_api = ROOT / "integration/expansion/xgba_expansion_page.h"
    if not page_api.is_file():
        raise ExpansionDrift("XGBA expansion page ABI header missing")
    page_api_name = page_api.resolve().as_posix()
    if '"' in page_api_name or "\n" in page_api_name:
        raise ExpansionDrift("unsafe page API header path")
    probe = (probe.replace("__XGBA_SHARED_GUEST__", header_name)
                  .replace("__XGBA_PAGE_API__", page_api_name))
    if trainer_battle:
        battle_inc = ROOT / "integration/expansion/xgba_expansion_trainer_battle.inc"
        if not battle_inc.is_file():
            raise ExpansionDrift("XGBA trainer battle entry source unavailable")
        probe += "\n" + battle_inc.read_text(encoding="utf-8")
    if flash_probe:
        flash_inc = ROOT / "integration/expansion/xgba_expansion_flash_probe.inc"
        if not flash_inc.is_file():
            raise ExpansionDrift("XGBA Flash fixture source unavailable")
        probe += "\n" + flash_inc.read_text(encoding="utf-8")
    text = _one(original,
                "void AgbMain(void)\n{",
                probe + "\nextern void XgbaExpansionGraphicsPoll(void);\nvoid AgbMain(void)\n{",
                "game boot function")
    boot = ("    InitHeap(gHeap, XGBA_EXPANSION_HEAP_BYTES);\n"
            "    XgbaExpansionProbeBoot();")
    if map_smoke:
        boot += ("\n    XgbaExpansionNativeMapTileSmoke();"
                 " /* explicit native source-loader test only */")
    if overworld_play:
        boot += ("\n    XgbaExpansionLiveStage(1u);"
                 " /* gameplay callback is scheduled after boot initialization */")
    text = _one(text,
                "    InitHeap(gHeap, HEAP_SIZE);",
                boot,
                "post-heap initialization")
    tick = "    XgbaExpansionProbeTick();\n    XgbaExpansionGraphicsPoll();\n"
    if trainer_battle:
        tick += "    XgbaExpansionTrainerBattleWitness();\n"
        tick += "    XgbaExpansionPokemonBattleWitness();\n"
    tick += "    ReadKeys();"
    if flash_probe:
        tick += ("\n    { static bool8 sXgbaFlashBooted = FALSE;"
                 "\n      if (!sXgbaFlashBooted) {"
                 "\n        sXgbaFlashBooted = TRUE;"
                 "\n        XgbaExpansionFlashBoot();"
                 "\n      }"
                 "\n    }"
                 "\n    XgbaExpansionFlashFieldTick();")
    elif overworld_play:
        # AgbMain continues configuring callbacks after InitHeap. Scheduling
        # CB2_NewGame there can be overwritten by subsequent boot setup.
        # Initialize save-block pointers before NewGameInitData: pinned RHH
        # InitMainCallbacks initializes only SaveBlock2/Storage, while
        # gSaveBlock1Ptr remains NULL until SetSaveBlocksPointers().
        # Install the callback once after this prerequisite.
        tick += ("\n    { static bool8 sXgbaNewGameScheduled = FALSE;"
                 "\n      if (!sXgbaNewGameScheduled) {"
                 "\n        sXgbaNewGameScheduled = TRUE;"
                 "\n        SetSaveBlocksPointers(0);"
                 "\n        /* FRLG normally receives a terminated rival name from the intro. */"
                 "\n#if defined(FIRERED) || defined(LEAFGREEN)" 
                 "\n        gSaveBlock1Ptr->rivalName[0] = EOS;"
                 "\n#endif"
                 "\n        SetMainCallback2(CB2_NewGame);"
                 "\n      }\n    }")
    text = _one(text,
                "    ReadKeys();",
                tick,
                "normal game loop")
    return text


def patched_fly_ui_witness(original: str) -> str:
    """Record real Fly menu confirmation and dispatch without changing either."""
    anchor = "static void CB_HandleFlyMapInput(void)\n{"
    declaration = (
        "EWRAM_DATA volatile u32 gXgbaFlyMenuConfirms = 0;\n"
        "EWRAM_DATA volatile u32 gXgbaFlyWarpDispatches = 0;\n"
        "EWRAM_DATA volatile u32 gXgbaFlyConfirmedMapSection = 0;\n\n"
    )
    text = _one(original, anchor, declaration + anchor, "native Fly menu callback")
    confirm = "                sFlyMap->choseFlyLocation = TRUE;"
    text = _one(text, confirm,
                "                gXgbaFlyMenuConfirms++;\n"
                "                gXgbaFlyConfirmedMapSection = sFlyMap->regionMap.mapSecId;\n"
                + confirm, "native Fly A-button confirmation")
    dispatch = "                SetFlyDestination(tempRegionMap);"
    return _one(text, dispatch,
                dispatch + "\n                gXgbaFlyWarpDispatches++;",
                "native Fly warp dispatch")


def patched_native_warp_grid(script: str) -> str:
    helper = (ROOT / "integration/expansion/xgba_native_warp_grid_guard.inc").read_text(encoding="utf-8")
    script = _one(script, '#include "global.h"', '#include "global.h"\n#include "constants/script_commands.h"', "native warp opcode enum")
    anchor = "bool8 ScrCmd_warp(struct ScriptContext *ctx)"
    head, found, body = script.partition(anchor)
    if not found:
        raise ExpansionDrift("pinned native scripted warp missing")
    before_effect = "    Script_RequestEffects(SCREFF_V1 | SCREFF_SAVE | SCREFF_HARDWARE);"
    before, found, after = body.partition(before_effect)
    if not found or "SetWarpDestination" in before or "u16 y = VarGet(ScriptReadHalfword(ctx));" not in before:
        raise ExpansionDrift("pinned scripted warp argument order drifted")
    guarded = """    if (!XgbaNativeWarpGridFits(Overworld_GetMapHeaderByGroupAndId(mapGroup, mapNum)->mapLayout))
    {
        /* Refused warp will not complete the stock immediate waitstate. */
        if (*ctx->scriptPtr == SCR_OP_WAITSTATE)
            ++ctx->scriptPtr;
        return FALSE;
    }

"""
    return head + helper + "\n" + anchor + before + guarded + before_effect + after


@contextmanager
def patched_source(source: Path, target: str, *, map_smoke: bool = False,
                   overworld_play: bool = False, trainer_battle: bool = False,
                   flash_probe: bool = False, fly_ui_witness: bool = False, warp_grid_guard: bool = False):
    """Apply only during build; reliably restore upstream source afterwards."""
    if map_smoke and overworld_play:
        raise ExpansionDrift("native map smoke and playable overworld are mutually exclusive")
    if trainer_battle and (map_smoke or overworld_play):
        raise ExpansionDrift("native trainer battle is exclusive of map smoke and overworld play")
    if fly_ui_witness and not (trainer_battle or overworld_play):
        raise ExpansionDrift("Fly UI witness requires a native overworld fixture")
    if flash_probe and not trainer_battle:
        raise ExpansionDrift("Flash probe requires the trainer battle fixture")
    # Every native trainer battle fixture carries the original-save witness so
    # accumulated acceptance can cold-restart from the same build on any target.
    flash_probe = flash_probe or trainer_battle
    field_flow = overworld_play or trainer_battle
    report = validate_source(source, target)
    path = source / "src/main.c"
    fieldmap_path = source / "src/fieldmap.c"
    overworld_path = source / "src/overworld.c"
    save_heap_path = source / "src/load_save.c"
    battle_path = source / "src/battle_gfx_sfx_util.c"
    if not battle_path.is_file():
        raise ExpansionDrift("pinned RHH battle graphics loader missing")
    battle_before = battle_path.read_text(encoding="utf-8")
    battle_after = patched_pokemon_graphics(patched_battle_graphics(battle_before))
    save_heap_before = save_heap_path.read_text(encoding="utf-8")
    before = path.read_text(encoding="utf-8")
    fieldmap_before = fieldmap_path.read_text(encoding="utf-8")
    overworld_before = overworld_path.read_text(encoding="utf-8") if field_flow else None
    header = ROOT / "integration/fire_red/xgba_guest.h"
    probe_path = ROOT / "integration/expansion/xgba_expansion_probe.inc"
    if not header.is_file() or not probe_path.is_file():
        raise ExpansionDrift("XGBA shared ABI/probe source unavailable")
    after = patched_main(before, header, probe_path.read_text(encoding="utf-8"),
                         map_smoke=map_smoke, overworld_play=field_flow,
                         trainer_battle=trainer_battle, flash_probe=flash_probe)
    fieldmap_after = patched_fieldmap(fieldmap_before)
    save_heap_after = patched_save_heap(save_heap_before)
    overworld_after = (patched_overworld(overworld_before, trainer_battle=trainer_battle,
                                         flash_probe=flash_probe)
                       if field_flow else None)
    region_map_path = source / "src/region_map.c"
    if fly_ui_witness and not region_map_path.is_file():
        raise ExpansionDrift("Fly UI witness requires pinned src/region_map.c")
    fly_before = region_map_path.read_text(encoding="utf-8") if fly_ui_witness else None
    fly_after = patched_fly_ui_witness(fly_before) if fly_before is not None else None
    script_path = source / "src/scrcmd.c"
    script_before = script_path.read_text(encoding="utf-8") if warp_grid_guard else None
    script_after = patched_native_warp_grid(script_before) if script_before is not None else None
    try:
        if script_after is not None:
            script_path.write_text(script_after, encoding="utf-8")
        if fly_after is not None:
            region_map_path.write_text(fly_after, encoding="utf-8")
        path.write_text(after, encoding="utf-8")
        fieldmap_path.write_text(fieldmap_after, encoding="utf-8")
        save_heap_path.write_text(save_heap_after, encoding="utf-8")
        if battle_after is not None:
            battle_path.write_text(battle_after, encoding="utf-8")
        if field_flow:
            overworld_path.write_text(overworld_after, encoding="utf-8")
        yield report
    finally:
        if script_before is not None:
            script_path.write_text(script_before, encoding="utf-8")
        if fly_before is not None:
            region_map_path.write_text(fly_before, encoding="utf-8")
        path.write_text(before, encoding="utf-8")
        fieldmap_path.write_text(fieldmap_before, encoding="utf-8")
        save_heap_path.write_text(save_heap_before, encoding="utf-8")
        if battle_before is not None:
            battle_path.write_text(battle_before, encoding="utf-8")
        if field_flow:
            overworld_path.write_text(overworld_before, encoding="utf-8")


def require_release_tag(source: Path, tag: str) -> str:
    sha = subprocess.check_output(
        ["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    tags = subprocess.check_output(
        ["git", "-C", str(source), "tag", "--points-at", "HEAD"], text=True)
    if tag not in tags.splitlines():
        raise ExpansionDrift(f"source HEAD {sha} is not tagged {tag}")
    if tag == VALIDATED_RELEASE and sha != VALIDATED_RELEASE_SHA:
        raise ExpansionDrift(f"release tag {tag} moved to unexpected commit {sha}")
    return sha


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--target", choices=TARGETS, required=True)
    p.add_argument("--map-smoke", action="store_true",
                   help="opt-in actual original map and tileset loader test at boot")
    p.add_argument("--overworld-play", action="store_true",
                   help="opt-in real game new-game callback and physical mGBA D-pad test")
    p.add_argument("--trainer-battle", action="store_true",
                   help="opt-in original-engine trainer battle entered from the real overworld")
    p.add_argument("--flash-probe", action="store_true",
                   help="guest Flash witness; implied by --trainer-battle (requires it)")
    p.add_argument("--fly-ui-witness", action="store_true",
                   help="record real Fly menu confirmation and warp dispatch (requires a native overworld fixture)")
    p.add_argument("--rocket-fixture", action="store_true",
                   help="build the opt-in authored Rocket Camp source overlay")
    p.add_argument("--native-warp-grid-guard", action="store_true",
                   help="opt-in early padded grid check for pinned Emerald scripted warp")
    p.add_argument("--build", action="store_true",
                   help="build the temporary patched upstream source")
    p.add_argument("--require-tag", default=None,
                   help="fail closed unless HEAD carries this exact tag")
    args = p.parse_args()
    if args.native_warp_grid_guard and (not args.build or args.target != "emerald"):
        p.error("--native-warp-grid-guard requires --build and pinned Emerald target")
    if args.flash_probe and not args.trainer_battle:
        p.error("--flash-probe requires --trainer-battle")
    if args.fly_ui_witness and not (args.trainer_battle or args.overworld_play):
        p.error("--fly-ui-witness requires --overworld-play or --trainer-battle")
    if args.rocket_fixture and not (args.build and args.fly_ui_witness):
        p.error("--rocket-fixture requires --build and --fly-ui-witness")
    source = args.source.resolve()
    report = validate_source(source, args.target)
    # Compiled adapters depend on exact RHH source anchors and structures.
    # Refuse an unpinned checkout even when the caller omits --require-tag.
    # Read-only source inspection remains available without a Git checkout.
    required_tag = args.require_tag or (VALIDATED_RELEASE if args.build else None)
    if required_tag:
        if required_tag != VALIDATED_RELEASE:
            raise ExpansionDrift(f"unsupported expansion release: {required_tag}")
        report["upstream_head"] = require_release_tag(source, required_tag)
        report["release_tag"] = required_tag
    report["map_smoke_requested"] = bool(args.map_smoke)
    report["overworld_play_requested"] = bool(args.overworld_play)
    report["trainer_battle_requested"] = bool(args.trainer_battle)
    report["flash_probe_requested"] = bool(args.flash_probe)
    report["fly_ui_witness_requested"] = bool(args.fly_ui_witness)
    report["native_warp_grid_guard_requested"] = bool(args.native_warp_grid_guard)
    if args.build:
        with patched_source(source, args.target, map_smoke=args.map_smoke,
                            overworld_play=args.overworld_play,
                            trainer_battle=args.trainer_battle, flash_probe=args.flash_probe,
                            fly_ui_witness=args.fly_ui_witness,
                            warp_grid_guard=args.native_warp_grid_guard):
            if args.rocket_fixture:
                from xgba_expansion_rocket_fixture import (fix_fly_icon_lifetime, fly_prerequisites,
                                                               fly_routes, load_rocket_external_palette, object_reload_observers, overlay,
                                                               rocket_observers, travel_observers)
                with overlay(source, args.target) as camp:
                    fly_path = source / "src/region_map.c"
                    witnessed = fly_path.read_text(encoding="utf-8")
                    routed = fix_fly_icon_lifetime(fly_routes(witnessed, camp))
                    field_path = source / "src/overworld.c"
                    field_before = field_path.read_text(encoding="utf-8")
                    seeded = rocket_observers(fly_prerequisites(field_before), args.target)
                    effect_path = source / "src/field_effect.c"
                    effect_before = effect_path.read_text(encoding="utf-8")
                    effects = travel_observers(effect_before)
                    object_path = source / "src/event_object_movement.c"
                    object_before = object_path.read_text(encoding="utf-8")
                    object_after = object_reload_observers(object_before)
                    save_sources = {}
                    if args.target == "emerald":
                        object_after = load_rocket_external_palette(object_after)
                        from xgba_rocket_save_ui_witness import (observe_native_continue,
                            observe_native_save, preserve_stock_cold_boot, protect_page_during_title)
                        for name, transform in (
                            ("start_menu.c", observe_native_save),
                            ("main_menu.c", observe_native_continue),
                            ("main.c", preserve_stock_cold_boot),
                            ("intro.c", protect_page_during_title),
                        ):
                            sp = source / "src" / name
                            st = sp.read_text(encoding="utf-8")
                            save_sources[sp] = (st, transform(st))
                    try:
                        for sp, (_, updated) in save_sources.items():
                            sp.write_text(updated, encoding="utf-8")
                        object_path.write_text(object_after, encoding="utf-8")
                        effect_path.write_text(effects, encoding="utf-8")
                        field_path.write_text(seeded, encoding="utf-8")
                        fly_path.write_text(routed, encoding="utf-8")
                        subprocess.run(["make", args.target, "-j2"], cwd=source, check=True)
                    finally:
                        fly_path.write_text(witnessed, encoding="utf-8")
                        field_path.write_text(field_before, encoding="utf-8")
                        effect_path.write_text(effect_before, encoding="utf-8")
                        object_path.write_text(object_before, encoding="utf-8")
                        for sp, (prior, _) in save_sources.items():
                            sp.write_text(prior, encoding="utf-8")
                    report["rocket_fixture"] = {"layout_id": camp.layout_id,
                                                "map_id": [camp.map_group, camp.map_number],
                                                "resource_id": camp.resource_id,
                                                "map_sha256": camp.page_sha256}
            else:
                subprocess.run(["make", args.target, "-j2"], cwd=source, check=True)
        report["source_build_passed"] = True
    else:
        report["source_build_passed"] = False
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
