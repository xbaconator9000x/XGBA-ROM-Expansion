"""Generate and audit a densely populated XGBA sidecar for the Cedar replay."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import shutil
import struct
import tempfile

from xgba_expansion_map_pages import PAGE, WINDOW, source_layout


WIDTH, HEIGHT = 88, 80
GALLERIES = 2400
WORDS = {0x3202, 0x0608, 0x060A, 0x0632, 0x062C, 0x062D,
         0x0634, 0x0635, 0x323D, 0x323E}
GUARDS = struct.Struct(f"<{WIDTH * HEIGHT}H")


def gallery(index: int) -> bytes:
    """Create a whole designed map grid (clear corridors; movable shelving)."""
    rng = random.Random(index ^ 0xCEDAA0)
    grid = [[0x3202] * WIDTH for _ in range(HEIGHT)]
    grid[0] = [0x0608] * WIDTH
    grid[1] = [0x060A] * WIDTH
    grid[-1] = [0x0632] * WIDTH
    for row in grid[2:-1]:
        row[0] = row[-1] = 0x0632
    # Eleven columns of candidate 2x3 shelf units with 5 cells of clearance
    # between pillars. Keep a whole east-west row and north-south aisle clear.
    for y in range(5, HEIGHT - 5, 6):
        if 36 <= y <= 44:
            continue
        for x in range(5, WIDTH - 5, 7):
            if 39 <= x <= 47:
                continue
            if rng.randrange(7) >= (index % 4) + 1:
                continue
            grid[y][x:x+2] = [0x062C, 0x062D]
            grid[y+1][x:x+2] = [0x0634, 0x0635]
            grid[y+2][x:x+2] = [0x323D, 0x323E]
    return GUARDS.pack(*(word for row in grid for word in row))


def fingerprint(x):
    return sha256(x).hexdigest()


def source_pack(bundle):
    doc = json.loads((bundle/"creator-grid.json").read_text())
    entry, = doc["resources"]
    if entry["id"] != "rhh.m.0312.00" or entry["length"] != 338:
        raise ValueError("expected emitted Cedar Room grid")
    rom = bundle/"creator.gba"
    if rom.stat().st_size != WINDOW or fingerprint(rom.read_bytes()) != doc["source_identity"]["sha256"]:
        raise ValueError("base cartridge identity mismatch")
    with (bundle/doc["data_file"]).open("rb") as handle:
        handle.seek(entry["offset"])
        cedar = handle.read(entry["length"])
    if fingerprint(cedar) != entry["sha256"]:
        raise ValueError("Cedar Room page corrupted before the dense pack was assembled")
    return doc, rom, cedar


def assemble(bundle, authored, output):
    doc, rom, cedar = source_pack(bundle)
    lid, row, raw_town = source_layout(authored, "emerald", "LAYOUT_LITTLEROOT_TOWN")
    if lid != 10 or (row["width"], row["height"]) != (20,20):
        raise ValueError("unexpected Littleroot source layout")
    out = output.resolve()
    if out.exists():
        raise ValueError("choose a fresh output location")
    tmpdir = out.parent
    tmpdir.mkdir(parents=True, exist_ok=True)
    items = []
    with tempfile.TemporaryDirectory(prefix=".xgba-dense-", dir=tmpdir) as tmp:
        stage = Path(tmp)/"bundle"
        stage.mkdir()
        shutil.copyfile(rom, stage/rom.name)
        path = stage/"creator-grid.bin"
        with path.open("xb") as stream:
            def emit(identity, data, width, height, category):
                row = dict(id=identity, offset=stream.tell(), length=len(data),
                           sha256=fingerprint(data), width=width, height=height, category=category)
                items.append(row)
                if stream.write(data) != len(data):
                    raise OSError("short pack write")

            for i in range(GALLERIES):
                emit(f"stress.gallery.{i:04d}", gallery(i), WIDTH, HEIGHT, "structural_fixture")
            emit("rhh.m.000a.00", raw_town, 20, 20, "runtime_native")
            emit("rhh.m.0312.00", cedar, 13, 13, "runtime_native")
        out_manifest = dict(format=doc["format"], version=doc["version"],
                            data_file=path.name, source_identity=doc["source_identity"],
                            resources=items)
        (stage/"creator-grid.json").write_text(json.dumps(out_manifest,indent=2)+"\n")
        proof = audit(stage)
        if out.exists():
            raise FileExistsError(out)
        stage.rename(out)
    return proof


def audit(bundle):
    data = json.loads((bundle/"creator-grid.json").read_text())
    pages = data["resources"]
    if not pages:
        raise ValueError("empty pack")
    ids, digests = set(), set()
    counts, totals = Counter(), Counter()
    physical_size = 0
    with (bundle/data["data_file"]).open("rb") as stream:
        for row in pages:
            if row["offset"] != stream.tell() or row["id"] in ids or row["sha256"] in digests:
                raise ValueError("hole, overlap, duplicate ID or duplicate page content")
            w,h = row["width"],row["height"]
            if (not (0 < w and 0 < h) or (w+15)*(h+14)>10240
                or not (w*h*2 == row["length"] <= PAGE)):
                raise ValueError("non-native map dimensions")
            raw = stream.read(row["length"])
            if len(raw) != row["length"] or fingerprint(raw) != row["sha256"]:
                raise ValueError("page content/hash mismatch")
            kind = row["category"]
            if kind == "structural_fixture":
                if not (set(GUARDS.unpack(raw)) <= WORDS and row["id"] == f"stress.gallery.{counts[kind]:04d}"):
                    raise ValueError("non-gallery metatile or fixture sequence")
            elif kind != "runtime_native" or row["offset"] <= WINDOW:
                raise ValueError("native page below growth threshold")
            ids.add(row["id"])
            digests.add(row["sha256"])
            counts[kind] += 1
            totals[kind] += len(raw)
        if stream.read(1):
            raise ValueError("unindexed trailing bytes")
        physical_size = stream.tell()
    if counts != Counter(structural_fixture=GALLERIES,runtime_native=2) or totals["structural_fixture"] <= WINDOW:
        raise ValueError("insufficient actual generated map bytes or wrong native page count")
    return dict(file_bytes=physical_size, instances=dict(counts), populated_bytes=dict(totals),
                unique_digests=len(digests),
                native_offsets={r["id"]:r["offset"] for r in pages if r["category"]=="runtime_native"})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--bundle",type=Path)
    p.add_argument("--author-source",type=Path)
    p.add_argument("--audit-only",action="store_true")
    a=p.parse_args()
    if not a.audit_only and (a.bundle is None or a.author_source is None):
        p.error("assembly requires --bundle and --author-source")
    result=audit(a.output) if a.audit_only else assemble(a.bundle, a.author_source, a.output)
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
