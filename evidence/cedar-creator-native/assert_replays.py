"""Validate the Cedar fixture's private Flash and native traces (no game files included)."""
import argparse
import re
import struct
from pathlib import Path


def flash_data(path):
    data = path.read_bytes()
    assert len(data) in (0x20000, 0x20010)
    return data[:0x20000]


def gift(data):
    generations = {}
    for offset in range(0, 0x1c000, 0x1000):
        sector = data[offset:offset + 0x1000]
        sid, _, signature, generation = struct.unpack_from("<HHII", sector, 0xff4)
        if signature == 0x08012025:
            generations.setdefault(generation, {})[sid] = sector
    generation = max(n for n, sectors in generations.items() if set(range(14)) <= sectors.keys())
    sectors = generations[generation]
    key = struct.unpack_from("<H", sectors[0], 0xac)[0]
    slots = struct.unpack_from("<32H", sectors[1], 0x560 + 4 * (30 + 30))
    count = sum(quantity ^ key for item, quantity in zip(slots[::2], slots[1::2]) if item == 8)
    flag_offset = 0x1270 + 0x91f // 8 - 3968
    claimed = bool(sectors[2][flag_offset] & (1 << (0x91f % 8)))
    return generation, count, claimed


def verify(root, seed, *, blank=False):
    original = flash_data(seed)
    after = flash_data(root / "guide-save/replay.sav")
    if blank:
        assert original == b"\xff" * 0x20000
        gen, count, flag = 0, 0, False
    else:
        gen, count, flag = gift(original)
    assert not flag
    assert gift(after) == (gen + 1, count + 1, True)
    for phase in ("cold-valid", "cold-missing", "cold-corrupt"):
        replay = root / phase
        assert flash_data(replay / "replay.sav") == after, phase
        log = (replay / "run.txt").read_text()
        points = re.findall(r"^frame=(\d+) keys=\d+ map=(\d+:\d+) xy=(\d+,\d+) reads=(\d+) fails=(\d+)", log, re.M)
        late = [row for row in points if int(row[0]) >= 1130]
        assert late, phase
        if phase == "cold-valid":
            assert all(row[1:3] == ("1:5", "6,5") for row in late), phase
            assert re.search(r"^LIVE_CEDAR_GRID_MATCH .* bytes=338$", log, re.M), phase
        else:
            assert all(row[1:3] == ("0:9", "7,17") and int(row[4]) for row in late), phase
            assert "LIVE_CEDAR_GRID_MATCH" not in log, phase
        print("PASS", phase)
    print("PASS: one additional Nest Ball and persistent Cedar quest flag")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("seed", type=Path)
    args = p.parse_args()
    verify(args.root, args.seed)
