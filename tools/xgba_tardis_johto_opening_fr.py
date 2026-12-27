"""Retain the saved FireRed phonebox script address for the Johto-start pilot."""
import argparse
from pathlib import Path
import struct
from xgba_tardis_mixed_fr import FR_ROM, digest, require


def install(data):
    require(digest(data) == FR_ROM, "exact reviewed resident Kanto input required")
    old_script, new_script = 0xff0054, 0x08fff438
    require(data[old_script:old_script+5] == bytes.fromhex("6a0f002701"),
            "old script entry changed")
    out = bytearray(data)
    out[old_script:old_script+5] = b"\x05" + struct.pack("<I", new_script)
    return bytes(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    result = install(a.input.read_bytes())
    with a.output.open("xb") as f:
        f.write(result)
    print(digest(result))
