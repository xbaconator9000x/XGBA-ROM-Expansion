"""Convert one explicitly selected 4bpp sheet for a reviewed layout."""
from dataclasses import dataclass
from pathlib import Path
import subprocess
import tempfile

from xgba_creator_bundle import CEDAR_MAP, CREATOR_ROOM, GALLERY_MAP, SECONDARY_BYTES
from xgba_expansion_map_pages import safe_source_path
from xgba_porymap_creator import need, read

SHEET = "data/tilesets/secondary/lab/tiles.png"
LAYOUT = "LAYOUT_XGBA_CEDAR_ROOM"
GALLERY_SHEET = "data/tilesets/secondary/xgba-gallery-0000.png"
GALLERY_LAYOUT = "LAYOUT_XGBA_GALLERY_0000"


@dataclass(frozen=True)
class CedarTiles:
    index: int
    payload: bytes
    map_id: str = CEDAR_MAP


def stock_file(project, name):
    return subprocess.check_output(["git", "show", "HEAD:" + name], cwd=project)


def prepare_cedar_tiles(project, grids):
    return prepare_tiles(project, grids, CEDAR_MAP)


def prepare_tiles(project, grids, room, *, editor_sheet=None):
    """Convert the saved indexed sheet using the pinned engine converter.

    The caller owns an isolated snapshot. Restore its stock sheet only
    after conversion for the legacy path only; editor-only sheets use the
    unchanged Lab fallback and are not linked into the cartridge.
    """
    need(room in (CEDAR_MAP, GALLERY_MAP) or (editor_sheet and CREATOR_ROOM.fullmatch(room)),
         "unreviewed external secondary layout")
    legacy = room == CEDAR_MAP
    selected = next((entry for entry in grids if entry.map_id == room), None)
    need(selected is not None, f"external graphics require a linked {room}")
    row = read(project, "data/layouts/layouts.json")["layouts"][selected.index - 1]
    reviewed_layout = (row["id"] == (LAYOUT if legacy else GALLERY_LAYOUT)
                       if room in (CEDAR_MAP, GALLERY_MAP) else row["blockdata_filepath"] == selected.path)
    need(reviewed_layout and row["secondary_tileset"] == "gTileset_Lab",
         "external graphics require the original Lab fallback in the selected room")
    for name in ("src/data/tilesets/graphics.h", "src/data/tilesets/headers.h"):
        need(safe_source_path(project, name).read_bytes() == stock_file(project, name),
             "external Cedar tiles require the original Emerald tileset declarations")
    original = stock_file(project, SHEET)
    if not legacy or editor_sheet:
        need(safe_source_path(project, SHEET).read_bytes() == original,
             "restore the shared Lab graphics before using the separate gallery sheet")
    sheet = safe_source_path(project, editor_sheet or (SHEET if legacy else GALLERY_SHEET))
    authored = sheet.read_bytes()
    # Require the stock indexed layout, not a generic RGB PNG or size swap.
    need(authored[:8] == b"\x89PNG\r\n\x1a\n" and authored[8:29] == original[8:29],
         "save the Lab sheet as the original 128×256 indexed PNG")
    if editor_sheet and authored == original:
        return None
    need(authored != original, "the external sheet must differ from the stock Lab graphics")
    subprocess.run(["make", "-C", "tools/gbagfx"], cwd=project, check=True)
    converter = project / "tools/gbagfx/gbagfx"
    with tempfile.TemporaryDirectory(prefix="xgba-cedar-graphics-") as path:
        tmp = Path(path)
        (tmp/"stock.png").write_bytes(original)
        for source, target in ((sheet, tmp/"cedar.4bpp"), (tmp/"stock.png", tmp/"stock.4bpp")):
            subprocess.run([converter, source, target, "-num_tiles", "500", "-Wnum_tiles"],
                           cwd=project, check=True)
        tiles = (tmp/"cedar.4bpp").read_bytes()
        stock = (tmp/"stock.4bpp").read_bytes()
    need(len(tiles) == SECONDARY_BYTES and len(stock) == SECONDARY_BYTES and tiles != stock,
         "use 500 GBA tiles: change artwork in the first 500 and leave tiles 501–512 transparent")
    if legacy and not editor_sheet:
        sheet.write_bytes(original)
    return CedarTiles(selected.index, tiles, room)
