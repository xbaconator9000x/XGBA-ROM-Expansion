import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from xgba_porymap_creator import Plan, emit, stage_editor_grid


class CreatorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.editor = self.root / "editor"
        self.build = self.root / "build"
        for root, tile in [(self.editor, b"AB"), (self.build, b"CD")]:
            root.mkdir()
            (root / "map.bin").write_bytes(tile)
            (root / "map.json").write_text('{"a":1,"b":2}')
        (self.editor / "map.json").write_text('{"b":2,"a":1}')
        (self.editor / "porymap.project.cfg").write_text("preserve_matching_only_data=1")

    def plan(self, root, *_, **_options):
        path = root / "map.bin"
        return Plan("MAP_TEST", 1, 5, 786, 1, 1, path, path.read_bytes(), (("MAP_OLD", 2),))

    def test_stages_authored_bytes_and_restores_when_build_fails(self):
        with patch("xgba_porymap_creator.read_plan", self.plan), patch(
                "xgba_porymap_creator.changed_paths", return_value={"map.bin","map.json","porymap.project.cfg"}):
            with self.assertRaisesRegex(RuntimeError, "compiler failed"):
                with stage_editor_grid(self.editor, self.build, "MAP_TEST", 786, (1,5)) as staged:
                    self.assertEqual(staged.path.read_bytes(), b"AB")
                    self.assertEqual(staged.grid, b"AB")
                    raise RuntimeError("compiler failed")
        self.assertEqual((self.editor / "map.bin").read_bytes(), b"AB")
        self.assertEqual((self.build / "map.bin").read_bytes(), b"CD")

    def test_rejects_unrelated_semantic_change(self):
        (self.editor / "map.json").write_text('{"b":2,"a":8}')
        with patch("xgba_porymap_creator.read_plan", self.plan), patch(
                "xgba_porymap_creator.changed_paths", return_value={"map.bin","map.json"}):
            with self.assertRaisesRegex(ValueError, "discard changes in map.json"):
                with stage_editor_grid(self.editor, self.build, "MAP_TEST", 786, (1,5)):
                    self.fail("unexpected staging")
        self.assertEqual((self.build / "map.bin").read_bytes(), b"CD")

    def test_quest_sync_is_scoped_and_rolls_back_even_after_error(self):
        name = "scripts.inc"
        (self.editor / name).write_bytes(b"authored event")
        (self.build / name).write_bytes(b"empty map table")
        def plan(root, *args, quest=False):
            original = self.plan(root, *args)
            if not quest:
                return original
            from dataclasses import replace
            return replace(original, authored_files=((name,(root/name).read_bytes()),))
        with patch("xgba_porymap_creator.read_plan", plan), patch(
                "xgba_porymap_creator.changed_paths", return_value={name,"map.bin","map.json"}):
            with self.assertRaisesRegex(RuntimeError, "assembly failed"):
                with stage_editor_grid(self.editor,self.build,"MAP_TEST",786,(1,5),quest=True):
                    self.assertEqual((self.build / name).read_bytes(), b"authored event")
                    self.assertEqual((self.build / "map.bin").read_bytes(), b"AB")
                    raise RuntimeError("assembly failed")
        self.assertEqual((self.editor/name).read_bytes(),b"authored event")
        self.assertEqual((self.build/name).read_bytes(),b"empty map table")

    def test_emits_rom_and_matching_sidecar(self):
        rom = self.root / "input.gba"
        rom.write_bytes(b"test cartridge")
        dest = self.root / "output"
        info = emit(self.plan(self.editor), rom, dest)
        self.assertEqual((dest / "creator.gba").read_bytes(), rom.read_bytes())
        m = json.loads((dest / "creator-grid.json").read_text())
        self.assertEqual(m["source_identity"]["sha256"], hashlib.sha256(rom.read_bytes()).hexdigest())
        entry, = m["resources"]
        with (dest / m["data_file"]).open("rb") as f:
            f.seek(entry["offset"])
            self.assertEqual(f.read(), b"AB")
        self.assertEqual(entry["sha256"], info["grid_sha256"])
        with self.assertRaisesRegex(ValueError, "new output directory"):
            emit(self.plan(self.editor), rom, dest)

if __name__ == "__main__":
    unittest.main()
