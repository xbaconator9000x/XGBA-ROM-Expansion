#!/usr/bin/env python3
"""Build a homebrew-only compact bundle to smoke-test the SDL play command."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from xgba_porymap_auto_spill import Grid, emit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new output folder")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        temp = Path(directory)
        obj, elf, rom = (temp / name for name in ("smoke.o", "smoke.elf", "pokeemerald.gba"))
        source = ROOT / "tests/fixtures/xgba_creator_player_smoke.s"
        subprocess.run(["arm-none-eabi-as", "-mcpu=arm7tdmi", "-o", obj, source], check=True)
        subprocess.run(["arm-none-eabi-ld", "-Ttext=0x08000000", "-o", elf, obj], check=True)
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", elf, rom], check=True)
        # Power-of-two homebrew with a minimal GBA header; no original BIOS/logo.
        rom.write_bytes(rom.read_bytes().ljust(512, b"\0"))
        rows = [Grid(0x2A, None, "first", 2, 2, b"\x12creator"),
                Grid(0x01, None, "second", 2, 2, b"\x34creator")]
        emit(temp, args.output.resolve(), 512, [], rows, 512, 512)
    print("Expected in the player: green screen, then blue after X; red means provider failure.")


if __name__ == "__main__":
    main()
