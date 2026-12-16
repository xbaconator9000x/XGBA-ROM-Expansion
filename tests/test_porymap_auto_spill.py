import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_porymap_auto_spill import Grid,WINDOW,decide

class Capacity(unittest.TestCase):
    def setUp(self):
        self.grids=[Grid(n, None if n<3 else "MAP_TEST", str(n), 10, 10,b"a"*200)
                    for n in range(4)]

    def test_stays_resident_when_fits(self):
        resident,spilled,bytes=decide(self.grids,WINDOW-800)
        self.assertEqual(resident,self.grids)
        self.assertEqual(spilled,[])
        self.assertEqual(bytes,WINDOW-16)

    def test_spills_only_due_to_capacity(self):
        resident,spilled,bytes=decide(self.grids,WINDOW-700)
        self.assertEqual(resident,self.grids[:-1])
        self.assertEqual(spilled,self.grids[-1:])
        self.assertEqual(bytes,WINDOW-112)
        self.assertEqual(spilled[0].map_id,"MAP_TEST")

    def test_fixed_overflow_is_blocker(self):
        with self.assertRaisesRegex(ValueError,"nonspillable"):
            decide(self.grids,WINDOW+1)


class BuildLock(unittest.TestCase):
    def test_same_project_refuses_overlap_and_releases(self):
        from tempfile import TemporaryDirectory
        from xgba_porymap_auto_spill import build_lock
        with TemporaryDirectory() as directory:
            root = Path(directory)
            with build_lock(root):
                with self.assertRaisesRegex(ValueError, "already building"):
                    with build_lock(root / "."):
                        self.fail("overlap must not enter staging")
            with build_lock(root):
                pass


class BundlePublication(unittest.TestCase):
    def test_late_validation_refuses_partial_bundle_then_same_path_retries(self):
        import hashlib
        import json
        from tempfile import TemporaryDirectory
        from xgba_porymap_auto_spill import emit

        with TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / "project"
            project.mkdir()
            cart = b"abcdefgh"
            (project / "pokeemerald.gba").write_bytes(cart)
            out = root / "bundle"
            keep = Grid(1, None, "unused", 1, 2, b"KEEP")
            bad = Grid(2, "MAP_TEST", "unused", 1, 2, b"abcd")
            with self.assertRaisesRegex(ValueError, "payload still exists"):
                emit(project, out, 4, [], [keep, bad], 8, 8)
            self.assertFalse(out.exists())
            self.assertFalse(list(root.glob(".xgba-publish-*")))

            good = Grid(2, "MAP_TEST", "unused", 1, 2, b"GOOD")
            stats = emit(project, out, 4, [], [keep, good], 8, 8)
            self.assertEqual({p.name for p in out.iterdir()}, {
                "creator.gba", "creator-grid.bin", "creator-grid.json", "overflow-proof.json",
            })
            self.assertEqual((out / "creator.gba").read_bytes(), cart)
            self.assertEqual((out / "creator-grid.bin").read_bytes(), b"KEEPGOOD")
            metadata = json.loads((out / "creator-grid.json").read_text())
            self.assertEqual(metadata["source_identity"]["sha256"], hashlib.sha256(cart).hexdigest())
            self.assertEqual(metadata["resources"][1]["offset"], 4)
            self.assertEqual(metadata["resources"][1]["logical_offset"], WINDOW + 4)
            self.assertEqual(json.loads((out / "overflow-proof.json").read_text()), stats)
            with self.assertRaisesRegex(ValueError, "fresh output"):
                emit(project, out, 4, [], [good], 8, 8)
            self.assertEqual((out / "creator-grid.bin").read_bytes(), b"KEEPGOOD")

    def test_concurrent_publication_target_refused(self):
        from tempfile import TemporaryDirectory
        from xgba_porymap_auto_spill import build_lock, emit

        with TemporaryDirectory() as directory:
            out = Path(directory) / "bundle"
            with build_lock(out, kind="output"):
                with self.assertRaisesRegex(ValueError, "already being published"):
                    emit(Path(directory), out, 0, [], [], 0, 0)
            self.assertFalse(out.exists())
