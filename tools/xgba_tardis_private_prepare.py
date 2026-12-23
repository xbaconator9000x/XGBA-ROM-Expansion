#!/usr/bin/env python3
"""Prepare exact reviewed local cartridges for the isolated Android journey.

No ROM download, guessing offsets or arbitrary ROM patches. Existing prepared
variants may be copied; the reviewed position migration is byte-exact.
"""
import argparse, hashlib
from pathlib import Path
from xgba_tardis_selected_positions import move, PINS

HNS_SELECTED = "d200cc8f9bb25b9872a8af789d913673a6b909178a8ab2c8bd770d961731514c"
FR_SELECTED = "48c1875729bc41f70581ea609e3dacd97822c6a077867e740777d79605f9357c"
RAW_ROM = {
    "hns": "cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191",
    "fr": "3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac",
}
SIZE = {"hns": 32 << 20, "fr": 16 << 20}
EXPECTED = {"hns": HNS_SELECTED, "fr": FR_SELECTED}

def digest(data): return hashlib.sha256(data).hexdigest()

def prepare(data, game):
    if len(data) != SIZE[game]:
        raise ValueError(f"{game}: expected {SIZE[game]} bytes")
    actual = digest(data)
    if actual == EXPECTED[game]: return data
    if actual == RAW_ROM[game]:
        raise ValueError(f"{game}: recognized ORIGINAL ROM, not TARDIS-prepared. "
                         "See the prerequisite source-build stages in docs/XGBA_ANDROID_TARDIS_PRIVATE_JOURNEY.md.")
    if actual != PINS[game]:
        raise ValueError(f"{game}: unreviewed SHA-256 {actual}; no input modified")
    result = move(data, game)
    if digest(result) != EXPECTED[game]:
        raise ValueError(f"{game}: prepared output SHA mismatch")
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hns", required=True, type=Path)
    p.add_argument("--firered", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    if args.output.exists(): raise ValueError("Output must be a new directory")
    results = {}
    # Both preflight before output is created. Input paths are never opened writable.
    for game, path in (("hns", args.hns), ("fr", args.firered)):
        if not path.is_file() or path.stat().st_size != SIZE[game]:
            raise ValueError(f"{game}: wrong input size")
        with path.open("rb") as f:
            data = f.read(SIZE[game]+1)
        results[game] = prepare(data, game)
    args.output.mkdir()
    try:
        for game, filename in (("hns","Heart-Soul-TARDIS-Selected.gba"),("fr","FireRed-TARDIS-Selected.gba")):
            with (args.output/filename).open("xb") as f: f.write(results[game])
            print(f"{digest(results[game])}  {filename}")
    except Exception:
        # Never delete pre-existing data or modify source paths; report partial new output.
        raise RuntimeError("Private output incomplete; originals unchanged")
    print("Prepared exact reviewed local ROMs. Do not distribute. Copy these two files to your phone.")

if __name__ == "__main__": main()
