import struct
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_hns_route35_preflight import GOLDENROD, GATE, ROUTE, verify_path
from xgba_hns_goldenrod_preflight import remap_layers


class Route35PreflightTest(unittest.TestCase):
    def test_original_gate_is_not_a_direct_walkable_seam(self):
        warps = {
            GOLDENROD: [(33,7,0,0,6,22),(34,7,0,0,6,22)],
            GATE: [(7,9,0,0,4,0),(7,1,0,0,17,0)],
            ROUTE: [(13,48,0,1,6,22),(14,48,0,1,6,22)],
        }
        grids = {GOLDENROD: b"\0\x04"*58*46, ROUTE: b"\0\0"*40*49}
        verify_path(warps, grids)
        grids[GOLDENROD] = b"\0\0"*58*46
        with self.assertRaisesRegex(ValueError,"open direct"):
            verify_path(warps, grids)
        warps[GATE].reverse()
        with self.assertRaisesRegex(ValueError,"warp layout"):
            verify_path(warps, grids)


    def test_shared_metatile_indices_stay_identical_across_maps(self):
        words = lambda v: struct.pack("<H",v)
        tiles = (tuple(range(24)), ())
        attrs = ((0, 4096, 8192), ())
        left = remap_layers(words(0x3002),words(1)*4,tiles,attrs,width=1,height=1,shared_ids=(0,1,2))
        right = remap_layers(words(0x3002),words(0)*4,tiles,attrs,width=1,height=1,shared_ids=(0,1,2))
        assert left[0] == right[0] == words(0x3002)
        assert left[2:] == right[2:]
        with self.assertRaisesRegex(ValueError,"omits"):
            remap_layers(words(2),words(0)*4,tiles,attrs,width=1,height=1,shared_ids=(0,1))
