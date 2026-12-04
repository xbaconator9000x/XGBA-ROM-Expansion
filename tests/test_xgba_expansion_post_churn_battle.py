"""Exercise the guest's actual post-churn trigger and the host proof contract.

The compiled gate test uses synthetic counters, not native gameplay evidence.
Only genuine enabled and disabled mGBA acceptance can emit the stage-four pass.
"""
import pathlib
import re
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class PostChurnBattleTests(unittest.TestCase):
    def test_guest_requires_eight_transitions_stable_unlocked_town_and_new_movement(self):
        guest = (ROOT / "integration/expansion/xgba_expansion_trainer_battle.inc").read_text()
        gate = guest.split("static bool32 XgbaExpansionChurnReentryReady", 1)[1].split(
            "/* Runs only from the real CB2_Overworld", 1)[0]
        code = r'''
#include <assert.h>
#include <stdint.h>
typedef uint32_t u32;
typedef int bool32;
#define TRUE 1
#define FALSE 0
static u32 sXgbaChurnTransitionBase=2, sXgbaChurnStableFrames;
static struct { u32 live_layout, live_first_layout, live_transitions,
    live_movements, pressure_state, pressure_passes, churn_ready,
    churn_ready_moves; } gXgbaExpansionProof;
''' + "\nstatic bool32 XgbaExpansionChurnReentryReady" + gate + r'''
#define P gXgbaExpansionProof
int main(void) {
    P.live_first_layout=P.live_layout=10;
    P.pressure_state=2; P.pressure_passes=1;
    P.live_transitions=9;  /* only seven since the allocator pass */
    for (u32 i=0;i<100;++i) assert(!XgbaExpansionChurnReentryReady(TRUE));
    assert(!P.churn_ready);
    P.live_transitions=10;
    P.live_layout=17;    /* route, not the original town */
    for (u32 i=0;i<100;++i) assert(!XgbaExpansionChurnReentryReady(TRUE));
    assert(!P.churn_ready);
    P.live_layout=10;
    for (u32 i=0;i<100;++i) assert(!XgbaExpansionChurnReentryReady(FALSE));
    assert(!P.churn_ready);
    for (u32 i=0;i<59;++i) assert(!XgbaExpansionChurnReentryReady(TRUE));
    assert(!P.churn_ready);
    P.live_movements=11;
    assert(!XgbaExpansionChurnReentryReady(TRUE));
    assert(P.churn_ready && P.churn_ready_moves==11);
    assert(!XgbaExpansionChurnReentryReady(TRUE));
    P.live_movements=12;
    assert(XgbaExpansionChurnReentryReady(TRUE));
    assert(!XgbaExpansionChurnReentryReady(FALSE) && !P.churn_ready);
    for (u32 i=0;i<60;++i) assert(!XgbaExpansionChurnReentryReady(TRUE));
    assert(P.churn_ready && P.churn_ready_moves==12);
    P.pressure_state=3;
    ++P.live_movements;
    assert(!XgbaExpansionChurnReentryReady(TRUE) && !P.churn_ready);
    P.pressure_state=2; P.pressure_passes=2;
    for (u32 i=0;i<60;++i) assert(!XgbaExpansionChurnReentryReady(TRUE));
    assert(!P.churn_ready);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            src = pathlib.Path(directory) / "post_churn.c"
            src.write_text(code)
            binary = src.with_suffix("")
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror",
                            str(src), "-o", str(binary)], check=True,
                           capture_output=True, text=True)
            subprocess.run([str(binary)], check=True)

    def test_native_requires_fresh_resource_loads_victory_and_second_heap_pass(self):
        native = (ROOT / "integration/mgba/xgba_expansion_native.h").read_text()
        probe = (ROOT / "integration/expansion/xgba_expansion_probe.inc").read_text()
        acceptance = (ROOT / "tools/xgba_expansion_native_acceptance.py").read_text()
        fields = re.findall(r"volatile u32 (\w+);", re.search(
            r"struct XgbaExpansionProof \{(.*?)\n\};", probe, re.S).group(1))
        for field in ("pressure_passes", "churn_ready", "churn_ready_moves"):
            offset = int(re.search("RHH_"+field.upper()+r" = (\d+)", native).group(1))
            self.assertEqual(offset, 4*fields.index(field))
        start = native.index("PASS_XGBA_RHH_NATIVE_BATTLE_MAP_CHURN")
        end = native.index("PASS_XGBA_RHH_NATIVE_BATTLE_CACHE_CHURN")
        body = native[start:end]
        for invariant in ("RHH_RD(RHH_CHURN_READY_MOVES)!=RHH_RD(LIVE_MOVES)",
                          "rhh_reentry_trainer_ready(core,probe,churn_attempts,3u)",
                          "RHH_RD(RHH_TRAINER_GENERATION)<=churn_generation",
                          "rhh_reentry_pokemon_ready(core,probe,mon_churn[0][M_ATT],mon_churn[1][M_ATT],3u)",
                          "now[M_TRG]<=churn_generation", "now[M_FBC]<=prior[M_FBC]",
                          "xgba_expansion_vram_hash(core,mon3[1][M_TILE])",
                          "RHH_RD(RHH_BATTLE_ACTIONS)<=churn_actions",
                          "RHH_RD(RHH_BATTLE_PLAYER_PP)>=pp3", "RHH_RD(RHH_PRESSURE_PASSES)!=2u",
                          "RHH_RD(RHH_PRESSURE_FREE_RESTORED)!=RHH_RD(RHH_PRESSURE_BYTES)",
                          "RHH_RD(RHH_CHURN_HASH)!=map_hash[1]", "rhh_dma_hits_range(core,page,16384u)",
                          "core->busRead8(core,page+i)!=0xA5u"):
            self.assertIn(invariant, body)
        self.assertNotIn("busWrite", body)
        self.assertIn('"native_battle_cache_churn_verified": trainer_battle and len(cache_tokens) == 2',
                      acceptance)
        self.assertIn('cache_tokens["enabled"][key] != cache_tokens["disabled"][key]', acceptance)


if __name__ == "__main__":
    unittest.main()
