import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from xgba_tre_room_port import digest, port, read_exact_pages, repack_map
from xgba_tre_scene_preflight import SOURCE_HASH


class TreRoomPortTests(unittest.TestCase):
    def sample(self):
        original = (0x3000, 0x3400 | 641)
        data = struct.pack("<342H", *(original * 171))
        border = struct.pack("<4H", *(original * 2))
        layer0 = struct.pack("<12H", *range(12))
        layer1 = struct.pack("<12H", *(640 + x for x in range(12)))
        return data, border, (layer0, bytes(24) + layer1), (bytes(2), bytes(4))

    def test_copy_all_layers_and_untouched_movement_bits(self):
        grid, border, defs, attrs = self.sample()
        new, new_border, table, ids = repack_map(grid, border, defs, attrs)
        self.assertEqual(ids, [0, 641])
        self.assertEqual(table, defs[0] + defs[1][24:])
        for old, changed in [(grid, new), (border, new_border)]:
            for (a,), (b,) in zip(struct.iter_unpack("<H", old), struct.iter_unpack("<H", changed)):
                self.assertEqual(a & 0xfc00, b & 0xfc00)
                self.assertEqual(a & 1023, ids[b & 1023])

    def test_reject_out_of_range_palette_and_unknown_behaviour(self):
        grid, border, defs, attrs = self.sample()
        with self.assertRaisesRegex(ValueError, "behaviour"):
            repack_map(grid, border, defs, (b"\xff\xff", attrs[1]))
        with self.assertRaisesRegex(ValueError, "palette"):
            repack_map(grid, border, (b"\x00\xd0" + defs[0][2:], defs[1]), attrs)

    def test_split_tiles_at_emerald_boundary_without_changing_any_bytes(self):
        grid, border, definitions, attrs = self.sample()
        p, q = b"\xa5" * (640 * 32), b"\x5a" * (384 * 32)
        pages, ids = port({
            "map.bin": grid, "border.bin": border,
            "primary-metatiles.bin": definitions[0], "secondary-metatiles.bin": definitions[1],
            "primary-attributes.bin": attrs[0], "secondary-attributes.bin": attrs[1],
            "primary-tiles.4bpp": p, "secondary-tiles.4bpp": q,
            "primary-palettes.gbapal": bytes([1])*416, "secondary-palettes.gbapal": bytes([2])*416,
            "npc.frames.4bpp": bytes(2304), "npc.palette.gbapal": bytes(32),
        })
        self.assertEqual(pages["primary.00"] + pages["secondary.00"], p + q)
        self.assertEqual(pages["palette.00"], bytes([1])*192 + bytes([2])*224)
        self.assertEqual(len(pages["layers.00"]), 64 * 24)
        self.assertEqual(pages["layers.00"][len(ids)*24:], bytes((64-len(ids))*24))

    def test_private_reader_rejects_tampering(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            name, data = "map.bin.00", b"one page"
            (p / name).write_bytes(data)
            proof = dict(source_sha256=SOURCE_HASH, map=[8,2], dimensions=[18,19], metatile_bytes=24,
                         npc_graphics=280, pages=[dict(file=name, id="tre306.08.02."+name,
                                                     size=len(data), sha256=digest(data))])
            (p / "private-scene-proof.json").write_text(json.dumps(proof))
            self.assertEqual(read_exact_pages(p), {"map.bin": data})
            (p / name).write_bytes(b"one fake")
            with self.assertRaisesRegex(ValueError, "integrity"):
                read_exact_pages(p)

    def test_native_camera_retains_stock_fallback_and_priority_order(self):
        from xgba_tre_room_port import patched_field_camera
        old = ('#include "global.h"\n    if (metatileId > NUM_METATILES_TOTAL)\n'
               '    DrawMetatile(MapGridGetMetatileLayerTypeAt(x, y), metatiles + metatileId * NUM_TILES_PER_METATILE, offset);\n')
        new = patched_field_camera(old)
        self.assertIn("gOverworldTilemapBuffer_Bg3[dest] = tre[i];", new)
        self.assertIn("gOverworldTilemapBuffer_Bg2[dest] = tre[4u + i];", new)
        self.assertIn("gOverworldTilemapBuffer_Bg1[dest] = tre[8u + i];", new)
        self.assertIn("DrawMetatile(MapGridGetMetatileLayerTypeAt", new)
        with self.assertRaisesRegex(ValueError, "camera changed"):
            patched_field_camera(old.replace("metatileId >", "metatileId >= "))
