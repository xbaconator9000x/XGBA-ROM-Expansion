"""Opt-in reversible Emerald-only build of the verified Burned Tower fixture."""
from __future__ import annotations
from contextlib import contextmanager
from pathlib import Path
import re
import subprocess

import xgba_expansion_rocket_fixture as rocket
from xgba_expansion_source_adapter import patched_source, _one
from xgba_tre_room_port import patched_field_camera
import xgba_rocket_save_ui_witness as save_ui

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "integration/expansion/xgba_tre_room_runtime.inc"
LANDING = (14, 5)
NPC = (14, 3)
CLAIM_FLAG = "FLAG_UNUSED_0x265"
ITEM = "ITEM_TM_WILL_O_WISP"

# Original gift semantics, translated onto stock Emerald commands. Dialogue
# paraphrases the private original; there are no donor opcode pointers here.
SCRIPT = f"""XgbaRocketCamp_Reward::
    lock
    faceplayer
    goto_if_set {CLAIM_FLAG}, XgbaTreReward_Already
    msgbox XgbaTreReward_Intro
    additem {ITEM}, 1
    goto_if_eq VAR_RESULT, FALSE, XgbaTreReward_BagFull
    setflag {CLAIM_FLAG}
    callnative XgbaRocketObserveReward
    msgbox XgbaTreReward_Gift
    release
    end

XgbaTreReward_Already::
    callnative XgbaRocketObserveDuplicate
    msgbox XgbaTreReward_Info
    release
    end

XgbaTreReward_BagFull::
    msgbox XgbaTreReward_Full
    release
    end

XgbaTreReward_Intro::
    .string "The old fire left something behind.\\pTake this TM with you.$"
XgbaTreReward_Gift::
    .string "You received the WILL-O-WISP TM!$"
XgbaTreReward_Info::
    .string "WILL-O-WISP burns its target,\\nweakening its physical attacks.$"
XgbaTreReward_Full::
    .string "Make some room in your BAG first.$"
"""


@contextmanager
def tre_config():
    values = dict(WIDTH=18, HEIGHT=19, LANDING=LANDING, NPC=NPC, ITEM=ITEM, SCRIPT=SCRIPT)
    before = {k: getattr(rocket, k) for k in values}
    try:
        for k, v in values.items():
            setattr(rocket, k, v)
        yield
    finally:
        for k, v in before.items():
            setattr(rocket, k, v)


def patch_menu(original, camp):
    result = rocket.fix_fly_icon_lifetime(rocket.fly_routes(original, camp))
    start = result.index("static bool32 XgbaRocketCampPageAvailable(void)")
    end = result.index("static void CB_HandleFlyMapInput(void)", start)
    # Remove the unused authored-camp loader too; no double fetch or chance
    # of using the other scene's payload.
    getter = result.rfind("static bool32 XgbaRocketLoadSprite(void)", 0, start)
    guard = result.rfind("#if !IS_FRLG", 0, getter)
    if getter < 0 or guard < 0:
        raise ValueError("Pinned Fly staging anchor moved")
    return result[:guard] + """
extern u16 gObjectEventPic_RocketM[];
extern bool8 XgbaTreRoomStage(u8 group, u8 number);
extern const u16 *XgbaTreRoomNpcArt(void);
static bool32 XgbaRocketCampPageAvailable(void)
{
    if (!XgbaTreRoomStage(MAP_GROUP(MAP_XGBA_ROCKET_CAMP), MAP_NUM(MAP_XGBA_ROCKET_CAMP)))
        return FALSE;
    CpuCopy16(XgbaTreRoomNpcArt(), gObjectEventPic_RocketM, 2336);
    return TRUE;
}
""" + result[end:]


def patch_field_data(original, camp):
    old = "    InitBackupMapLayoutData(mapLayout->map, mapLayout->width, mapLayout->height);"
    # Calls with other layout IDs stay on the stock+XGBA path. The existing
    # fieldmap copier loads primary/secondary BG pages via layout aliases.
    idx = original.index("void InitMapLayoutData(const struct MapHeader *mapHeader)\n{")
    stop = original.index("\n}", idx)
    section = original[idx:stop]
    if section.count(old) != 1:
        raise ValueError("Pinned layout initializer changed")
    section = section.replace(old, old + f"""
    if (mapHeader->mapLayoutId == {camp.layout_id} && XgbaTreRoomGrid() != NULL\n        && TreRead("tre.burned.map.00", sTreGrid, sizeof(sTreGrid)))
    {{
        InitBackupMapLayoutData(XgbaTreRoomGrid(), mapLayout->width, mapLayout->height);
    }}
""")
    text = original[:idx] + section + original[stop:]
    anchor = "static inline u16 GetBorderBlockAt(int x, int y)"
    text = _one(text, anchor, '#include "' + RUNTIME.as_posix() + '"\n' + anchor, "Burned Tower page staging")
    text = _one(text,
        "    if (tileset == sXgbaMapLayout->secondaryTileset && tileset->isCompressed)",
        f"    if (tileset == sXgbaMapLayout->secondaryTileset && tileset->isCompressed\n"
        f"        && gMapHeader.mapLayoutId != {camp.layout_id})",
        "Use the full authenticated donor secondary bank, not the stock template length")
    border_anchor = anchor + "\n{"
    text = _one(text, border_anchor, border_anchor + f"""
    if (gMapHeader.mapLayoutId == {camp.layout_id} && XgbaTreRoomBorder() != NULL)
        return XgbaTreRoomBorder()[((x - MAP_OFFSET) & 1) | (((y - MAP_OFFSET) & 1) << 1)];
""", "Burned Tower border")
    behavior = "u32 MapGridGetMetatileAttributeAt(s16 x, s16 y, u8 attributeType)\n{"
    text = _one(text, behavior, behavior + f"""
    if (gMapHeader.mapLayoutId == {camp.layout_id} && XgbaTreRoomGrid() != NULL)
        return 0; /* room collision is in the grid; donor actions are not ported */
""", "Ignore unported donor tile behaviors")
    secondary = "void LoadSecondaryTilesetPalette(struct MapLayout const *mapLayout, bool8 skipFaded)\n{"
    text = _one(text, secondary, secondary + f"""
    if (gMapHeader.mapLayoutId == {camp.layout_id} && XgbaTreRoomPalette() != NULL)
        return; /* The full donor palette was loaded as one unit. */
""", "Keep donor palette through time-of-day updates")
    palette = "void LoadMapTilesetPalettes(struct MapLayout const *mapLayout)\n{"
    return _one(text, palette, palette + f"""
    if (gMapHeader.mapLayoutId == {camp.layout_id} && XgbaTreRoomPalette() != NULL)
    {{
        LoadPalette(XgbaTreRoomPalette(), 0, 13u * 32u);
        return;
    }}
""", "Burned Tower exact palette")


@contextmanager
def replace_text(files):
    backups = {p: p.read_text() for p in files}
    try:
        for p, fn in files.items():
            p.write_text(fn(backups[p]))
        yield
    finally:
        for p, text in backups.items():
            p.write_text(text)


def build(source):
    flags = (source / "include/constants/flags.h").read_text()
    if not re.search(r"^#define FLAG_UNUSED_0x265\s+0x265\s*// Unused Flag", flags, re.M):
        raise ValueError("Reserved Burned Tower claim flag is not free")
    with patched_source(source, "emerald", overworld_play=True, fly_ui_witness=True), tre_config():
        with rocket.overlay(source, "emerald") as camp:
            # The shell uses an unused native slot. Original warps, other NPCs,
            # and unrelated donor tile callbacks are deliberately absent.
            with replace_text({
                source / "include/constants/tms_hms.h": lambda old: _one(old, "    F(OVERHEAT)\n", "    F(OVERHEAT) \\\n    F(WILL_O_WISP)\n", "Applet adds semantic TM51 to the private fixture"),
                source / "src/region_map.c": lambda old: patch_menu(old, camp),
                source / "src/field_camera.c": patched_field_camera,
                source / "src/fieldmap.c": lambda old: patch_field_data(old, camp),
                source / "src/event_object_movement.c": lambda old: rocket.load_rocket_external_palette(rocket.object_reload_observers(old)),
                source / "src/field_effect.c": rocket.travel_observers,
                source / "src/overworld.c": lambda old: rocket.rocket_observers(rocket.fly_prerequisites(old), "emerald").replace(f"FlagGet({rocket.FLAG})", f"FlagGet({CLAIM_FLAG})"),
                source / "src/start_menu.c": save_ui.observe_native_save,
                source / "src/main_menu.c": save_ui.observe_native_continue,
                source / "src/main.c": save_ui.preserve_stock_cold_boot,
                source / "src/intro.c": save_ui.protect_page_during_title,
            }):
                subprocess.run(["make", "emerald", "-j5"], cwd=source, check=True)
            return camp

if __name__ == "__main__":
    import argparse
    import json

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("private_identity", type=Path)
    a = p.parse_args()
    camp = build(a.source.resolve())
    a.private_identity.write_text(json.dumps({
        "layout_id": camp.layout_id, "map_group": camp.map_group,
        "map_number": camp.map_number, "npc": NPC, "landing": LANDING,
        "build": "emerald-burned-tower-fixture",
    }, indent=2) + "\n")
