"""Opt-in source overlay and private map page for the authored Rocket Camp.

Uses stock tile IDs and separately packaged Emerald NPC graphics. No commercial source
assets or game output are stored in this repository. No original map IDs
are reassigned. The fixture does not manipulate saves or give host rewards.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import struct

from xgba_expansion_map_pages import LAYOUT_VERSION, PAGE, indexed_gba_tiles, safe_source_path, source_layout

WIDTH = HEIGHT = 14
LANDING = (7, 9)
NPC = (7, 5)
FLAG = "FLAG_UNUSED_0x264"  # Emerald only; 0x264 is occupied in FRLG.
FRLG_FLAG = "FLAG_UNUSED_0x4A7"
ITEM = "ITEM_STARDUST"
ROCKET_SPRITE_ID = "rhh.ow.0114"
ROCKET_SPRITE_BYTES = 9 * 256
ROCKET_PALETTE_BYTES = 32
ROCKET_ART_BYTES = ROCKET_SPRITE_BYTES + ROCKET_PALETTE_BYTES
SCRIPT = f"""XgbaRocketCamp_Reward::
    lock
    faceplayer
    goto_if_set {FLAG}, XgbaRocketCamp_Already
    additem {ITEM}, 1
    goto_if_eq VAR_RESULT, FALSE, XgbaRocketCamp_Full
    setflag {FLAG}
    callnative XgbaRocketObserveReward
    msgbox XgbaRocketCamp_Text_Reward
    release
    end

XgbaRocketCamp_Already::
    callnative XgbaRocketObserveDuplicate
    msgbox XgbaRocketCamp_Text_Already
    release
    end

XgbaRocketCamp_Full::
    msgbox XgbaRocketCamp_Text_Full
    release
    end

XgbaRocketCamp_Text_Reward::
    .string "ROCKET depot, delivery for you!$"
XgbaRocketCamp_Text_Already::
    .string "Delivery signed for. Fly safe!$"
XgbaRocketCamp_Text_Full::
    .string "Make some room in your BAG first.$"
"""


@dataclass(frozen=True)
class Camp:
    name: str
    layout_id: int
    map_group: int
    map_number: int
    page: bytes

    @property
    def resource_id(self) -> str:
        return f"rhh.m.{self.layout_id:04x}.00"

    @property
    def page_sha256(self) -> str:
        return hashlib.sha256(self.page).hexdigest()


def _grid(grass: int, path: int, *, external: bool) -> bytes:
    cells = []
    for y in range(HEIGHT):
        for x in range(WIDTH):
            wall = x == 0 or y == 0 or x == WIDTH - 1 or y == HEIGHT - 1
            trail = external and ((6 <= x <= 8 and 4 <= y <= 12) or
                                  (3 <= x <= 10 and 4 <= y <= 6))
            cells.append(0x3000 | (0x0400 if wall else 0) | (path if trail else grass))
    return struct.pack(f"<{len(cells)}H", *cells)


ROCKET_SPRITE_DECLARATIONS = {
    "object_event_graphics.h": r'^const u16 gObjectEventPic_RocketM\[\][^\n]*;\n',
    "object_event_pic_tables.h": r'^static const struct SpriteFrameImage sPicTable_RocketM\[\] = \{\n[^}]*^\};\n',
    "object_event_graphics_info.h": r'^const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_RocketM = \{\n[^}]*^\};\n',
    "object_event_graphics_info_pointers.h": r'^    \[OBJ_EVENT_GFX_ROCKET_M\][^\n]*,\n',
}


def expose_rocket_graphics(text: str, filename: str) -> str:
    """Make the pinned FRLG NPC's original sprite available to the Emerald fixture."""
    match = list(re.finditer(ROCKET_SPRITE_DECLARATIONS[filename], text, re.M))
    if len(match) != 1:
        raise ValueError(f"Missing single pinned Rocket sprite record in {filename}")
    m = match[0]
    prefix = text[:m.start()]
    start = prefix.rfind("#if IS_FRLG\n")
    end = text.find("#endif // IS_FRLG", m.end())
    if start < 0 or end < 0 or prefix.rfind("#endif // IS_FRLG") > start:
        raise ValueError(f"Rocket sprite record is not in the pinned FRLG guard: {filename}")
    # Retain the exact pre-existing sprite, frames, graphics info and lookup entry,
    # but move each before its FRLG-only region so Emerald can render the NPC.
    record = m.group()
    if filename == "object_event_graphics.h":
        # Only buffer space exists in the Emerald ROM. Original frame metadata
        # points at it but the actual pixels must arrive from the provider.
        record = f"EWRAM_DATA ALIGNED(4) u16 gObjectEventPic_RocketM[{ROCKET_ART_BYTES // 2}] = {{0}};\n"
    return text[:start] + record + "\n" + text[start:m.start()] + text[m.end():]


@contextmanager
def overlay(source: Path, target: str):
    """Add a fresh engine map and authored NPC; restore original files on exit."""
    version = LAYOUT_VERSION[target]
    frlg = version == "frlg"
    template = "ViridianCity_Frlg" if frlg else "OldaleTown"
    template_layout = "LAYOUT_VIRIDIAN_CITY" if frlg else "LAYOUT_OLDALE_TOWN"
    group_name = "gMapGroup_TownsAndRoutes_Frlg" if frlg else "gMapGroup_TownsAndRoutes"
    name = "XgbaRocketCamp_Frlg" if frlg else "XgbaRocketCamp"
    group_path = safe_source_path(source, "data/maps/map_groups.json")
    layouts_path = safe_source_path(source, "data/layouts/layouts.json")
    event_path = safe_source_path(source, "data/event_scripts.s")
    flag_file = "flags_frlg.h" if frlg else "flags.h"
    flag_name, flag_id = (FRLG_FLAG, "4A7") if frlg else (FLAG, "264")
    flags = safe_source_path(source, f"include/constants/{flag_file}").read_text()
    if not re.search(rf"^#define {flag_name}\s+0x{flag_id}\s*// Unused Flag", flags, re.M):
        raise ValueError("Dedicated persistent fixture flag no longer free")
    # RHH mapjson groups may rewrite this tracked file during make.
    heal_path = safe_source_path(source, "src/data/heal_locations.json")
    originals = {p: p.read_bytes() for p in (group_path, layouts_path, event_path, heal_path)}
    sprite_files = [] if frlg else [safe_source_path(source, f"src/data/object_events/{n}")
                                    for n in ROCKET_SPRITE_DECLARATIONS]
    sprite_originals = {p: p.read_bytes() for p in sprite_files}
    sprite_ready = {p: expose_rocket_graphics(raw.decode(), p.name)
                    for p, raw in sprite_originals.items()}

    groups = json.loads(originals[group_path])
    layouts = json.loads(originals[layouts_path])
    template_row = source_layout(source, target, template_layout)[1]
    original_map = json.loads(safe_source_path(source, f"data/maps/{template}/map.json").read_text())
    camp_map = "MAP_XGBA_ROCKET_CAMP"
    camp_layout = "LAYOUT_XGBA_ROCKET_CAMP"
    if (any(name in groups[group] for group in groups["group_order"])
            or any(row.get("id") == camp_layout for row in layouts["layouts"])):
        raise ValueError("Rocket Camp identifiers already present")
    # New ID at the end of the existing target group, never shifts original slots.
    group, number = groups["group_order"].index(group_name), len(groups[group_name])
    if group >= 255 or number >= 255:
        raise ValueError("No native map ID available for Rocket Camp")
    groups[group_name].append(name)
    layout_number = len(layouts["layouts"]) + 1
    # The pinned generator omits rows whose border files are absent from
    # gMapLayouts, even though it preserves the version-null slots.
    if any(not (source / row["border_filepath"]).is_file() for row in layouts["layouts"]):
        raise ValueError("Pinned layout table contains an absent border asset")
    grass, path = (0x00D, 0x001) if frlg else (0x001, 0x004)
    page = _grid(grass, path, external=True)
    row = dict(template_row, id=camp_layout, name=f"{name}_Layout", width=WIDTH,
               height=HEIGHT, blockdata_filepath=f"data/layouts/{name}/map.bin")
    layouts["layouts"].append(row)
    header = {key: value for key, value in original_map.items()
              if key not in ("connections", "object_events", "warp_events", "coord_events", "bg_events")}
    header.update(id=camp_map, name=name, layout=camp_layout, show_map_name=False,
                  connections=[], warp_events=[], coord_events=[], bg_events=[],
                  object_events=[{
                      "graphics_id": "OBJ_EVENT_GFX_ROCKET_M",
                      "x": NPC[0], "y": NPC[1], "elevation": 3,
                      "movement_type": "MOVEMENT_TYPE_FACE_DOWN",
                      "movement_range_x": 0, "movement_range_y": 0,
                      "trainer_type": "TRAINER_TYPE_NONE",
                      "trainer_sight_or_berry_tree_id": "0", "script": "XgbaRocketCamp_Reward", "flag": "0",
                  }])
    scripts = originals[event_path].decode()
    anchor = f'\t.include "data/maps/{template}/scripts.inc"\n'
    if scripts.count(anchor) != 1:
        raise ValueError("Pinned map script include anchor drift")
    scripts = scripts.replace(anchor, anchor + f'\t.include "data/maps/{name}/scripts.inc"\n')
    map_dir, layout_dir = source / "data/maps" / name, source / "data/layouts" / name
    if map_dir.exists() or layout_dir.exists():
        raise ValueError("Refusing to replace an existing fixture directory")
    created = []
    try:
        for directory in (map_dir, layout_dir):
            directory.mkdir()
            created.append(directory)
        (map_dir / "map.json").write_text(json.dumps(header, indent=2) + "\n")
        (map_dir / "scripts.inc").write_text(f"{name}_MapScripts::\n    .byte 0\n\n" + SCRIPT.replace(FLAG, flag_name))
        (layout_dir / "map.bin").write_bytes(_grid(grass, path, external=False))
        group_path.write_text(json.dumps(groups, indent=2) + "\n")
        layouts_path.write_text(json.dumps(layouts, indent=2) + "\n")
        event_path.write_text(scripts)
        for p, text in sprite_ready.items():
            p.write_text(text)
        yield Camp(name, layout_number, group, number, page)
    finally:
        for p, initial in (originals | sprite_originals).items():
            p.write_bytes(initial)
        for directory in reversed(created):
            # Mapjson emits exactly these files next to map.json.
            for filename in ("map.json", "scripts.inc", "map.bin", "header.inc",
                             "events.inc", "connections.inc"):
                (directory / filename).unlink(missing_ok=True)
            directory.rmdir()


def fly_prerequisites(original: str) -> str:
    """Seed only a starter, move and badges before the stock field UI runs."""
    from xgba_expansion_source_adapter import _one

    text = _one(original, '#include "constants/layouts.h"',
                '#include "constants/layouts.h"\n#include "constants/moves.h"',
                "Rocket Camp Fly move constants")
    return _one(text, "    WarpIntoMap();\n    XgbaExpansionLiveStage(4u);", """    /* Fixture only: enable the real Start -> Pokemon -> Fly menus.
     * Do not select a menu entry, dispatch a warp, or seed any reward. */
    if (!IS_FRLG)
        ScriptGiveMon(SPECIES_TAILLOW, 5, ITEM_NONE);
    if (gPlayerPartyCount == 1)
    {
        SetMonMoveSlot(&gPlayerParty[0], MOVE_FLY, 1);
        FlagSet(FLAG_SYS_POKEMON_GET);
        FlagSet(IS_FRLG ? FLAG_BADGE03_GET : FLAG_BADGE06_GET);
        FlagSet(IS_FRLG ? FLAG_WORLD_MAP_PALLET_TOWN : FLAG_VISITED_LITTLEROOT_TOWN);
        FlagSet(IS_FRLG ? FLAG_WORLD_MAP_VIRIDIAN_CITY : FLAG_VISITED_OLDALE_TOWN);
    }
    WarpIntoMap();
    XgbaExpansionLiveStage(4u);""", "Rocket Camp playable new-game prerequisites")


def rocket_observers(original: str, target: str) -> str:
    """Record the stock bag, flag, controls and NPC branch without changing them."""
    from xgba_expansion_source_adapter import _one

    flag = FRLG_FLAG if LAYOUT_VERSION[target] == "frlg" else FLAG
    anchor = "void CB2_Overworld(void)\n{"
    text = _one(original, anchor, f"""EWRAM_DATA volatile u32 gXgbaRocketFieldState = 0;
EWRAM_DATA volatile u32 gXgbaRocketFieldLayout = 0;
EWRAM_DATA volatile u32 gXgbaRocketRewardBranches = 0;
EWRAM_DATA volatile u32 gXgbaRocketDuplicateBranches = 0;

void XgbaRocketObserveReward(struct ScriptContext *ctx)
{{
    (void)ctx;
    gXgbaRocketRewardBranches++;
}}

void XgbaRocketObserveDuplicate(struct ScriptContext *ctx)
{{
    (void)ctx;
    gXgbaRocketDuplicateBranches++;
}}

static void XgbaRocketObserveField(void)
{{
    gXgbaRocketFieldLayout = gMapHeader.mapLayoutId;
    gXgbaRocketFieldState = CountTotalItemQuantityInBag({ITEM})
        | (FlagGet({flag}) ? 0x10000u : 0u)
        | ((!ArePlayerFieldControlsLocked() && !ScriptContext_IsEnabled()
            && !gPaletteFade.active) ? 0x80000000u : 0u);
}}

""" + anchor, "Rocket Camp read-only field witness")
    return _one(text, "    XgbaExpansionGraphicsPoll();",
                "    XgbaExpansionGraphicsPoll();\n    XgbaRocketObserveField();",
                "Rocket Camp field witness tick")


def travel_observers(original: str) -> str:
    """Observe the boundaries of the original Fly transition without driving it."""
    from xgba_expansion_source_adapter import _one

    anchor = "void ReturnToFieldFromFlyMapSelect(void)\n{"
    text = _one(original, anchor,
                "EWRAM_DATA volatile u32 gXgbaRocketTravelStage = 0;\n\n"
                + anchor + "\n    gXgbaRocketTravelStage = 1u;", "Fly dispatch bridge")
    start = text.index("void FieldCallback_UseFly(void)\n{")
    end = text.index("#define tWaitPaletteFadeIn", start)
    chunk = text[start:end]
    for name, match, replacement in (
        ("depart callback", "void FieldCallback_UseFly(void)\n{",
            "void FieldCallback_UseFly(void)\n{\n    gXgbaRocketTravelStage = 2u;"),
        ("depart effect", "            FieldEffectStart(FLDEFF_USE_FLY);",
            "            gXgbaRocketTravelStage = 3u;\n            FieldEffectStart(FLDEFF_USE_FLY);"),
        ("warp apply", "            WarpIntoMap();",
            "            gXgbaRocketTravelStage = 4u;\n            WarpIntoMap();\n            gXgbaRocketTravelStage = 5u;"),
        ("arrival callback", "static void FieldCallback_FlyIntoMap(void)\n{",
            "static void FieldCallback_FlyIntoMap(void)\n{\n    gXgbaRocketTravelStage = 6u;"),
    ):
        chunk = _one(chunk, match, replacement, f"Rocket native {name}")
    text = text[:start] + chunk + text[end:]
    text = _one(text, "EWRAM_DATA volatile u32 gXgbaRocketTravelStage = 0;",
                "EWRAM_DATA volatile u32 gXgbaRocketTravelStage = 0;\n"
                "EWRAM_DATA volatile u32 gXgbaRocketFlyEffectDetail = 0;",
                "Rocket departure effect witness")
    text = _one(text,
                "    sFlyOutFieldEffectFuncs[gTasks[taskId].tState](&gTasks[taskId]);",
                "    gXgbaRocketFlyEffectDetail = 0x10000000u | (u16)gTasks[taskId].tState;\n"
                "    sFlyOutFieldEffectFuncs[gTasks[taskId].tState](&gTasks[taskId]);",
                "Rocket stock Fly departure task state")
    text = _one(text,
                "    gTasks[taskId].tMonSpriteId = InitFieldMoveMonSprite("
                "gFieldEffectArguments[0], gFieldEffectArguments[1], gFieldEffectArguments[2]);",
                "    gXgbaRocketFlyEffectDetail = 0x20000000u | (u16)gFieldEffectArguments[0];\n"
                "    gTasks[taskId].tMonSpriteId = InitFieldMoveMonSprite("
                "gFieldEffectArguments[0], gFieldEffectArguments[1], gFieldEffectArguments[2]);\n"
                "    gXgbaRocketFlyEffectDetail = 0x30000000u"
                " | ((u16)gFieldEffectArguments[0] << 8) | (u8)gTasks[taskId].tMonSpriteId;",
                "Rocket stock Pokémon render species and sprite slot")
    text = _one(text,
                "    sFieldMoveShowMonOutdoorsEffectFuncs[gTasks[taskId].tState](&gTasks[taskId]);",
                "    gXgbaRocketFlyEffectDetail = 0x40000000u"
                " | ((u8)gTasks[taskId].tMonSpriteId << 8) | (u8)gTasks[taskId].tState;\n"
                "    sFieldMoveShowMonOutdoorsEffectFuncs[gTasks[taskId].tState](&gTasks[taskId]);",
                "Rocket outdoor Pokémon banner task state")
    return text


def fix_fly_icon_lifetime(original: str) -> str:
    """Retire destination sprites before the Fly map they refer to is freed."""
    from xgba_expansion_source_adapter import _one

    text = _one(original, """    sFlyMap->callback();
    AnimateSprites();""", """    sFlyMap->callback();
    /* The exit callback can free the map in this same frame. */
    if (!sFlyMap)
        return;
    AnimateSprites();""", "native Fly callback lifetime")
    return _one(text, """            FreeRegionMapIconResources();
            if (sFlyMap->choseFlyLocation)""", """            FreeRegionMapIconResources();
            /* This helper destroys the cursor and player markers only.
             * Destination sprites also reference sFlyMap from callbacks. */
            for (u32 i = 0; i < MAX_SPRITES; i++)
            {
                if (gSprites[i].inUse && gSprites[i].template == &sFlyDestIconSpriteTemplate)
                    DestroySprite(&gSprites[i]);
            }
            FreeSpriteTilesByTag(TAG_FLY_ICON);
            FreeSpritePaletteByTag(TAG_FLY_ICON);
            if (sFlyMap->choseFlyLocation)""", "destroy native destination icons before Fly teardown")


def fly_routes(original: str, camp: Camp) -> str:
    """Install the camp only in the real Fly menu and native warp dispatch."""
    from xgba_expansion_source_adapter import _one

    path = Path(__file__).resolve().parents[1] / "integration/expansion/xgba_expansion_page.h"
    declarations = f"""
#include "constants/maps.h"
#include "{path.as_posix()}"

EWRAM_DATA volatile u32 gXgbaRocketCampMenuAttempts = 0;
EWRAM_DATA volatile u32 gXgbaRocketCampMenuRefusals = 0;
EWRAM_DATA volatile u32 gXgbaRocketFlyMenuFrames = 0;
EWRAM_DATA volatile u32 gXgbaRocketFlyCursorSection = 0;
EWRAM_DATA volatile u32 gXgbaRocketFlyMenuCancels = 0;

static bool32 XgbaRocketMenuIsCamp(u16 section)
{{
    return section == (IS_FRLG ? MAPSEC_VIRIDIAN_CITY : MAPSEC_OLDALE_TOWN);
}}

static bool32 XgbaRocketMenuIsHome(u16 section)
{{
    return section == (IS_FRLG ? MAPSEC_PALLET_TOWN : MAPSEC_LITTLEROOT_TOWN);
}}

#if !IS_FRLG
extern u16 gObjectEventPic_RocketM[];
static bool32 XgbaRocketLoadSprite(void)
{{
    const u32 bytes = {ROCKET_ART_BYTES}u;
    u32 acquired = XgbaExpansionPageAcquire("{ROCKET_SPRITE_ID}", bytes);
    const u8 *page = XgbaExpansionPageData();
    if (acquired != bytes || XgbaExpansionPageResidentBytes() != bytes || !page)
    {{
        XgbaExpansionPageRelease();
        return FALSE;
    }}
    for (u32 i = 0; i < bytes; ++i)
        ((u8 *)gObjectEventPic_RocketM)[i] = page[i];
    XgbaExpansionPageRelease();
    return TRUE;
}}
#endif

static bool32 XgbaRocketCampPageAvailable(void)
{{
    bool32 available = XgbaExpansionPageAcquire("{camp.resource_id}", {len(camp.page)}u)
                       == {len(camp.page)}u;
    XgbaExpansionPageRelease();
#if !IS_FRLG
    return available && XgbaRocketLoadSprite();
#else
    return available;
#endif
}}
"""
    anchor = "static void CB_HandleFlyMapInput(void)\n{"
    # Existing UI invokes the regular select/fly task after a real A-button.
    # A missing provider refuses selection; the player remains on the Fly
    # screen and can leave with the original B-button path.
    text = _one(original, anchor, declarations + "\n" + anchor, "Rocket Camp Fly menu")
    ready = "        switch (DoRegionMapInputCallback())"
    text = _one(text, anchor + "\n    if (sFlyMap->state == 0)\n    {\n" + ready,
                anchor + """
    if (sFlyMap->state == 0)
    {
        gXgbaRocketFlyMenuFrames++;
        gXgbaRocketFlyCursorSection = sFlyMap->regionMap.mapSecId;
""" + ready, "Rocket Camp ready Fly menu cursor")
    cancel = "        case MAP_INPUT_B_BUTTON:\n"
    text = _one(text, cancel, cancel + "            gXgbaRocketFlyMenuCancels++;\n",
                "Rocket Camp native Fly cancellation")
    a = "        case MAP_INPUT_A_BUTTON:\n            if (sFlyMap->regionMap.mapSecType"
    text = _one(text, a, """        case MAP_INPUT_A_BUTTON:
            if (XgbaRocketMenuIsCamp(sFlyMap->regionMap.mapSecId))
            {
                gXgbaRocketCampMenuAttempts++;
                if (!XgbaRocketCampPageAvailable())
                {
                    gXgbaRocketCampMenuRefusals++;
                    break;
                }
            }
            if (XgbaRocketMenuIsCamp(sFlyMap->regionMap.mapSecId)
                || XgbaRocketMenuIsHome(sFlyMap->regionMap.mapSecId)
                || sFlyMap->regionMap.mapSecType""", "Rocket Camp actual A-button selection")
    warp = "                SetFlyDestination(tempRegionMap);"
    return _one(text, warp, f"""                if (XgbaRocketMenuIsCamp(tempRegionMap->mapSecId))
                    SetWarpDestination(MAP_GROUP(MAP_XGBA_ROCKET_CAMP),
                        MAP_NUM(MAP_XGBA_ROCKET_CAMP), WARP_ID_NONE, {LANDING[0]}, {LANDING[1]});
                else if (XgbaRocketMenuIsHome(tempRegionMap->mapSecId))
                {{
                    u16 home = IS_FRLG ? MAP_PALLET_TOWN : MAP_LITTLEROOT_TOWN;
                    SetWarpDestination(MAP_GROUP(home), MAP_NUM(home), WARP_ID_NONE,
                                       IS_FRLG ? 11 : 10, 4);
                }}
                else
                    SetFlyDestination(tempRegionMap);""", "Rocket Camp native Fly warp dispatch")


def append_private_page(sidecar: Path, camp: Camp, entries: list[dict]) -> dict:
    """Append to an existing local staging sidecar, not to the compiled ROM."""
    if any(entry["id"] == camp.resource_id for entry in entries):
        raise ValueError("Rocket Camp resource would replace an existing native map")
    if len(camp.page) != WIDTH * HEIGHT * 2:
        raise ValueError("Unexpected authored map page length")
    with sidecar.open("ab") as data:
        offset = data.tell()
        data.write(camp.page)
    return {"id": camp.resource_id, "offset": offset, "length": len(camp.page),
            "sha256": camp.page_sha256}


def rocket_sprite_payload(source: Path) -> bytes:
    """Encode 9 native 16x32 frames, each in GBA row-major tile order."""
    from PIL import Image
    path = safe_source_path(source, "graphics/object_events/pics/people/rocket_m.png")
    with Image.open(path) as image:
        if image.mode != "P" or image.size != (144, 32):
            raise ValueError("Pinned Rocket overworld sheet no longer has 9 indexed 16x32 frames")
        pixels = image.load()
        out = bytearray()
        for frame in range(9):
            for tile_y in range(0, 32, 8):
                for tile_x in range(frame * 16, frame * 16 + 16, 8):
                    for dy in range(8):
                        for dx in range(0, 8, 2):
                            lo, hi = pixels[tile_x + dx, tile_y + dy], pixels[tile_x + dx + 1, tile_y + dy]
                            if lo > 15 or hi > 15:
                                raise ValueError("Rocket overworld sprite uses a palette index outside 4bpp")
                            out.append(lo | (hi << 4))
    if len(out) != ROCKET_SPRITE_BYTES or not any(out):
        raise ValueError("Rocket overworld sprite is incomplete")
    return bytes(out)


def append_rocket_sprite(source: Path, sidecar: Path, entries: list[dict], game_bytes: bytes) -> dict:
    if any(entry["id"] == ROCKET_SPRITE_ID for entry in entries):
        raise ValueError("Rocket sprite resource is already in the sidecar")
    tiles = rocket_sprite_payload(source)
    palette_path = safe_source_path(source, "graphics/object_events/palettes/npc_white.pal")
    header, *rows = palette_path.read_text().splitlines()
    if header != "JASC-PAL" or rows[:2] != ["0100", "16"] or len(rows) != 18:
        raise ValueError("Pinned Rocket palette is not a 16-colour JASC palette")
    colors = [tuple(map(int, row.split())) for row in rows[2:]]
    if any(len(c) != 3 or any(not 0 <= v <= 255 for v in c) for c in colors):
        raise ValueError("Pinned Rocket palette is not RGB888")
    palette = struct.pack("<16H", *((r>>3) | (g>>3)<<5 | (b>>3)<<10 for r,g,b in colors))
    body = tiles + palette
    if len(body) != ROCKET_ART_BYTES or tiles in game_bytes:
        raise ValueError("Rocket overworld sprite payload must not be embedded in Emerald")
    with sidecar.open("ab") as data:
        offset = data.tell()
        data.write(body)
    return {"id": ROCKET_SPRITE_ID, "offset": offset, "length": len(body),
            "sha256": hashlib.sha256(body).hexdigest()}


def append_emerald_fixture_tilesets(source: Path, sidecar: Path, camp: Camp,
                                   entries: list[dict]) -> list[dict]:
    """Register the real tilesets that the native destination loader requests."""
    _, template, _ = source_layout(source, "emerald", "LAYOUT_OLDALE_TOWN")
    if (template.get("primary_tileset"), template.get("secondary_tileset")) != (
            "gTileset_General", "gTileset_Petalburg"):
        raise ValueError("Pinned Rocket Camp tileset sources drifted")
    packs = [
        ("p", indexed_gba_tiles(source, "data/tilesets/primary/general/tiles.png", 512)),
        ("s", indexed_gba_tiles(source, "data/tilesets/secondary/petalburg/tiles.png",
                                512, allow_partial=True)),
    ]
    pending = [(f"rhh.{kind}.{camp.layout_id:04x}.{i // PAGE:02x}", data[i:i+PAGE])
               for kind, data in packs for i in range(0, len(data), PAGE)]
    if not pending or any(rid in {entry["id"] for entry in entries} for rid, _ in pending):
        raise ValueError("Rocket Camp tileset references are missing or would replace existing pages")
    results = []
    with sidecar.open("ab") as out:
        for rid, chunk in pending:
            pos = out.tell()
            out.write(chunk)
            results.append({"id": rid, "offset": pos, "length": len(chunk),
                            "sha256": hashlib.sha256(chunk).hexdigest()})
    return results


def load_rocket_external_palette(before: str) -> str:
    """Let stock OAM palette loading use the Rocket pack's RGB555 tail."""
    from xgba_expansion_source_adapter import _one
    anchor = "static const struct SpritePalette sObjectEventSpritePalettes[] = {"
    return _one(before, anchor, anchor + f"""
#if !IS_FRLG
    {{gObjectEventPic_RocketM + {ROCKET_SPRITE_BYTES // 2}, OBJ_EVENT_PAL_TAG_NPC_WHITE}},
#endif
""", "Rocket pack palette instance")


def object_reload_observers(before: str) -> str:
    """Expose the last native field object and graphics lookup without gating it."""
    at = "static void SpawnObjectEventOnReturnToField(u8 objectEventId, s16 x, s16 y)\n{"
    lookup = (
        "    objectEvent = &gObjectEvents[objectEventId];\n"
        "    subspriteTables = NULL;\n"
        "    graphicsInfo = GetObjectEventGraphicsInfo(objectEvent->graphicsId);\n"
    )
    if before.count(at) != 1:
        raise ValueError("Pinned native object reload function changed")
    start, rest = before.split(at, 1)
    if rest.count(lookup) != 1:
        raise ValueError("Pinned native sprite graphics lookup changed")
    rest = rest.replace(lookup, lookup + (
        "    gXgbaRocketReloadObject = ((u32)objectEventId << 24)\n"
        "        | ((u32)objectEvent->localId << 16) | objectEvent->graphicsId;\n"
        "    gXgbaRocketReloadPointer = (u32)graphicsInfo;\n"
    ), 1)
    return start + (
        "EWRAM_DATA volatile u32 gXgbaRocketReloadObject = 0;\n"
        "EWRAM_DATA volatile u32 gXgbaRocketReloadPointer = 0;\n\n"
    ) + at + rest
