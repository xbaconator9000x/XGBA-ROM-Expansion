"""Compiled guest-logic regression; deliberately not mGBA Flash acceptance."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import xgba_expansion_source_adapter as adapter


class FlashProbeTests(unittest.TestCase):
    def test_missing_battle_fixture_fails_and_trainer_battle_implies_flash_on_every_target(self):
        for target in adapter.TARGETS:
            with self.subTest(target=target), self.assertRaisesRegex(adapter.ExpansionDrift, "requires the trainer"):
                with adapter.patched_source(Path("not-present"), target,
                                            trainer_battle=False, flash_probe=True):
                    self.fail("A Flash probe without the battle fixture entered the patch context")
        header = ROOT / "integration/fire_red/xgba_guest.h"
        self.assertIn("XgbaExpansionFlashBoot", adapter.patched_main(
            "void AgbMain(void)\n{\n    InitHeap(gHeap, HEAP_SIZE);\n    ReadKeys();\n",
            header, (ROOT / "integration/expansion/xgba_expansion_probe.inc").read_text(),
            overworld_play=True, trainer_battle=True, flash_probe=True))
        source = (ROOT / "tools/xgba_expansion_source_adapter.py").read_text()
        self.assertIn("flash_probe = flash_probe or trainer_battle", source)

    def test_compiled_guest_gate_original_calls_and_proof_transitions(self):
        guest = ROOT / "integration/expansion/xgba_expansion_flash_probe.inc"
        code = r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define IS_FRLG 0
typedef uint8_t u8, bool8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int32_t s32;
#define TRUE 1
#define FALSE 0
#define EWRAM_DATA
#define SAVE_NORMAL 0
#define SAVE_OVERWRITE_DIFFERENT_FILE 7
#define SAVE_STATUS_EMPTY 0
#define SAVE_STATUS_OK 1
#define SAVE_STATUS_CORRUPT 2
#define SAVE_STATUS_ERROR 255
#define SELECT_BUTTON 4
#define B_TRAINER_PLAYER 0
#define PARTY_SIZE 6
#define GAME_STAT_SAVED_GAME 0
enum { MON_DATA_PERSONALITY, MON_DATA_SPECIES, MON_DATA_LEVEL };
struct Pokemon { u32 identity[3]; };
static struct Pokemon gParties[1][PARTY_SIZE];
static u8 gPartiesCount[1];
static struct SaveBlock {
    struct { u8 mapGroup, mapNum; } location;
    struct { s32 x, y; } pos;
    u8 flags[8];
    u16 vars[4];
} sb, *gSaveBlock1Ptr = &sb;
static struct { u32 mapLayoutId; } gMapHeader;
static struct { u32 active; } gPaletteFade;
static struct { u32 battle_exit_count, pressure_passes, resume_map_state; } gXgbaExpansionProof;
static struct { void (*callback2)(void); u32 newKeys; } gMain;
static u8 status, write_status, gDifferentSaveFile, stage, requests, script, controls, stats, paused;
static void CB2_Overworld(void) {}
static void CB2_NewGame(void) {}
static void CB2_ContinueSavedGame(void) {}
static void SetMainCallback2(void (*p)(void)) { gMain.callback2 = p; }
static void Save_ResetSaveCounters(void) { assert(stage++ == 0); }
static u32 GetSaveBlocksPointersBaseOffset(void) { assert(stage++ == 1); return 42; }
static void SetSaveBlocksPointers(u32 ofs) { assert(stage++ == 2 && ofs == 42); }
static u8 LoadGameSave(u8 type) { assert(stage++ == 3 && type == SAVE_NORMAL); return status; }
static u8 TrySavingData(u8 type) {
    assert(type == (gDifferentSaveFile ? SAVE_OVERWRITE_DIFFERENT_FILE : SAVE_NORMAL));
    assert(stats == 1 && paused == 1); // original SaveDoSaveCallback bookkeeping first
    ++requests;
    return write_status;
}
static void IncrementGameStat(u8 index) { assert(index == GAME_STAT_SAVED_GAME); ++stats; }
static void PausePyramidChallenge(void) { assert(stats == 1); ++paused; }
static u32 GetMonData(struct Pokemon *p, unsigned n) { return p->identity[n]; }
static u8 ScriptContext_IsEnabled(void) { return script; }
static u8 ArePlayerFieldControlsLocked(void) { return controls; }
''' + f'\n#include "{guest.as_posix()}"\n' + r'''
static void boot(u8 result)
{
    memset((void *)&gXgbaExpansionFlashProof, 0, sizeof gXgbaExpansionFlashProof);
    status = result; stage = 0; gMain.callback2 = NULL;
    XgbaExpansionFlashBoot();
    assert(stage == 4 && gXgbaExpansionFlashProof.magic == XGBA_EXPANSION_FLASH_MAGIC);
    assert(gXgbaExpansionFlashProof.load_result == result);
}
int main(void)
{
    boot(SAVE_STATUS_CORRUPT);
    assert(!gMain.callback2 && gXgbaExpansionFlashProof.state == XGBA_FLASH_FAILED);
    boot(SAVE_STATUS_ERROR);
    assert(!gMain.callback2 && gXgbaExpansionFlashProof.state == XGBA_FLASH_FAILED);
    boot(SAVE_STATUS_EMPTY);
    assert(gMain.callback2 == CB2_NewGame && gXgbaExpansionFlashProof.state == XGBA_FLASH_NEW_GAME);
    gMain.callback2=CB2_Overworld; gMain.newKeys=SELECT_BUTTON;
    assert(!XgbaExpansionFlashFieldTick() && !requests);
    gXgbaExpansionProof.battle_exit_count=3;
    gXgbaExpansionProof.pressure_passes=2;
    gXgbaExpansionProof.resume_map_state=2;
    assert(!XgbaExpansionFlashFieldTick() && !requests); // no party
    gPartiesCount[0]=1;
    gParties[0][0]=(struct Pokemon){{0xD123B55E, 1, 100}};
    sb=(struct SaveBlock){{4,7},{10,19},{0,0x10,0,0,0,0,0,0x80},{0,5,0,0}};
    gMapHeader.mapLayoutId=13;
    controls=1;
    assert(!XgbaExpansionFlashFieldTick() && !requests);
    controls=0;
    script=1;
    assert(!XgbaExpansionFlashFieldTick() && !requests);
    script=0;
    gPaletteFade.active=1;
    assert(!XgbaExpansionFlashFieldTick() && !requests);
    gPaletteFade.active=0;
    gMain.newKeys=0;
    assert(!XgbaExpansionFlashFieldTick() && !requests);
    gMain.newKeys=SELECT_BUTTON;
    write_status=SAVE_STATUS_OK; gDifferentSaveFile=TRUE;
    assert(XgbaExpansionFlashFieldTick() && requests == 1 && !gDifferentSaveFile);
    assert(gXgbaExpansionFlashProof.state == XGBA_FLASH_WRITTEN);
    assert(gXgbaExpansionFlashProof.write_requests == 1 && gXgbaExpansionFlashProof.post_battle);
    assert(!(gMain.newKeys & SELECT_BUTTON));
    assert(gXgbaExpansionFlashProof.save_type == SAVE_OVERWRITE_DIFFERENT_FILE);
    assert(gXgbaExpansionFlashProof.group == 4 && gXgbaExpansionFlashProof.map == 7);
    assert(gXgbaExpansionFlashProof.x == 10 && gXgbaExpansionFlashProof.y == 19);
    u32 flags = gXgbaExpansionFlashProof.field_flags;
    assert(gXgbaExpansionFlashProof.layout == 13 && flags);
    assert(!XgbaExpansionFlashFieldTick() && requests == 1);
    u32 party = gXgbaExpansionFlashProof.party_identity;
    boot(SAVE_STATUS_OK);
    assert(gMain.callback2 == CB2_ContinueSavedGame);
    assert(gXgbaExpansionFlashProof.field_flags == flags); // loaded flags and vars, pre-continue
    sb.flags[0] = 1; // continue-time map scripts may touch flags afterwards
    assert(XgbaExpansionFlashFieldTick() && !gXgbaExpansionFlashProof.post_continue_field);
    gMain.callback2=CB2_Overworld;
    assert(XgbaExpansionFlashFieldTick() && gXgbaExpansionFlashProof.post_continue_field == 1);
    assert(gXgbaExpansionFlashProof.party_identity == party && requests == 1);
    assert(gXgbaExpansionFlashProof.field_flags == flags);
    assert(gXgbaExpansionFlashProof.write_requests == 0 && gXgbaExpansionFlashProof.post_battle == 0);
    sb.pos.x = 99;
    assert(XgbaExpansionFlashFieldTick() && gXgbaExpansionFlashProof.x == 10); // latch
    sb.flags[0] = 0; sb.vars[1] = 6; // changed vars must change a fresh snapshot
    boot(SAVE_STATUS_EMPTY);
    gMain.callback2=CB2_Overworld; gMain.newKeys=SELECT_BUTTON; write_status=SAVE_STATUS_ERROR;
    stats = paused = 0;
    assert(XgbaExpansionFlashFieldTick() && requests == 2);
    assert(gXgbaExpansionFlashProof.field_flags != flags);
    assert(gXgbaExpansionFlashProof.state == XGBA_FLASH_FAILED);
    assert(!XgbaExpansionFlashFieldTick() && requests == 2);
    puts("guest call sequence verified (no emulator)");
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)
            (p / "constants").mkdir()
            for name in ("battle_pyramid.h", "event_data.h", "new_game.h", "overworld.h",
                         "save.h", "constants/game_stat.h"):
                (p / name).touch()
            (p / "test.c").write_text(code)
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-I", temp,
                            str(p / "test.c"), "-o", str(p / "test")], check=True)
            result = subprocess.run([str(p / "test")], capture_output=True, text=True, check=True)
            self.assertIn("guest call sequence verified", result.stdout)


if __name__ == "__main__":
    unittest.main()
