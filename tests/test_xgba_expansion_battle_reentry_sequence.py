"""Regression for disjoint original trainer and Pokemon intro states.

The compiled predicates are production verifier code; this isolated unit test
is not a replacement for native mGBA acceptance or authentic LCD evidence.
"""
import pathlib
import re
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class BattleReentrySequenceTests(unittest.TestCase):
    def test_trainer_and_pokemon_are_separate_live_phases_with_fresh_attempts(self):
        native = (ROOT / "integration/mgba/xgba_expansion_native.h").read_text()
        offsets = re.search(r"enum \{\n    RHH_TRAINER_COUNT.*?\n\};", native, re.S).group()
        predicates = native.split("static int rhh_reentry_trainer_ready", 1)[1].split(
            "/* Continues the battle", 1)[0]
        code = r'''
#include <assert.h>
#include <stdint.h>
struct mCore { uint32_t (*busRead32)(struct mCore *, uint32_t); };
static uint32_t proof[125];
static uint32_t read32(struct mCore *core, uint32_t address) {
    (void)core;
    assert(address >= 0x02000000u && address < 0x02000000u + sizeof proof);
    assert((address & 3u) == 0);
    return proof[(address - 0x02000000u) / 4u];
}
''' + offsets + "\nstatic int rhh_reentry_trainer_ready" + predicates + r'''
#define P(offset) proof[(offset)/4u]
int main(void) {
    struct mCore core = { read32 };
    uint32_t probe = 0x02000000u;
    P(RHH_BATTLE_FLOW) = 2;
    P(RHH_BATTLE_STARTED) = 2;
    P(RHH_BATTLE_EXITS) = 1;
    P(RHH_BATTLE_SPRITE_ARRIVED) = P(RHH_BATTLE_SPRITE_VISIBLE) = 1;
    P(RHH_TRAINER_ATTEMPTS) = 1;
    assert(!rhh_reentry_trainer_ready(&core, probe, 1, 2));
    P(RHH_TRAINER_ATTEMPTS) = 2;
    assert(rhh_reentry_trainer_ready(&core, probe, 1, 2));
    assert(!rhh_reentry_pokemon_ready(&core, probe, 3, 1, 2));
    /* Trainer withdraws: its earlier arrival remains latched but is not live. */
    P(RHH_BATTLE_SPRITE_VISIBLE) = 0;
    P(RHH_MON_FRONT) = 3;
    P(RHH_MON_BACK) = 1;
    P(RHH_MON_FRONT+48) = P(RHH_MON_BACK+48) = 1;
    P(RHH_MON_FRONT+68) = P(RHH_MON_BACK+68) = 1;
    assert(!rhh_reentry_trainer_ready(&core, probe, 1, 2));
    assert(!rhh_reentry_pokemon_ready(&core, probe, 3, 1, 2));
    P(RHH_MON_FRONT) = 4;
    assert(!rhh_reentry_pokemon_ready(&core, probe, 3, 1, 2));
    P(RHH_MON_BACK) = 2;
    assert(rhh_reentry_pokemon_ready(&core, probe, 3, 1, 2));
    P(RHH_MON_BACK+68) = 0;
    assert(!rhh_reentry_pokemon_ready(&core, probe, 3, 1, 2));
    P(RHH_MON_BACK+68) = 1;
    P(RHH_BATTLE_EXITS) = 2;
    assert(!rhh_reentry_pokemon_ready(&core, probe, 3, 1, 2));
    /* A third battle cannot satisfy the second battle's live predicates,
     * nor can cumulative attempts from battle 2 count as new loads. */
    P(RHH_BATTLE_STARTED) = 3;
    P(RHH_BATTLE_SPRITE_VISIBLE) = 1;
    assert(!rhh_reentry_trainer_ready(&core, probe, 2, 3));
    P(RHH_TRAINER_ATTEMPTS) = 3;
    assert(rhh_reentry_trainer_ready(&core, probe, 2, 3));
    assert(!rhh_reentry_trainer_ready(&core, probe, 1, 2));
    assert(!rhh_reentry_pokemon_ready(&core, probe, 4, 2, 3));
    P(RHH_MON_FRONT) = 5;
    P(RHH_MON_BACK) = 3;
    assert(rhh_reentry_pokemon_ready(&core, probe, 4, 2, 3));
    assert(!rhh_reentry_pokemon_ready(&core, probe, 3, 1, 2));
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            src = pathlib.Path(directory) / "reentry.c"
            src.write_text(code)
            binary = src.with_suffix("")
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror", str(src),
                            "-o", str(binary)], check=True, capture_output=True, text=True)
            subprocess.run([str(binary)], check=True)

    def test_actual_host_validates_and_captures_each_phase_in_order(self):
        native = (ROOT / "integration/mgba/xgba_expansion_native.h").read_text()
        lifecycle = native.split("static void xgba_expansion_native_battle_lifecycle(", 1)[1].split(
            "static void xgba_expansion_native_trainer_battle", 1)[0]
        anchors = ("save_native_frame(core,exit_path)",
                   "const uint32_t attempts_exit=", "mon_exit[side][i]=", "directions[4]",
                   "rhh_reentry_trainer_ready(core,probe,attempts_exit,2u)",
                   "save_native_frame(core,trainer_path)",
                   "rhh_reentry_pokemon_ready(core,probe,mon_exit[0][M_ATT],mon_exit[1][M_ATT],2u)",
                   "xgba_expansion_vram_hash(core,mon2[1][M_TILE])", "save_native_frame(core,path)")
        locations = [lifecycle.index(anchor) for anchor in anchors]
        self.assertEqual(locations, sorted(locations))
        self.assertIn("RHH_RD(RHH_BATTLE_ACTIONS)!=actions", lifecycle)
        self.assertIn("now[M_TR]<=prior[M_TR]", lifecycle)
        self.assertIn("mon2[side][M_FBC]<=mon_exit[side][M_FBC]", lifecycle)
        acceptance = (ROOT / "tools/xgba_expansion_native_acceptance.py").read_text()
        self.assertIn("battle-reentry-trainer-", acceptance)
        self.assertIn('"actual_lcd_frames": 22 if trainer_battle', acceptance)

    def test_guest_resets_latches_and_requires_new_load_attempts_at_battle_start(self):
        guest = (ROOT / "integration/expansion/xgba_expansion_trainer_battle.inc").read_text()
        start = guest.split("static void XgbaExpansionTrainerBattleStart(void)", 1)[1].split(
            "/* Runs only from", 1)[0]
        for field in ("battle_sprite_arrived", "battle_sprite_visible", "mon_front_sprite_ok",
                      "mon_back_sprite_ok", "mon_front_sprite_live", "mon_back_sprite_live"):
            self.assertIn(f"gXgbaExpansionProof.{field} = 0u;", start)
        self.assertIn("sXgbaTrainerAttemptsAtStart = gXgbaExpansionProof.battle_attempt_count", start)
        self.assertIn("gXgbaExpansionProof.battle_attempt_count <= sXgbaTrainerAttemptsAtStart", guest)
        self.assertIn("<= sXgbaMonAttemptsAtStart[isFront ? 1u : 0u]", guest)


if __name__ == "__main__":
    unittest.main()
