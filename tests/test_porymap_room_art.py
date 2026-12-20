"""Exercise the editor declarations and isolated lowering without a ROM."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import xgba_porymap_room_art as art
from xgba_porymap_snapshot import creator_snapshot
from xgba_porymap_auto_spill import Grid


class EditorRoomArt(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        self.put(art.HEADER, b"const struct Tileset gTileset_Lab =\n{\n"
                 b"    .tiles = gTilesetTiles_Lab,\n    .palettes = gTilesetPalettes_Lab,\n};\n")
        self.put(art.GRAPHICS, b'const u32 gTilesetTiles_Lab[] = INCGFX_U32("'
                 + art.SHEET.encode() + b'", ".4bpp.fastSmol", "-num_tiles 500 -Wnum_tiles");\n')
        self.put(art.LAYOUTS, json.dumps({"layouts": [
            {"id": "STOCK", "secondary_tileset": art.STOCK},
            *({"id": layout, "secondary_tileset": art.STOCK} for _, layout, _, _ in art.ROOMS)
        ]}).encode())
        self.put(art.SHEET, b"stock PNG placeholder")
        for file in ("metatiles.bin", "metatile_attributes.bin", *(f"palettes/{i:02d}.pal" for i in range(16))):
            self.put(Path(art.SHEET).parent / file, b"stock\n")
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "base")
        self.rev = self.git("rev-parse", "HEAD").decode().strip()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args])

    def put(self, path, data):
        path = self.root / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def install(self, gallery):
        with patch.object(art, "ROOT_TAG_SHA", self.rev):
            return art.install(self.root, gallery=gallery)

    def test_two_sources_visible_as_distinct_tilesets_but_not_linked_into_rom(self):
        names = self.install(gallery=True)
        for i, path in enumerate(names):
            self.put(path, f"art {i}".encode())
        current = {name: (self.root / name).read_bytes() for name in (art.HEADER, art.GRAPHICS, art.LAYOUTS, *names)}
        self.assertIn(b"gTileset_XgbaCedarRoom", current[art.HEADER])
        self.assertIn(b"gTileset_XgbaGallery0000", current[art.HEADER])
        self.assertNotEqual(current[names[0]], current[names[1]])
        self.assertIn(b".palettes = gTilesetPalettes_Lab", current[art.HEADER])
        self.put(Path(art.SHEET).parent / "palettes/00.pal", b"stock\r\n")
        with creator_snapshot(self.root, revision=self.rev) as (snapshot, unchanged):
            sheets = art.lower(snapshot)
            self.assertEqual(tuple(sheets.values()), tuple(str(x) for x in names))
            self.assertEqual(json.loads((snapshot / art.LAYOUTS).read_bytes()),
                             json.loads(self.git("show", "HEAD:" + art.LAYOUTS)))
            for path in (art.HEADER, art.GRAPHICS):
                self.assertEqual((snapshot/path).read_bytes(), self.git("show", "HEAD:" + path))
            unchanged()
        self.assertEqual(current, {name: (self.root/name).read_bytes() for name in current})

    def test_off_target_reuse_and_detached_declarations_are_rejected(self):
        self.install(gallery=False)
        path, data = art._layouts(self.root)
        label = data["layouts"][1]["secondary_tileset"]
        data["layouts"][0]["secondary_tileset"] = label
        art._save_layouts(path, data)
        with self.assertRaisesRegex(ValueError, "can only be assigned"):
            art.lower(self.root)
        data["layouts"][0]["secondary_tileset"] = art.STOCK
        data["layouts"][1]["secondary_tileset"] = art.STOCK
        art._save_layouts(path, data)
        with self.assertRaisesRegex(ValueError, "declared but not assigned"):
            art.lower(self.root)

    def test_substituted_declarations_and_palette_edits_are_rejected(self):
        self.install(gallery=False)
        path = self.root / art.GRAPHICS
        first = path.read_bytes()
        path.write_bytes(first.replace(b"xgba-cedar-room", b"wrong-file-room"))
        with self.assertRaisesRegex(ValueError, "declarations no longer match"):
            art.lower(self.root)
        path.write_bytes(first)
        self.put(Path(art.SHEET).parent / "palettes/01.pal", b"different colours\n")
        with self.assertRaisesRegex(ValueError, "original shared Lab"):
            art.lower(self.root)

    def test_missing_gallery_setup_writes_nothing(self):
        path, data = art._layouts(self.root)
        data["layouts"].pop()
        art._save_layouts(path, data)
        with self.assertRaisesRegex(ValueError, "prepare the linked"):
            self.install(gallery=True)
        self.assertFalse((self.root / Path(art.SHEET).parent.parent / "xgba-cedar-room").exists())
        self.assertEqual((self.root / art.HEADER).read_bytes(), self.git("show", "HEAD:" + art.HEADER))

    def test_selected_room_uses_its_reviewed_layout_not_a_demo_name(self):
        ident = "MAP_XGBA_MAPLE_OBSERVATORY"
        path, data = art._layouts(self.root)
        data["layouts"].append({"id": "LAYOUT_OBSERVATORY", "secondary_tileset": art.STOCK})
        art._save_layouts(path, data)
        grid = Grid(len(data["layouts"]), ident, "unique-grid.bin", 2, 2, b"G"*8)
        with patch.object(art, "ROOT_TAG_SHA", self.rev), patch("xgba_porymap_auto_spill.discover", return_value=[grid]):
            names = art.install(self.root, room=ident)
        source = self.root / names[0]
        self.assertEqual(source.read_bytes(), b"stock PNG placeholder")
        before = (self.root / art.LAYOUTS).read_bytes()
        with creator_snapshot(self.root, revision=self.rev) as (snapshot, unchanged):
            self.assertEqual(art.lower(snapshot, [grid]), {ident: str(names[0])})
            self.assertEqual(art._layouts(snapshot)[1]["layouts"][-1]["secondary_tileset"], art.STOCK)
            unchanged()
        self.assertEqual((self.root / art.LAYOUTS).read_bytes(), before)
        with self.assertRaisesRegex(ValueError, "must be an appended indoor"):
            art.lower(self.root)
        path, data = art._layouts(self.root)
        data["layouts"][0]["secondary_tileset"] = data["layouts"][-1]["secondary_tileset"]
        data["layouts"][-1]["secondary_tileset"] = art.STOCK
        art._save_layouts(path, data)
        with self.assertRaisesRegex(ValueError, "can only be assigned"):
            art.lower(self.root, [grid])

    def test_unreviewed_selection_does_not_write_declarations(self):
        before = (self.root / art.HEADER).read_bytes()
        with patch.object(art, "ROOT_TAG_SHA", self.rev), patch("xgba_porymap_auto_spill.discover", return_value=[]):
            with self.assertRaisesRegex(ValueError, "must be an appended indoor"):
                art.install(self.root, room="MAP_XGBA_MAPLE_OBSERVATORY")
            with self.assertRaisesRegex(ValueError, "choose a new"):
                art.install(self.root, room="MAP_ROUTE101")
        self.assertEqual((self.root / art.HEADER).read_bytes(), before)
