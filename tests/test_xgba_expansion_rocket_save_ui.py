from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from xgba_rocket_save_ui_witness import (observe_native_save, observe_native_continue,
                                         preserve_stock_cold_boot, protect_page_during_title)


class RocketSaveUIWitnessTests(unittest.TestCase):
    def test_save_counts_only_yes_and_success(self):
        original = (
            "static u8 SaveConfirmInputCallback(void)\n{\n"
            "    case 0: // Yes\n        switch (gSaveFileStatus)\n}\n"
            "    if (saveStatus == SAVE_STATUS_OK)\n"
            "        ShowSaveMessage(gText_PlayerSavedGame, SaveSuccessCallback);\n"
            "    else\n        ShowSaveMessage(gText_SaveError, SaveErrorCallback);"
        )
        saved = observe_native_save(original)
        self.assertIn("case 0: // Yes\n        gXgbaRocketSaveConfirms++;", saved)
        self.assertIn("if (saveStatus == SAVE_STATUS_OK)\n    {\n        gXgbaRocketSaveWrites++;", saved)
        self.assertIn("else\n        ShowSaveMessage(gText_SaveError, SaveErrorCallback);", saved)
        self.assertNotIn("TrySavingData(", saved)

    def test_continue_counts_original_valid_save_and_selection(self):
        original = (
            "static void Task_MainMenuCheckSaveFile(u8 taskId)\n{\n"
            "        case SAVE_STATUS_OK:\n            tMenuType = HAS_SAVED_GAME;\n}\n"
            "        case ACTION_CONTINUE:\n            SetMainCallback2(CB2_ContinueSavedGame);"
        )
        continued = observe_native_continue(original)
        self.assertIn("case SAVE_STATUS_OK:\n            gXgbaRocketContinueMenu++;", continued)
        self.assertIn("gXgbaRocketContinueSelected++;\n            SetMainCallback2(CB2_ContinueSavedGame);", continued)
        self.assertEqual(continued.count("SetMainCallback2("), 1)
        self.assertNotIn("LoadGameSave(", continued)


    def test_fast_boot_requires_native_empty_flash_status(self):
        original = ('#include "load_save.h"\n'
                    "        sXgbaNewGameScheduled = TRUE;\n"
                    "        SetSaveBlocksPointers(0);\n"
                    "        SetMainCallback2(CB2_NewGame);\n      }")
        boot = preserve_stock_cold_boot(original)
        self.assertLess(boot.index("== SAVE_STATUS_EMPTY"), boot.index("CB2_NewGame"))
        self.assertNotIn("CB2_ContinueSavedGame", boot)
        self.assertIn("InitHeap(gHeap, HEAP_SIZE - 0x4000u);",
                      protect_page_during_title("        InitHeap(gHeap, HEAP_SIZE);"))
