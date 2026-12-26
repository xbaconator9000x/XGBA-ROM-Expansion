#!/usr/bin/env python3
"""Rebuild the pinned Heart & Soul walk ROM locally from approved private inputs."""
import argparse
import base64
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
RAW = "cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191"
PREPARED = "2943c31b8ae129bf757a1ceb416bc8f661ed0740bcee0327f8c7afa0c7210fd5"
ORANGE = "867036bd7e2564d8e412ab6283a0761f9e9efb3c95233d789f6fbd2be9732612"
DIRECT = "84fad16298dd72600791b14d3e1bd0bbc4f5288e20c9efe4d530865a5570b3c2"
WALK = "4eba64103cd7f700e800c6a972a12b7a2368daa76e09e8790d371124deb347e0"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def check(path, expected):
    if digest(path.read_bytes()) != expected:
        raise SystemExit(f"Unexpected SHA-256 for {path.name}; refusing substitution")
    print(f"{path.name}: SHA-256 {expected}", flush=True)


def script(name, *args):
    subprocess.run([sys.executable, str(HERE / name), *map(str, args)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base_rom", "private_delta", "placement_html", "d_art_zip",
                 "arm_bin_dir", "output"):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    if a.output.exists():
        parser.error("output already exists")
    check(a.base_rom, RAW)
    with tempfile.TemporaryDirectory(prefix="xgba-hns-walk-") as tmp:
        d = Path(tmp)
        prep, orange, art, indexed, direct, walk = (
            d / n for n in ("hns-prepared.gba", "orange.png", "d.png",
                           "d-indexed.png", "hns-d-orange.gba", "hns-walk.gba")
        )
        approved = set()
        for encoded in re.findall(rb"data:image/png;base64,([A-Za-z0-9+/=]+)",
                                  a.placement_html.read_bytes()):
            png = base64.b64decode(encoded, validate=True)
            if digest(png) == ORANGE:
                approved.add(png)
        if len(approved) != 1:
            parser.error("placement HTML lacks the pinned orange sprite")
        orange.write_bytes(approved.pop())
        with zipfile.ZipFile(a.d_art_zip) as archive:
            art.write_bytes(archive.read("D_overworld_sheet (1).png"))
        subprocess.run(["zstd", "-d", "--long=27", "-D", str(a.base_rom),
                        str(a.private_delta), "-o", str(prep)], check=True)
        check(prep, PREPARED)
        script("xgba_tardis_d_indexed_import.py", art, indexed)
        script("xgba_tardis_d_direct_hns.py", prep, orange, indexed, direct)
        check(direct, DIRECT)
        script("xgba_tardis_walk_entry.py", "heart-soul", direct, walk, a.arm_bin_dir)
        check(walk, WALK)
        with walk.open("rb") as src, a.output.open("xb") as dst:
            shutil.copyfileobj(src, dst)


if __name__ == "__main__":
    main()
