"""Opt-in observations for the Rocket fixture's real Save/Continue UI.

These source transforms do not press keys, start saves or load a saved game.
The runner must supply both physical input and new-process Flash evidence.
"""
from xgba_expansion_source_adapter import _one


def observe_native_save(original: str) -> str:
    anchor = "static u8 SaveConfirmInputCallback(void)\n{"
    text = _one(original, anchor, """EWRAM_DATA volatile u32 gXgbaRocketSaveConfirms = 0;
EWRAM_DATA volatile u32 gXgbaRocketSaveWrites = 0;
EWRAM_DATA volatile u32 gXgbaRocketSaveCursor = 0;

""" + anchor, "Rocket original Save confirmation callback")
    cursor = "static bool8 HandleStartMenuInput(void)\n{"
    if cursor in text:
        text = _one(text, cursor, cursor + """
    extern volatile u32 gXgbaRocketSaveCursor;
    gXgbaRocketSaveCursor =
        (sCurrentStartMenuActions[sStartMenuCursorPos] == MENU_ACTION_SAVE);
""", "Rocket observes whether Save is highlighted")
    i = text.index(anchor)
    prefix, callback = text[:i], text[i:]
    callback = _one(callback, "    case 0: // Yes\n        switch (gSaveFileStatus)",
                    "    case 0: // Yes\n        gXgbaRocketSaveConfirms++;\n        switch (gSaveFileStatus)",
                    "Rocket original Save yes input")
    return _one(prefix + callback,
                "    if (saveStatus == SAVE_STATUS_OK)\n        ShowSaveMessage(gText_PlayerSavedGame, SaveSuccessCallback);",
                """    if (saveStatus == SAVE_STATUS_OK)
    {
        gXgbaRocketSaveWrites++;
        ShowSaveMessage(gText_PlayerSavedGame, SaveSuccessCallback);
    }""", "Rocket original Save success")


def observe_native_continue(original: str) -> str:
    anchor = "static void Task_MainMenuCheckSaveFile(u8 taskId)\n{"
    text = _one(original, anchor, """EWRAM_DATA volatile u32 gXgbaRocketContinueMenu = 0;
EWRAM_DATA volatile u32 gXgbaRocketContinueSelected = 0;

""" + anchor, "Rocket title save inspection")
    text = _one(text, "        case SAVE_STATUS_OK:\n            tMenuType = HAS_SAVED_GAME;",
                "        case SAVE_STATUS_OK:\n            gXgbaRocketContinueMenu++;\n            tMenuType = HAS_SAVED_GAME;",
                "Rocket title menu has valid Flash")
    return _one(text, "            SetMainCallback2(CB2_ContinueSavedGame);",
                "            gXgbaRocketContinueSelected++;\n            SetMainCallback2(CB2_ContinueSavedGame);",
                "Rocket original Continue selection")


def preserve_stock_cold_boot(original: str) -> str:
    """Keep the fixture's short boot only on verified empty Flash.

    On a used cartridge, the original copyright/title sequence remains the
    active callback. It reloads the save independently and only a real title
    menu selection can enter the field.
    """
    text = _one(original, '#include "load_save.h"',
                '#include "load_save.h"\n#include "save.h"', "Rocket Flash boot include")
    anchor = (
        "        sXgbaNewGameScheduled = TRUE;\n"
        "        SetSaveBlocksPointers(0);"
    )
    text = _one(text, anchor,
                "        sXgbaNewGameScheduled = TRUE;\n"
                "        SetSaveBlocksPointers(GetSaveBlocksPointersBaseOffset());\n"
                "        Save_ResetSaveCounters();\n"
                "        if (LoadGameSave(SAVE_NORMAL) == SAVE_STATUS_EMPTY)\n"
                "        {", "Rocket fixture empty-Flash entry")
    return _one(text, "        SetMainCallback2(CB2_NewGame);\n      }",
                "            SetMainCallback2(CB2_NewGame);\n        }\n      }",
                "Rocket fixture leaves stock title on used Flash")


def protect_page_during_title(original: str) -> str:
    """Keep the expansion page out of the allocator after the intro reset."""
    return _one(original, "        InitHeap(gHeap, HEAP_SIZE);",
                "        InitHeap(gHeap, HEAP_SIZE - 0x4000u);", "Rocket title heap protection")
