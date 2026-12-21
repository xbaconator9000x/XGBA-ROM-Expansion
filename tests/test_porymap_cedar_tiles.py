"""Native bundle metadata and launcher compatibility without a commercial ROM."""
import json
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
from xgba_creator_bundle import CEDAR_MAP, GALLERY_MAP, SECONDARY_BYTES, verify_bundle
from xgba_porymap_auto_spill import Grid, emit
from xgba_porymap_cedar_tiles import CedarTiles, GALLERY_LAYOUT, GALLERY_SHEET, SHEET, prepare_tiles


@unittest.skipUnless(sys.platform == "linux", "creator player is Linux only")
class CedarTilesTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root/"pokeemerald.gba").write_bytes(b"placeholder ROM")
        self.bundle = self.root/"bundle"
        self.rom_len = 15
        self.tiles = bytes(range(250)) * 64
        self.grid = Grid(786, CEDAR_MAP, "grid.bin", 2, 2, b"G"*8)
        emit(self.root, self.bundle, self.rom_len, [], [self.grid], self.rom_len, self.rom_len,
             (CedarTiles(self.grid.index, self.tiles),))

    def test_one_typed_tile_resource_and_grid_can_use_the_same_layout(self):
        info = verify_bundle(self.bundle)
        self.assertEqual(info.grid_count, 1)
        self.assertEqual(info.secondary_bytes, SECONDARY_BYTES)
        self.assertEqual(info.secondary_room, CEDAR_MAP)
        self.assertEqual(info.external_rooms, (CEDAR_MAP,))
        self.assertEqual(info.entries[0][:3], (0, 786, 8))
        self.assertEqual(info.entries[1][:3], (1, 786, SECONDARY_BYTES))
        self.assertEqual(info.entries[1][3], hashlib.sha256(self.tiles).digest())

    def test_non_cedar_mismatch_size_duplicates_and_corruption_are_refused(self):
        manifest = self.bundle/"creator-grid.json"
        pack = self.bundle/"creator-grid.bin"
        before = manifest.read_text()
        for edits in ({"map_id":"MAP_ROUTE101"}, {"id":"rhh.s.0313.00"},
                      {"id":"rhh.p.0312.00"}, {"id":"rhh.s.0000.00"}, {"length":15968}):
            with self.subTest(edits=edits):
                obj = json.loads(before)
                obj["resources"][1].update(edits)
                manifest.write_text(json.dumps(obj))
                with self.assertRaises(ValueError):
                    verify_bundle(self.bundle)
        obj = json.loads(before)
        obj["resources"].append(dict(obj["resources"][1], id="rhh.s.0313.00"))
        manifest.write_text(json.dumps(obj))
        with self.assertRaisesRegex(ValueError, "duplicate resource record"):
            verify_bundle(self.bundle)
        manifest.write_text(before)
        pack.write_bytes(b"G"*8 + self.tiles[:-1] + b"!")
        with self.assertRaisesRegex(ValueError, "differs at MAP_XGBA_CEDAR_ROOM"):
            verify_bundle(self.bundle)

    def test_gallery_graphics_are_a_separate_authoring_file(self):
        stock = b"\x89PNG\r\n\x1a\n" + b"header".ljust(21) + b"stock"
        art = stock[:29] + b"authored original art"
        for name, data in ((SHEET, stock), (GALLERY_SHEET, art),
                           ("src/data/tilesets/graphics.h", b"anchor"),
                           ("src/data/tilesets/headers.h", b"anchor")):
            path = self.root/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        layouts = self.root/"data/layouts/layouts.json"
        layouts.parent.mkdir(parents=True, exist_ok=True)
        layouts.write_text(json.dumps({"layouts": [
            {"id": GALLERY_LAYOUT, "secondary_tileset": "gTileset_Lab"}]}))
        entry = Grid(1, GALLERY_MAP, "unused", 2, 2, b"gallery!")

        def convert(argv, **kwargs):
            if argv[0] != "make":
                sheet, output = map(Path, argv[1:3])
                output.write_bytes(self.tiles if sheet.read_bytes() == art else b"0"*SECONDARY_BYTES)
        with patch("xgba_porymap_cedar_tiles.stock_file", side_effect=lambda root,name:
                   stock if name == SHEET else b"anchor"), patch("xgba_porymap_cedar_tiles.subprocess.run", side_effect=convert):
            self.assertEqual(prepare_tiles(self.root, [entry], GALLERY_MAP),
                             CedarTiles(1, self.tiles, GALLERY_MAP))
            self.assertEqual((self.root/SHEET).read_bytes(), stock)
            self.assertEqual((self.root/GALLERY_SHEET).read_bytes(), art)
            (self.root/SHEET).write_bytes(art)
            with self.assertRaisesRegex(ValueError, "restore the shared Lab"):
                prepare_tiles(self.root, [entry], GALLERY_MAP)
            with self.assertRaisesRegex(ValueError, "require a linked"):
                prepare_tiles(self.root, [self.grid], GALLERY_MAP)

    def test_unedited_editor_sheet_stays_stock_without_running_converter(self):
        stock = b"\x89PNG\r\n\x1a\n" + b"header".ljust(21) + b"stock"
        path = "data/tilesets/secondary/xgba-gallery-room/tiles.png"
        for name, data in ((SHEET, stock), (path, stock),
                           ("src/data/tilesets/graphics.h", b"anchor"),
                           ("src/data/tilesets/headers.h", b"anchor")):
            item = self.root / name
            item.parent.mkdir(parents=True, exist_ok=True)
            item.write_bytes(data)
        layouts = self.root / "data/layouts/layouts.json"
        layouts.parent.mkdir(parents=True)
        layouts.write_text(json.dumps({"layouts": [
            {"id": GALLERY_LAYOUT, "secondary_tileset": "gTileset_Lab"}]}))
        grid = Grid(1, GALLERY_MAP, "unused", 2, 2, b"gallery!")
        with patch("xgba_porymap_cedar_tiles.stock_file",
                   side_effect=lambda root, name: stock if name == SHEET else b"anchor"), \
             patch("xgba_porymap_cedar_tiles.subprocess.run") as convert:
            self.assertIsNone(prepare_tiles(self.root, [grid], GALLERY_MAP, editor_sheet=path))
            convert.assert_not_called()

    def test_gallery_page_addresses_its_own_grid_without_changing_player_protocol(self):
        gallery = Grid(787, GALLERY_MAP, "grid2.bin", 2, 2, b"L"*8)
        bundle = self.root/"gallery-bundle"
        stats = emit(self.root, bundle, self.rom_len, [], [self.grid, gallery], self.rom_len,
                     self.rom_len, (CedarTiles(gallery.index, self.tiles, GALLERY_MAP),))
        self.assertEqual(stats["external_secondary_room"], GALLERY_MAP)
        info = verify_bundle(bundle)
        self.assertEqual(info.secondary_room, GALLERY_MAP)
        self.assertEqual(info.entries[-1][:3], (1, 787, SECONDARY_BYTES))
        manifest = bundle/"creator-grid.json"
        obj = json.loads(manifest.read_text())
        obj["resources"][-1]["id"] = "rhh.s.0312.00"
        manifest.write_text(json.dumps(obj))
        with self.assertRaisesRegex(ValueError, "same layout"):
            verify_bundle(bundle)

    def test_two_independent_sheets_require_v3_without_affecting_single_sheet(self):
        gallery = Grid(787, GALLERY_MAP, "grid2.bin", 2, 2, b"L"*8)
        other = self.tiles[::-1]
        out = self.root/"dual"
        emit(self.root, out, self.rom_len, [], [self.grid, gallery], self.rom_len,
             self.rom_len, (CedarTiles(786, self.tiles), CedarTiles(787, other, GALLERY_MAP)))
        verified = verify_bundle(out)
        self.assertEqual(verified.secondary_rooms, (CEDAR_MAP, GALLERY_MAP))
        self.assertEqual(verified.secondary_bytes, 32000)
        self.assertEqual([row[:3] for row in verified.entries],
                         [(0, 786, 8), (0, 787, 8), (1, 786, 16000), (1, 787, 16000)])
        self.assertEqual(verified.entries[3][3], hashlib.sha256(other).digest())

        app = self.root/"player"
        app.write_text("#!/bin/sh\necho XGBA-CREATOR-SDL-2\n")
        app.chmod(0o700)
        argv = [sys.executable, TOOLS/"xgba_creator.py", "play", out, "--emulator", app]
        old = subprocess.run(argv, capture_output=True, text=True, timeout=10)
        self.assertIn("newer XGBA creator player", old.stderr)
        self.assertFalse((out/"creator.sav").exists())
        app.write_text(f"""#!{sys.executable}
import hashlib, os, struct, sys
if sys.argv[1:] == ["--xgba-creator-abi"]:
    print("XGBA-CREATOR-SDL-3")
    sys.exit()
magic, pack, _, rows, _ = struct.unpack("<4sIII32s", sys.stdin.buffer.read(48))
assert magic == b"XCP3" and rows == 4
for expect in ((0, 786, 8), (0, 787, 8), (1, 786, 16000), (1, 787, 16000)):
    kind, slot, length, digest = struct.unpack("<BHH32s", sys.stdin.buffer.read(37))
    assert (kind, slot, length) == expect
    assert hashlib.sha256(os.read(pack, length)).digest() == digest
assert not sys.stdin.buffer.read()
""")
        new = subprocess.run(argv, capture_output=True, text=True, timeout=10)
        self.assertEqual(new.returncode, 0, new.stderr)

    def test_legacy_player_needs_upgrade_before_save_and_v2_gets_typed_rows(self):
        app = self.root/"player"
        app.write_text("#!/bin/sh\necho XGBA-CREATOR-SDL-1\n")
        app.chmod(0o700)

        def launch():
            return subprocess.run([sys.executable, TOOLS/"xgba_creator.py", "play",
                                   self.bundle, "--emulator", app],
                                  capture_output=True, text=True, timeout=10)
        self.assertIn("newer XGBA creator player", launch().stderr)
        self.assertFalse((self.bundle/"creator.sav").exists())
        app.write_text(f"""#!{sys.executable}
import os, struct, sys
if sys.argv[1:] == ["--xgba-creator-abi"]:
    print("XGBA-CREATOR-SDL-2")
    sys.exit()
magic, pack, save, n, _ = struct.unpack("<4sIII32s", sys.stdin.buffer.read(48))
assert magic == b"XCP2" and n == 2
for expect in ((0, 786, 8), (1, 786, 16000)):
    kind, slot, length, _ = struct.unpack("<BHH32s", sys.stdin.buffer.read(37))
    assert (kind, slot, length) == expect
    assert len(os.read(pack, length)) == length
assert not sys.stdin.buffer.read()
assert os.fstat(save).st_size == 0
""")
        self.assertEqual((run := launch()).returncode, 0, run.stderr)

    def test_selected_room_routes_to_its_own_slot_and_preserves_legacy_art(self):
        ident = "MAP_XGBA_MAPLE_OBSERVATORY"
        extra = Grid(787, ident, "maple.bin", 2, 2, b"M"*8)
        bundle = self.root / "selected"
        emit(self.root, bundle, self.rom_len, [], [self.grid, extra], self.rom_len, self.rom_len,
             (CedarTiles(786, self.tiles), CedarTiles(787, self.tiles[::-1], ident)))
        result = verify_bundle(bundle)
        self.assertEqual(result.secondary_rooms, (CEDAR_MAP, ident))
        self.assertEqual(result.entries[-1][:3], (1, 787, SECONDARY_BYTES))
        manifest = bundle / "creator-grid.json"
        data = json.loads(manifest.read_text())
        data["resources"][-1]["map_id"] = "MAP_XGBA_OTHER_ROOM"
        with self.assertRaisesRegex(ValueError, "same layout"):
            manifest.write_text(json.dumps(data))
            verify_bundle(bundle)
        third = self.root / "third"
        with self.assertRaisesRegex(ValueError, "duplicate resource"):
            emit(self.root, third, self.rom_len, [], [self.grid, extra], self.rom_len, self.rom_len,
                 (CedarTiles(786, self.tiles), CedarTiles(787, self.tiles, ident), CedarTiles(788, self.tiles, GALLERY_MAP)))
        self.assertFalse(third.exists())

        with self.assertRaisesRegex(ValueError, "duplicate resource"):
            emit(self.root, third, self.rom_len, [], [extra], self.rom_len, self.rom_len,
                 (CedarTiles(787, self.tiles, ident), CedarTiles(788, self.tiles, "MAP_XGBA_OTHER_ROOM")))
        self.assertFalse(third.exists())
