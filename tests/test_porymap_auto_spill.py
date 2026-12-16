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
