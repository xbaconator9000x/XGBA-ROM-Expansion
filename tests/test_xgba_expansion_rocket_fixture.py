from pathlib import Path
import json
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import xgba_expansion_rocket_fixture as fixture


class RocketFixtureTests(unittest.TestCase):
    def test_sprite_sidecar_frames_are_ordered_and_bytes_must_not_exist_in_rom(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            png = root / "graphics/object_events/pics/people/rocket_m.png"
            png.parent.mkdir(parents=True)
            image = Image.new("P", (144, 32))
            image.putpalette([i for i in range(16) for _ in range(3)])
            for frame in range(9):
                image.paste(frame + 1, (16 * frame, 0, 16 * (frame + 1), 32))
            image.save(png)
            body = fixture.rocket_sprite_payload(root)
            self.assertEqual(body, b"".join(bytes([(i + 1) * 17]) * 256 for i in range(9)))
            palette = root / "graphics/object_events/palettes/npc_white.pal"
            palette.parent.mkdir(parents=True)
            palette.write_text("JASC-PAL\n0100\n16\n" + "32 64 128\n" * 16)
            pack = root / "private.bin"
            pack.write_bytes(b"map")
            with self.assertRaisesRegex(ValueError, "must not be embedded"):
                fixture.append_rocket_sprite(root, pack, [], b"prefix" + body)
            info = fixture.append_rocket_sprite(root, pack, [], b"clean rom")
            self.assertEqual(info["id"], "rhh.ow.0114")
            self.assertEqual(info["offset"], 3)
            self.assertEqual(pack.read_bytes(), b"map" + body + struct.pack("<16H", *([0x4104] * 16)))
            self.assertEqual(info["length"], 2336)
            declaration = "static const struct SpritePalette sObjectEventSpritePalettes[] = {"
            self.assertIn("gObjectEventPic_RocketM + 1152, OBJ_EVENT_PAL_TAG_NPC_WHITE",
                          fixture.load_rocket_external_palette(declaration))

    def test_external_page_preserves_passable_coordinates_and_blocked_border(self):
        for grass, path in ((1, 4), (13, 1)):
            off = fixture._grid(grass, path, external=False)
            on = fixture._grid(grass, path, external=True)
            self.assertEqual(len(on), 14 * 14 * 2)
            self.assertNotEqual(on, off)
            cells = lambda raw: [n for n, in struct.iter_unpack("<H", raw)]
            off, on = cells(off), cells(on)
            for base, ext in zip(off, on):
                self.assertEqual(base & 0xFC00, ext & 0xFC00)
            for x, y in (fixture.LANDING, fixture.NPC):
                self.assertEqual(on[y * 14 + x] & 0xFC00, 0x3000)
            self.assertEqual(on[0] & 0xFC00, 0x3400)

    def test_persistent_flag_is_written_only_after_native_additem_success(self):
        script = fixture.SCRIPT
        check = script.index(f"goto_if_set {fixture.FLAG}")
        give = script.index(f"additem {fixture.ITEM}, 1")
        gate = script.index("goto_if_eq VAR_RESULT, FALSE")
        flag = script.index(f"setflag {fixture.FLAG}")
        self.assertLess(check, give)
        self.assertLess(give, gate)
        self.assertLess(gate, flag)
        self.assertLess(flag, script.index("callnative XgbaRocketObserveReward"))
        self.assertIn("XgbaRocketCamp_Already::\n    callnative XgbaRocketObserveDuplicate", script)
        self.assertEqual(script.count("additem "), 1)
        self.assertEqual(script.count("setflag "), 1)

    def install_source(self, root):
        def file(name, data):
            p = root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data if isinstance(data, bytes) else data.encode())
            return p
        group = "gMapGroup_TownsAndRoutes"
        groups = file("data/maps/map_groups.json", json.dumps({
            "group_order": [group], group: ["OldaleTown"],
        }))
        layouts = file("data/layouts/layouts.json", json.dumps({
            "layouts": [{"id": "LAYOUT_OLDALE_TOWN", "name": "OldaleTown_Layout",
                         "width": 1, "height": 1, "layout_version": "emerald",
                         "border_filepath": "data/layouts/OldaleTown/border.bin",
                         "blockdata_filepath": "data/layouts/OldaleTown/map.bin"}],
        }))
        event = file("data/event_scripts.s", '\t.include "data/maps/OldaleTown/scripts.inc"\n')
        file("data/maps/OldaleTown/map.json", json.dumps({
            "id": "MAP_OLDALE_TOWN", "name": "OldaleTown", "connections": ["unchanged"],
        }))
        file("data/layouts/OldaleTown/border.bin", bytes(8))
        file("data/layouts/OldaleTown/map.bin", bytes(2))
        file("src/data/heal_locations.json", "{}")
        file("include/constants/flags.h", "#define FLAG_UNUSED_0x264  0x264 // Unused Flag\n")
        for name, record in {
            "object_event_graphics.h": "const u16 gObjectEventPic_RocketM[] = {0};\n",
            "object_event_pic_tables.h": "static const struct SpriteFrameImage sPicTable_RocketM[] = {\n    {0, 0},\n};\n".replace("{0, 0}", "ENTRY"),
            "object_event_graphics_info.h": "const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_RocketM = {\n    .width = 16,\n};\n",
            "object_event_graphics_info_pointers.h": "    [OBJ_EVENT_GFX_ROCKET_M] = &gObjectEventGraphicsInfo_RocketM,\n",
        }.items():
            file(f"src/data/object_events/{name}", "#if IS_FRLG\n" + record + "#endif // IS_FRLG\n")
        return (groups, layouts, event)

    def test_appends_ids_and_restores_source_even_when_the_build_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = self.install_source(root)
            originals = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            with self.assertRaisesRegex(RuntimeError, "build died"):
                with fixture.overlay(root, "emerald") as camp:
                    self.assertEqual((camp.map_group, camp.map_number), (0, 1))
                    self.assertEqual(camp.resource_id, "rhh.m.0002.00")
                    header = json.loads((root / "data/maps/XgbaRocketCamp/map.json").read_text())
                    self.assertEqual(header["object_events"][0]["script"], "XgbaRocketCamp_Reward")
                    self.assertEqual(header["connections"], [])
                    for filename, pattern in fixture.ROCKET_SPRITE_DECLARATIONS.items():
                        patched_sprite = (root / "src/data/object_events" / filename).read_text()
                        if filename == "object_event_graphics.h":
                            self.assertIn("gObjectEventPic_RocketM[1168] = {0}", patched_sprite)
                            self.assertNotIn("gObjectEventPic_RocketM[]", patched_sprite)
                            continue
                        records = list(fixture.re.finditer(pattern, patched_sprite, fixture.re.M))
                        self.assertEqual(len(records), 1)
                        self.assertLess(records[0].start(), patched_sprite.index("#if IS_FRLG"))

                    self.assertEqual(json.loads(files[0].read_bytes())["gMapGroup_TownsAndRoutes"],
                                     ["OldaleTown", "XgbaRocketCamp"])
                    source = (
                        "static void CB_HandleFlyMapInput(void)\n{\n"
                        "    if (sFlyMap->state == 0)\n    {\n"
                        "        switch (DoRegionMapInputCallback())\n"
                        "        case MAP_INPUT_A_BUTTON:\n"
                        "            if (sFlyMap->regionMap.mapSecType == CAN_FLY) { }\n"
                        "        case MAP_INPUT_B_BUTTON:\n"
                        "                SetFlyDestination(tempRegionMap);\n"
                        "                ReturnToFieldFromFlyMapSelect();\n}\n"
                    )
                    patched = fixture.fly_routes(source, camp)
                    self.assertIn("XgbaExpansionPageRelease();", patched)
                    self.assertIn("gXgbaRocketFlyMenuFrames++;", patched)
                    self.assertIn("gXgbaRocketFlyCursorSection = sFlyMap->regionMap.mapSecId;", patched)
                    self.assertIn("MAP_INPUT_B_BUTTON:\n            gXgbaRocketFlyMenuCancels++;", patched)
                    self.assertIn("gXgbaRocketCampMenuRefusals++;\n                    break;", patched)
                    self.assertIn("ReturnToFieldFromFlyMapSelect();", patched)
                    self.assertIn('XgbaExpansionPageAcquire("rhh.m.0002.00", 392u)', patched)
                    self.assertIn("MAP_NUM(MAP_XGBA_ROCKET_CAMP), WARP_ID_NONE, 7, 9", patched)
                    (root / "src/data/heal_locations.json").write_text("generated")
                    raise RuntimeError("build died")
            self.assertEqual({p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()},
                             originals)


    def test_fly_prerequisites_only_touch_the_native_new_game_path(self):
        original = (
            '#include "constants/layouts.h"\n'
            "    WarpIntoMap();\n    XgbaExpansionLiveStage(4u);\n"
            "    WarpIntoMap();\n    OtherTransition();\n"
        )
        seeded = fixture.fly_prerequisites(original)
        self.assertIn("SetMonMoveSlot(&gPlayerParty[0], MOVE_FLY, 1);", seeded)
        self.assertIn("FLAG_BADGE03_GET : FLAG_BADGE06_GET", seeded)
        self.assertIn("FLAG_WORLD_MAP_VIRIDIAN_CITY : FLAG_VISITED_OLDALE_TOWN", seeded)
        self.assertEqual(seeded.count("WarpIntoMap();"), 2)
        self.assertIn("WarpIntoMap();\n    OtherTransition();", seeded)
        self.assertNotIn(fixture.ITEM, seeded)
        self.assertNotIn(fixture.FLAG, seeded)
        self.assertNotIn("SetWarpDestination", seeded)
        with self.assertRaisesRegex(RuntimeError, "playable new-game prerequisites"):
            fixture.fly_prerequisites(original.replace("4u", "7u"))

    def test_observers_read_game_state_and_do_not_modify_story_or_inventory(self):
        field = "void CB2_Overworld(void)\n{\n    XgbaExpansionGraphicsPoll();\n}"
        for target, flag in (("emerald", fixture.FLAG), ("firered", fixture.FRLG_FLAG),
                             ("leafgreen", fixture.FRLG_FLAG)):
            observed = fixture.rocket_observers(field, target)
            self.assertIn(f"FlagGet({flag})", observed)
            self.assertIn("CountTotalItemQuantityInBag(ITEM_STARDUST)", observed)
            self.assertIn("!ArePlayerFieldControlsLocked()", observed)
            self.assertNotIn("FlagSet(", observed)
            self.assertNotIn("AddBagItem(", observed)

    def test_native_tileset_aliases_are_new_exact_camp_resources(self):
        camp = fixture.Camp("XgbaRocketCamp", 786, 0, 57, bytes(392))
        row = {"primary_tileset": "gTileset_General", "secondary_tileset": "gTileset_Petalburg"}
        with tempfile.TemporaryDirectory() as tmp, patch.object(
                fixture, "source_layout", return_value=(11, row, b"")), patch.object(
                    fixture, "indexed_gba_tiles", side_effect=[b"a"*16384, b"b"*1024]*2):
            p = Path(tmp)/"private.bin"
            p.write_bytes(camp.page)
            rows = fixture.append_emerald_fixture_tilesets(Path(tmp), p, camp, [{"id": camp.resource_id}])
            self.assertEqual([(r["id"],r["offset"],r["length"]) for r in rows],
                             [("rhh.p.0312.00",392,16384), ("rhh.s.0312.00",16776,1024)])
            self.assertEqual(p.read_bytes(), camp.page + b"a"*16384 + b"b"*1024)
            with self.assertRaisesRegex(ValueError,"replace existing pages"):
                fixture.append_emerald_fixture_tilesets(Path(tmp), p, camp, rows)
            self.assertEqual(len(p.read_bytes()),17800)

    def test_private_page_does_not_overwrite_original_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            sidecar = Path(tmp) / "private.bin"
            sidecar.write_bytes(b"existing")
            page = fixture._grid(1, 4, external=True)
            camp = fixture.Camp("Camp", 2, 0, 1, page)
            entry = fixture.append_private_page(sidecar, camp, [])
            self.assertEqual(entry["offset"], 8)
            self.assertEqual(entry["sha256"], camp.page_sha256)
            self.assertEqual(sidecar.read_bytes(), b"existing" + page)
            with self.assertRaisesRegex(ValueError, "replace an existing"):
                fixture.append_private_page(sidecar, camp, [entry])
            self.assertEqual(sidecar.read_bytes(), b"existing" + page)


    def test_frlg_requires_and_uses_a_separate_unused_persistent_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            groups, layouts, event = self.install_source(root)
            group = "gMapGroup_TownsAndRoutes_Frlg"
            groups.write_text(json.dumps({"group_order": [group], group: ["ViridianCity_Frlg"]}))
            (root / "data/maps/OldaleTown").rename(root / "data/maps/ViridianCity_Frlg")
            data = json.loads(layouts.read_text())
            data["layouts"][0].update(id="LAYOUT_VIRIDIAN_CITY", layout_version="frlg")
            layouts.write_text(json.dumps(data))
            event.write_text('\t.include "data/maps/ViridianCity_Frlg/scripts.inc"\n')
            fr_flags = root / "include/constants/flags_frlg.h"
            fr_flags.write_text("#define FLAG_FOUND_BOTH_VERMILION_GYM_SWITCHES 0x264\n")
            with self.assertRaisesRegex(ValueError, "flag no longer free"):
                with fixture.overlay(root, "firered"):
                    self.fail("Used Emerald's occupied FRLG reward flag")
            with fr_flags.open("a") as flags:
                flags.write("#define FLAG_UNUSED_0x4A7 0x4A7 // Unused Flag\n")
            for target in ("firered", "leafgreen"):
                with fixture.overlay(root, target) as camp:
                    script = (root / f"data/maps/{camp.name}/scripts.inc").read_text()
                    self.assertIn(f"setflag {fixture.FRLG_FLAG}", script)
                    self.assertNotIn(fixture.FLAG, script)


    def test_fly_destination_icons_are_destroyed_before_teardown_on_a_or_b(self):
        original = ("    sFlyMap->callback();\n    AnimateSprites();\n"
                    "            FreeRegionMapIconResources();\n"
                    "            if (sFlyMap->choseFlyLocation) { Resume(); }\n"
                    "            else { Cancel(); }\n"
                    "            TRY_FREE_AND_SET_NULL(sFlyMap);")
        fixed = fixture.fix_fly_icon_lifetime(original)
        self.assertIn("if (!sFlyMap)\n        return;\n    AnimateSprites();", fixed)
        self.assertIn("gSprites[i].inUse && gSprites[i].template == &sFlyDestIconSpriteTemplate", fixed)
        self.assertLess(fixed.index("DestroySprite(&gSprites[i])"), fixed.index("FreeSpriteTilesByTag"))
        self.assertLess(fixed.index("FreeSpritePaletteByTag"), fixed.index("if (sFlyMap->choseFlyLocation)"))
        self.assertIn("else { Cancel(); }", fixed)
