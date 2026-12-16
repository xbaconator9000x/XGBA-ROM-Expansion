"""Start a native Cedar replay from freshly erased Flash; keep outputs private."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from assert_replays import verify

WITNESS = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("bundle", "linker-map", "emulator", "capture"):
        p.add_argument("--" + key, type=Path, required=True)
    a = p.parse_args()
    root = a.capture.resolve()
    root.mkdir(parents=True, exist_ok=False)
    blank = root / "blank.sav"
    blank.write_bytes(b"\xff" * 0x20000)

    def replay(phase, keys, save, data=None):
        cmd = [
            sys.executable, WITNESS / "replay.py", "--bundle", a.bundle.resolve(),
            "--linker-map", a.linker_map.resolve(), "--emulator", a.emulator.resolve(),
            "--keys", WITNESS / keys, "--save", save, "--capture", root / phase, "--no-frames",
        ]
        if data is not None:
            cmd.extend(["--data-file", data])
        subprocess.run(cmd, check=True)

    replay("guide-save", "new-game.keys", blank)
    new_save = root / "guide-save/replay.sav"
    manifest = json.loads((a.bundle / "creator-grid.json").read_text())
    cedar, = (row for row in manifest["resources"] if row["map_id"] == "MAP_XGBA_CEDAR_ROOM")
    data = bytearray((a.bundle / manifest["data_file"]).read_bytes())
    data[cedar["offset"] + 23] ^= 1
    corrupt = root / "corrupt-grid.bin"
    corrupt.write_bytes(data)
    replay("cold-valid", "continue.keys", new_save)
    replay("cold-missing", "continue.keys", new_save, root / "missing-grid.bin")
    replay("cold-corrupt", "continue.keys", new_save, corrupt)
    verify(root, blank, blank=True)


if __name__ == "__main__":
    main()
