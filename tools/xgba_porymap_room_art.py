"""Project-local Porymap secondary tilesets for the reviewed XGBA rooms."""
import json
import re
import subprocess
from pathlib import Path

from xgba_expansion_map_pages import ROOT_TAG_SHA, safe_source_path
from xgba_porymap_cedar_tiles import GALLERY_LAYOUT, LAYOUT, SHEET, stock_file
from xgba_creator_bundle import CEDAR_MAP, CREATOR_ROOM, GALLERY_MAP, MAX_SECONDARY_ROOMS, SECONDARY_MAPS
from xgba_porymap_creator import need, read

LAYOUTS = "data/layouts/layouts.json"
HEADER = "src/data/tilesets/headers.h"
GRAPHICS = "src/data/tilesets/graphics.h"
STOCK = "gTileset_Lab"
CUSTOM_PREFIX = "XgbaArt_"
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
    data = read(project, LAYOUTS)
    return path, data


def _save_layouts(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def _choice(room, data, grids):
    need(isinstance(room, str) and CREATOR_ROOM.fullmatch(room) and room not in SECONDARY_MAPS,
         "choose a new MAP_XGBA_… ID (not Cedar Room or Gallery 0000)")
    entry = next((grid for grid in grids if grid.map_id == room), None)
    need(entry is not None,
         f"{room} must be an appended indoor Lab room with its own layout, reciprocal warps and no events")
    suffix = room.removeprefix("MAP_XGBA_")
    return room, data["layouts"][entry.index - 1]["id"], CUSTOM_PREFIX + suffix, "xgba-art-" + suffix.lower()


def install(project, *, gallery=False, room=None):
    """Prepare source files for Porymap; do not touch the shared Lab art."""
    project = project.resolve()
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=project, text=True).strip()
    need(Path(git("rev-parse", "--show-toplevel")) == project, "select the root of the saved Porymap Git project")
    head = git("rev-parse", "--verify", "HEAD")
    need(head == ROOT_TAG_SHA, "unverified Porymap project commit")
    path, data = _layouts(project)
    selected = ROOMS if gallery else ROOMS[:1]
    if room is not None:
        from xgba_porymap_auto_spill import discover
        selected = (_choice(room, data, discover(project, cedar_native_guide=True)),)
    clean, editor = _source(project, selected)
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


def lower(project, grids=()):
    """Only in a build snapshot: replace recognised editor-only bindings with stock."""
    path, data = _layouts(project)
    selected = []
    found = {}
    variants = ROOMS
    prefix = "gTileset_" + CUSTOM_PREFIX
    labels = (row.get("secondary_tileset") for row in data["layouts"])
    custom = {label for label in labels if isinstance(label, str) and label.startswith(prefix)}
    need(len(custom) <= 1, "only one creator-selected room art sheet is supported")
    if custom:
        token, = custom
        variants += (_choice("MAP_XGBA_" + token.removeprefix(prefix), data, grids),)
    for room, layout, token, directory in variants:
        rows = [x for x in data["layouts"] if x.get("secondary_tileset") == "gTileset_" + token]
        if not rows:
            continue
        need(len(rows) == 1 and rows[0]["id"] == layout,
             f"{token} can only be assigned to {layout}")
        found[room] = _sheet(directory)
        selected.append((room, layout, token, directory))
    need(len(selected) <= MAX_SECONDARY_ROOMS, "a bundle can contain at most two room art sheets")
    if not selected:
        declarations = b"".join(safe_source_path(project, name).read_bytes() for name in (HEADER, GRAPHICS))
        need(not any(alias in declarations for alias in
                     (prefix.encode(), ("gTilesetTiles_" + CUSTOM_PREFIX).encode(),
                      *(f"gTileset_{token}".encode() for _, _, token, _ in ROOMS),
                      *(f"gTilesetTiles_{token}".encode() for _, _, token, _ in ROOMS))),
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
