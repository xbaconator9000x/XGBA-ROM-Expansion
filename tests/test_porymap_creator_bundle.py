from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
from xgba_creator_bundle import WINDOW, verify_bundle
from xgba_porymap_auto_spill import Grid, emit


class CreatorBundleTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="XGBA bundle test ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = self.root / "authoring project"
        self.project.mkdir()
        self.rom = self.project / "pokeemerald.gba"
        self.rom.write_bytes(bytes(range(128)))
        self.bundle = self.root / "built room"
        self.cedar = Grid(0x23, "MAP_XGBA_CEDAR_ROOM", "layout.bin", 2, 2, b"A" * 8)
        self.unlinked = Grid(0x24, None, "sample.bin", 2, 2, b"B" * 8)
        emit(self.project, self.bundle, 112, [], [self.cedar, self.unlinked], 112, 112)

    def run_verify(self):
        return subprocess.run([sys.executable, TOOLS / "xgba_creator.py", "verify", self.bundle],
                              text=True, capture_output=True)

    def test_real_emitter_and_cli_accept_portable_play_files_without_optional_report(self):
        (self.bundle / "overflow-proof.json").unlink()
        info = verify_bundle(self.bundle)
        self.assertEqual((info.rom_bytes, info.external_bytes, info.grid_count), (128, 16, 2))
        self.assertEqual(info.external_rooms, ("MAP_XGBA_CEDAR_ROOM",))
        run = self.run_verify()
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("2 external grids", run.stdout)
        self.assertIn("does not run the game", run.stdout)
        self.assertEqual((self.bundle / "creator.gba").read_bytes(), self.rom.read_bytes())

    def test_mixed_rom_and_missing_or_corrupt_sidecar_are_distinct(self):
        copied_rom = self.bundle / "creator.gba"
        data = self.bundle / "creator-grid.bin"
        copied_rom.write_bytes(b"x" * 128)
        with self.assertRaisesRegex(ValueError, "creator.gba does not match"):
            verify_bundle(self.bundle)
        copied_rom.write_bytes(self.rom.read_bytes())
        data.unlink()
        missing = self.run_verify()
        self.assertEqual(missing.returncode, 1)
        self.assertIn("creator-grid.bin is missing", missing.stderr)
        self.assertNotIn("Traceback", missing.stderr)
        data.write_bytes(b"A" * 7 + b"x" + b"B" * 8)
        with self.assertRaisesRegex(ValueError, "differs at MAP_XGBA_CEDAR_ROOM"):
            verify_bundle(self.bundle)
        self.assertEqual(data.read_bytes(), b"A" * 7 + b"x" + b"B" * 8)

    def test_truncation_unlisted_bytes_and_wrong_grid_address_are_rejected(self):
        data = self.bundle / "creator-grid.bin"
        data.write_bytes(b"A" * 8)
        with self.assertRaisesRegex(ValueError, "truncated at rhh.m.0024.00"):
            verify_bundle(self.bundle)
        data.write_bytes(b"A" * 8 + b"B" * 8 + b"x")
        with self.assertRaisesRegex(ValueError, "unlisted bytes"):
            verify_bundle(self.bundle)
        data.write_bytes(b"A" * 8 + b"B" * 8)
        path = self.bundle / "creator-grid.json"
        manifest = json.loads(path.read_text())
        manifest["resources"][1]["logical_offset"] = WINDOW
        path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "resource record #2"):
            verify_bundle(self.bundle)

    def test_links_instead_of_play_files_are_rejected(self):
        copied_rom = self.bundle / "creator.gba"
        copied_rom.unlink()
        copied_rom.symlink_to(self.rom)
        with self.assertRaisesRegex(ValueError, "must be a regular file"):
            verify_bundle(self.bundle)

    def test_verification_failure_does_not_publish_anything(self):
        dest = self.root / "never published"
        with patch("xgba_creator_bundle.verify_bundle", side_effect=ValueError("fixture integrity error")):
            with self.assertRaisesRegex(ValueError, "fixture integrity error"):
                emit(self.project, dest, 112, [], [self.cedar], 112, 112)
        self.assertFalse(dest.exists())
        self.assertEqual(list(self.root.glob(".xgba-publish-*")), [])
