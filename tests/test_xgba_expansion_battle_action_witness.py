"""Exercise the production C battle witness, without substituting fake native proof."""
import pathlib
import subprocess
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class BattleActionWitnessTests(unittest.TestCase):
    def test_latched_selection_is_not_a_move_execution(self):
        guest = (ROOT / "integration/expansion/xgba_expansion_trainer_battle.inc").read_text()
        witness = guest.split("static void XgbaExpansionBattleActionWitness(void)", 1)[1].split(
            "static void XgbaExpansionTrainerBattleWitness(void)", 1)[0]
        source = r"""
#include <assert.h>
#include <stdint.h>
typedef uint32_t u32;
enum BattlerId { PLAYER, OPPONENT };
enum { B_POSITION_PLAYER_LEFT, B_POSITION_OPPONENT_LEFT, MAX_BATTLERS_COUNT = 2,
       SPECIES_NONE = 0, XGBA_TRAINER_BATTLE_MOVE = 22 };
static struct {
    u32 species, hp, maxHP, metLevel, level, moves[4], pp[4];
} gBattleMons[MAX_BATTLERS_COUNT];
static u32 sXgbaBattleLeadPP, sXgbaTrainerAttemptsAtStart, gBattleOutcome, gBattleTurnCounter;
static u32 gChosenMoveByBattler[MAX_BATTLERS_COUNT];
static struct {
    u32 battle_attempt_count, battle_outcome, battle_turn, battle_action_count, battle_opponent_damaged;
    u32 battle_player_hp, battle_opponent_hp, battle_player_pp;
    u32 battle_player_met_level, battle_player_level;
} gXgbaExpansionProof;
static enum BattlerId GetBattlerAtPosition(u32 pos) { return (enum BattlerId)pos; }
static void XgbaExpansionBattleActionWitness(void)
""" + witness + r"""
int main(void) {
    gBattleMons[PLAYER].species = 1;
    gBattleMons[PLAYER].hp = 200;
    gBattleMons[PLAYER].metLevel = 5;
    gBattleMons[PLAYER].level = 100;
    gBattleMons[PLAYER].moves[0] = XGBA_TRAINER_BATTLE_MOVE;
    gBattleMons[PLAYER].pp[0] = sXgbaBattleLeadPP = 25;
    gBattleMons[OPPONENT].species = 2;
    gBattleMons[OPPONENT].hp = gBattleMons[OPPONENT].maxHP = 40;
    gChosenMoveByBattler[PLAYER] = XGBA_TRAINER_BATTLE_MOVE;
    gXgbaExpansionProof.battle_attempt_count = 1;
    for (u32 i = 0; i < 1000; ++i) XgbaExpansionBattleActionWitness();
    assert(gXgbaExpansionProof.battle_action_count == 0);
    assert(gXgbaExpansionProof.battle_player_met_level == 5);
    assert(gXgbaExpansionProof.battle_player_level == 100);
    assert(gXgbaExpansionProof.battle_opponent_damaged == 0);
    --gBattleMons[PLAYER].pp[0];
    gBattleMons[OPPONENT].hp = 20;
    for (u32 i = 0; i < 1000; ++i) XgbaExpansionBattleActionWitness();
    assert(gXgbaExpansionProof.battle_action_count == 1);
    assert(gXgbaExpansionProof.battle_opponent_damaged == 1);
    assert(gXgbaExpansionProof.battle_player_pp == 24);
    gBattleTurnCounter = 2;
    --gBattleMons[PLAYER].pp[0];
    gBattleMons[OPPONENT].hp = 0;
    gBattleOutcome = 1;
    XgbaExpansionBattleActionWitness();
    assert(gXgbaExpansionProof.battle_action_count == 2);
    assert(gXgbaExpansionProof.battle_outcome == 1);
    assert(gXgbaExpansionProof.battle_turn == 2);

    /* Battle 2 starts. The stock engine has not run BeginBattleIntro yet;
     * the previous victory, damage, turn, and PP still occupy its globals.
     * The guest's new-battle setup resets the outcome and snapshots attempts
     * and current party PP, as at the real overworld boundary. */
    sXgbaTrainerAttemptsAtStart = gXgbaExpansionProof.battle_attempt_count;
    gXgbaExpansionProof.battle_outcome = 0;
    sXgbaBattleLeadPP = 24;
    for (u32 i = 0; i < 1000; ++i) XgbaExpansionBattleActionWitness();
    assert(gXgbaExpansionProof.battle_outcome == 0);
    assert(gXgbaExpansionProof.battle_action_count == 2);
    assert(sXgbaBattleLeadPP == 24);
    /* BeginBattleIntro's outcome reset alone is not enough to trust battler
     * data: it is refreshed in DoBattleIntro before the trainer-pic load. */
    gBattleOutcome = 0;
    XgbaExpansionBattleActionWitness();
    assert(sXgbaBattleLeadPP == 24);
    assert(gXgbaExpansionProof.battle_action_count == 2);
    /* The second trainer pic arrives after the stock reset and party copy. */
    ++gXgbaExpansionProof.battle_attempt_count;
    gBattleMons[PLAYER].pp[0] = 24;
    gBattleMons[OPPONENT].hp = 40;
    XgbaExpansionBattleActionWitness();
    assert(gXgbaExpansionProof.battle_outcome == 0);
    assert(gXgbaExpansionProof.battle_action_count == 2);
    --gBattleMons[PLAYER].pp[0];
    gBattleMons[OPPONENT].hp = 0;
    gBattleOutcome = 1;
    XgbaExpansionBattleActionWitness();
    assert(gXgbaExpansionProof.battle_action_count == 3);
    assert(gXgbaExpansionProof.battle_outcome == 1);
    /* An observed genuine reset must not preserve a stale nonzero outcome. */
    gBattleOutcome = 0;
    XgbaExpansionBattleActionWitness();
    assert(gXgbaExpansionProof.battle_outcome == 0);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory)
            (path / "witness.c").write_text(source)
            binary = path / "witness"
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror", str(path / "witness.c"),
                            "-o", str(binary)], check=True, capture_output=True, text=True)
            subprocess.run([str(binary)], check=True)


if __name__ == "__main__":
    unittest.main()
