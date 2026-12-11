from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from xgba_tre_scene_preflight import metatile_span, smol_extent


class TreScenePreflightTests(unittest.TestCase):
    def test_static_tiles_smol_extent_is_bounded(self):
        self.assertEqual(smol_extent((5120 << 4) | 6, 11 << 6), (76, 20480))
        # Mode 1 stores both symbol and instruction data inline.
        self.assertEqual(smol_extent((3 << 18) | (8 << 4) | 1, 7 << 19), (24, 32))

    def test_unsupported_or_invalid_sizes_are_rejected(self):
        for h0 in (0, 7, 8, 9, 1, (9 << 4) | 1, (5130 << 4) | 4):
            with self.subTest(h0=h0):
                with self.assertRaises(ValueError):
                    smol_extent(h0, 0)

    def test_triple_layer_metatiles_require_exact_source_boundaries(self):
        self.assertEqual(metatile_span(0x2000, 0x1B00, 0x5C00), 640)
        self.assertEqual(metatile_span(0x2000, 0x1DFC, 0x3830), 258)
        for next_span in (0, 16 * 640, 640 * 24 - 1, 640 * 24 + 1):
            with self.assertRaisesRegex(ValueError, "triple-layer"):
                metatile_span(0x2000, 0x1B00, 0x2000 + next_span)
