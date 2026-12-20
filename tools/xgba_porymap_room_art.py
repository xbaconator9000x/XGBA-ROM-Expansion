"""Project-local Porymap secondary tilesets for the reviewed XGBA rooms."""
import json
import re
import subprocess
from pathlib import Path

from xgba_expansion_map_pages import ROOT_TAG_SHA, safe_source_path
from xgba_porymap_cedar_tiles import GALLERY_LAYOUT, LAYOUT, SHEET, stock_file
from xgba_creator_bundle import CEDAR_MAP, GALLERY_MAP
from xgba_porymap_creator import need

LAYOUTS = "data/layouts/layouts.json"
HEADER = "src/data/tilesets/headers.h"
GRAPHICS = "src/data/tilesets/graphics.h"
STOCK = "gTileset_Lab"
# Keep stock palettes, attributes and metatiles. Only tile pixels stream.
ROOMS = (
    (CEDAR_MAP, LAYOUT, "XgbaCedarRoom", "xgba-cedar-room"),
    (GALLERY_MAP, GALLERY_LAYOUT, "XgbaGallery0000", "xgba-gallery-room"),
)


def _sheet(directory):
    return f"data/tilesets/secondary/{directory}/tiles.png"


def _source(project, selected):
    clean = {path: stock_file(project, path) for path in (HEADER, GRAPHICS)}
    output = dict(clean)
    for _, _, token, directory in selected:
        declarations = {
            HEADER: (rb"(?m)^const struct Tileset gTileset_Lab =\r?\n\{[^}]+\};",
                     lambda b: b.replace(b"gTileset_Lab", f"gTileset_{token}".encode())
                                .replace(b"gTilesetTiles_Lab", f"gTilesetTiles_{token}".encode())),
            GRAPHICS: (rb"(?m)^const u32 gTilesetTiles_Lab\[\][^\r\n]+;",
                       lambda b: b.replace(b"gTilesetTiles_Lab", f"gTilesetTiles_{token}".encode())
                                  .replace(SHEET.encode(), _sheet(directory).encode())),
        }
        for name, (pattern, edit) in declarations.items():
            matches = re.findall(pattern, clean[name])
            need(len(matches) == 1, "pinned Lab tileset template changed")
            output[name] += b"\n" + edit(matches[0]) + b"\n"
    return clean, output


def _layouts(project):
    path = safe_source_path(project, LAYOUTS)
    data = json.loads(path.read_bytes())
    return path, data


def _save_layouts(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def install(project, *, gallery=False):
    """Prepare source files for Porymap; do not touch the shared Lab art."""
    project = project.resolve()
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=project, text=True).strip()
    need(Path(git("rev-parse", "--show-toplevel")) == project, "select the root of the saved Porymap Git project")
    head = git("rev-parse", "--verify", "HEAD")
    need(head == ROOT_TAG_SHA, "unverified Porymap project commit")
    selected = ROOMS if gallery else ROOMS[:1]
    clean, editor = _source(project, selected)
    path, data = _layouts(project)
    originals = dict((x["id"], x) for x in data["layouts"])
    need(len(originals) == len(data["layouts"]), "duplicate layout ID")
    source = {name: safe_source_path(project, name) for name in clean}
    need(all(p.read_bytes() == clean[name] for name, p in source.items()),
         "room art setup needs the stock Lab declarations; use a fresh project or keep your current setup")
    stock_png = stock_file(project, SHEET)
    need(safe_source_path(project, SHEET).read_bytes() == stock_png, "restore shared Lab art before room art setup")
    outputs = []
    for _, layout, token, directory in selected:
        row = originals.get(layout)
        need(row is not None and row["secondary_tileset"] == STOCK, f"prepare the linked {layout} layout first")
        dst = project / _sheet(directory)
        need(dst.resolve() == dst, "room art setup does not follow symlinks")
        need(not dst.parent.exists(), f"room art folder already exists: {dst.parent.name}")
        outputs.append((row, token, dst))
    for row, token, dst in outputs:
        dst.parent.mkdir()
        dst.write_bytes(stock_png)
        row["secondary_tileset"] = "gTileset_" + token
    for name, file in source.items():
        file.write_bytes(editor[name])
    _save_layouts(path, data)
    return tuple(dst.relative_to(project) for _, _, dst in outputs)


def lower(project):
    """Only in a build snapshot: replace recognised editor-only bindings with stock."""
    path, data = _layouts(project)
    selected = []
    found = {}
    for room, layout, token, directory in ROOMS:
        rows = [x for x in data["layouts"] if x.get("secondary_tileset") == "gTileset_" + token]
        if not rows:
            continue
        need(len(rows) == 1 and rows[0]["id"] == layout,
             f"{token} can only be assigned to {layout}")
        found[room] = _sheet(directory)
        selected.append((room, layout, token, directory))
    if not selected:
        header = safe_source_path(project, HEADER).read_bytes()
        need(not any(f"gTileset_{token}".encode() in header for _, _, token, _ in ROOMS),
             "room art is declared but not assigned; restore each room's tileset in Porymap")
        return found
    clean, editor = _source(project, selected)
    files = {name: safe_source_path(project, name) for name in clean}
    need(all(p.read_bytes() == editor[name] for name, p in files.items()),
         "room-art declarations no longer match setup; only the indexed tile sheets can be edited")
    base = "data/tilesets/secondary/lab/"
    auxiliaries = ["metatiles.bin", "metatile_attributes.bin", *(f"palettes/{i:02d}.pal" for i in range(16))]
    def lab_bytes(file, data):
        # The checkout may use CRLF for text palettes; colours remain identical.
        return data.replace(b"\r\n", b"\n") if file.endswith(".pal") else data
    need(all(lab_bytes(file, safe_source_path(project, base + file).read_bytes())
             == lab_bytes(file, stock_file(project, base + file))
             for file in ["tiles.png", *auxiliaries]),
         "room art requires the original shared Lab tiles, metatiles and palettes")
    for row in data["layouts"]:
        if row.get("secondary_tileset") in {"gTileset_" + token for _, _, token, _ in selected}:
            row["secondary_tileset"] = STOCK
    for name, file in files.items():
        file.write_bytes(clean[name])
    _save_layouts(path, data)
    return found
