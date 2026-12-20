"""One explicitly selected Porymap-compatible secondary sheet, scoped to Cedar."""
from dataclasses import dataclass
from pathlib import Path
import subprocess
import tempfile

from xgba_creator_bundle import CEDAR_MAP, SECONDARY_BYTES
from xgba_expansion_map_pages import safe_source_path
from xgba_porymap_creator import need, read

SHEET = "data/tilesets/secondary/lab/tiles.png"
LAYOUT = "LAYOUT_XGBA_CEDAR_ROOM"


@dataclass(frozen=True)
class CedarTiles:
    index: int
    payload: bytes


def stock_file(project, name):
    return subprocess.check_output(["git", "show", "HEAD:" + name], cwd=project)


def prepare_cedar_tiles(project, grids):
    """Convert the saved indexed sheet using the pinned engine converter.

    The caller owns an isolated snapshot. Restore its stock sheet only
    after conversion, so every other Lab user and the fallback stay stock.
    """
    cedar = next((entry for entry in grids if entry.map_id == CEDAR_MAP), None)
    need(cedar is not None, "external Cedar tiles require a linked Cedar Room")
    row = read(project, "data/layouts/layouts.json")["layouts"][cedar.index - 1]
    need(row["id"] == LAYOUT and row["secondary_tileset"] == "gTileset_Lab",
         "external Cedar tiles require the original Lab secondary tileset in Cedar")
    for name in ("src/data/tilesets/graphics.h", "src/data/tilesets/headers.h"):
        need(safe_source_path(project, name).read_bytes() == stock_file(project, name),
             "external Cedar tiles require the original Emerald tileset declarations")
    sheet = safe_source_path(project, SHEET)
    original = stock_file(project, SHEET)
    authored = sheet.read_bytes()
    # Require the stock indexed layout, not a generic RGB PNG or size swap.
    need(authored[:8] == b"\x89PNG\r\n\x1a\n" and authored[8:29] == original[8:29],
         "save the Lab sheet as the original 128×256 indexed PNG")
    need(authored != original, "the Lab secondary graphics have no saved edits")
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
         "the saved Lab sheet must change pixels in the first 500 GBA tiles")
    sheet.write_bytes(original)
    return CedarTiles(cedar.index, tiles)
