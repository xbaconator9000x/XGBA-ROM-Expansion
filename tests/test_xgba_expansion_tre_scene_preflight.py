from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from xgba_tre_scene_preflight import original_npc_art, metatile_span, smol_extent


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

    def test_npc_source_matches_graphics_and_palette_tags(self):
        import struct
        from unittest.mock import patch

        class Rom:
            data = bytearray(0x1600)
            def span(self, offset, length):
                return 0 <= offset <= len(self.data) - length
            def pointer(self, ptr, size):
                offset = ptr - 0x8000000
                return offset if self.span(offset, size) else None

        rom = Rom()
        struct.pack_into("<I", rom.data, 0x10, 0x8000050)
        struct.pack_into("<6H", rom.data, 0x50, 0xffff, 0x1127, 0, 256, 16, 32)
        struct.pack_into("<I", rom.data, 0x50 + 28, 0x8000100)
        struct.pack_into("<IH", rom.data, 0x30, 0x8000200, 0x1127)
        for i in range(9):
            ofs = 0x300 + i * 256
            rom.data[ofs:ofs + 256] = bytes([i]) * 256
            struct.pack_into("<II", rom.data, 0x100 + i * 8, 0x8000000 + ofs, 256)
        with patch("xgba_tre_scene_preflight.DONOR_GFX_TABLE", 0x10), patch(
            "xgba_tre_scene_preflight.DONOR_OBJ_PALETTE_RECORD", 0x30
        ):
            result = original_npc_art(rom, 0)
            self.assertEqual(result["npc.frames.4bpp"], b"".join(bytes([i]) * 256 for i in range(9)))
            self.assertEqual(len(result["npc.palette.gbapal"]), 32)
            struct.pack_into("<H", rom.data, 0x34, 0x9999)
            with self.assertRaisesRegex(ValueError, "palette tag"):
                original_npc_art(rom, 0)
