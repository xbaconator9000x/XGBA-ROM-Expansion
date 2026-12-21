"""Validate the bounded native script and object fields for a selected room."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from xgba_porymap_creator import read_plan


class RoomDialogue(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.name = "XgbaObservatory"
        self.map_id = "MAP_XGBA_OBSERVATORY"
        self.room = self.root / "data/maps" / self.name
        self.room.mkdir(parents=True)
        self.script = self.room / "scripts.inc"
        self.original = f"""{self.name}_MapScripts::
    .byte 0

{self.name}_EventScript_Guide::
    lock
    faceplayer
    msgbox {self.name}_Text_Guide, MSGBOX_DEFAULT
    release
    end
{self.name}_Text_Guide:
    .string "Welcome to Maple Observatory$"
"""
        self.script.write_text(self.original)
        self.include = self.root / "data/event_scripts.s"
        self.include.write_text(f'.include "data/maps/{self.name}/scripts.inc"\n')
        self.obj = dict(graphics_id="OBJ_EVENT_GFX_SCIENTIST_1", x=2, y=2, elevation=3,
                        movement_type="MOVEMENT_TYPE_FACE_DOWN", movement_range_x=0,
                        movement_range_y=0, trainer_type="TRAINER_TYPE_NONE",
                        trainer_sight_or_berry_tree_id="0", script=self.name+"_EventScript_Guide", flag="0")
        self.outbound = dict(x=2, y=4, elevation=0, dest_map="MAP_CEDAR", dest_warp_id="1")
        self.map = dict(name=self.name, layout="LAYOUT_MAPLE", object_events=[self.obj],
                        warp_events=[self.outbound])
        self.block = self.root / "map.bin"
        self.block.write_bytes(b"\x02\x32" * 25)
        self.registry = ({self.map_id: (75, 0, self.map), "MAP_CEDAR": (1, 5, {})},
                         {"LAYOUT_MAPLE": [(788, dict(width=5, height=5, layout_version="emerald",
                                                      blockdata_filepath="map.bin"))]},
                         {self.map_id: [("MAP_CEDAR", 1, "0")]}, {self.map_id: set()},
                         {"LAYOUT_MAPLE": 1}, {self.block: 1})

    def plan(self, dialogue=True):
        (self.room / "map.json").write_text(json.dumps(self.map))
        return read_plan(self.root, self.map_id, 788, (75, 0),
                         dialogue=dialogue, registry=self.registry)

    def test_dialogue_leaves_grid_and_native_event_files_intact(self):
        self.script.write_text(self.original.replace("Maple Observatory$", r"Maple\nObservatory$"))
        plan = self.plan()
        self.assertEqual(plan.ingress, (("MAP_CEDAR", 1),))
        self.assertEqual(plan.grid, self.block.read_bytes())
        self.assertEqual(list(dict(plan.authored_files).values()),
                         [(self.room / "map.json").read_bytes(), self.script.read_bytes()])
        with self.assertRaisesRegex(ValueError, "empty native"):
            self.plan(dialogue=False)

    def test_empty_selected_room_remains_supported(self):
        self.map["object_events"] = []
        self.script.write_text(f"{self.name}_MapScripts::\n.byte 0\n")
        self.assertEqual(self.plan().authored_files, ())

    def test_extra_objects_movement_and_flags_fail(self):
        for field, value in (("flag", "FLAG_TEMP_1"), ("movement_range_x", 1),
                             ("trainer_type", "TRAINER_TYPE_NORMAL"), ("elevation", 0)):
            with self.subTest(field=field):
                self.map["object_events"] = [dict(self.obj, **{field: value})]
                with self.assertRaisesRegex(ValueError, "stationary non-trainer"):
                    self.plan()
        self.map["object_events"] = [self.obj, self.obj]
        with self.assertRaisesRegex(ValueError, "one stationary"):
            self.plan()

    def test_unreachable_or_warp_tiles_and_bad_return_fail(self):
        for index in (11, 13, 7, 17):
            d = bytearray(self.block.read_bytes())
            d[index*2:index*2+2] = b"\x02\x36"
            self.block.write_bytes(d)
        with self.assertRaisesRegex(ValueError, "accessible adjacent tile"):
            self.plan()
        self.block.write_bytes(b"\x02\x32" * 25)
        self.outbound["y"] = 2
        with self.assertRaisesRegex(ValueError, "warp position"):
            self.plan()
        self.outbound.update(y=4, dest_warp_id="2")
        with self.assertRaisesRegex(ValueError, "reciprocal"):
            self.plan()

    def test_arbitrary_commands_and_invalid_registration_fail(self):
        for source in (self.original.replace("lock", "setflag FLAG_TEMP_1"),
                       self.original.replace("release", "release\n    giveitem ITEM_POTION"),
                       self.original.replace("Maple Observatory$", "Maple Observatory!$"),
                       self.original.replace("Maple Observatory$", r"Maple\pObservatory$"),
                       self.original.replace(".byte 0", ".byte 1"),
                       self.original + '    .include "elsewhere.inc"\n'):
            self.script.write_text(source)
            with self.assertRaisesRegex(ValueError, "dialogue template"):
                self.plan()
        self.script.write_text(self.original)
        self.include.write_text(self.include.read_text() * 2)
        with self.assertRaisesRegex(ValueError, "register the guide once"):
            self.plan()
