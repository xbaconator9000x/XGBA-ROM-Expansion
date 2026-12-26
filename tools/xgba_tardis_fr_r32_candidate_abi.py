"""Generate a fail-closed, distinct R32 candidate ABI header from its native ELF.

Never widens production coordinator pins. ROM and ELF are private local inputs.
"""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile

from xgba_tardis_direct_fr import ENTRY, ANCHOR, TABLE, TABLE_COUNT, TABLE_REFS, TABLE_SHA, FREE, BASE
from struct import unpack_from

CANDIDATE = "e22554fa6c4b3bf968564f4cc0ef3dcfc07653e48c003865b3b779a1ebdb889d"

def verify(raw):
    if len(raw) != 16*1024*1024 or hashlib.sha256(raw).hexdigest() != CANDIDATE: raise ValueError("Wrong distinct R32 candidate")
    if raw[ENTRY:ENTRY+len(ANCHOR)] != ANCHOR or hashlib.sha256(raw[TABLE:TABLE+TABLE_COUNT*8]).hexdigest() != TABLE_SHA or any(unpack_from("<I", raw, a)[0] != BASE+TABLE for a in TABLE_REFS) or any(x != 255 for x in raw[FREE:]): raise ValueError("Candidate native request anchors drift")
    return CANDIDATE

# name, minimum byte extent, kind. Real symbol sizes are checked against the
# selected native board's address window rather than assumed stock addresses.
DATA = {
    "gMain": 8,
    "gPlayerAvatar": 8,
    "gObjectEvents": 16 * 36,
    "gPlayerParty": 6 * 100,
    "gPlayerPartyCount": 1,
    "gSaveBlock1Ptr": 4,
    "gSaveBlock2Ptr": 4,
    "gPokemonStoragePtr": 4,
}
CALLBACKS = {"CB1_Overworld": 0x080f04c9, "CB2_Overworld": 0x080f0569}


def parse_nm(text):
    found = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) != 4 or parts[-1] not in DATA.keys() | CALLBACKS.keys():
            continue
        addr, size, kind, name = parts
        if name in found:
            raise ValueError(f"ambiguous native symbol {name}")
        found[name] = (int(addr, 16), int(size, 16), kind)
    if found.keys() != DATA.keys() | CALLBACKS.keys():
        raise ValueError("required native symbol absent")
    extents = []
    result = {}
    for name, minimum in DATA.items():
        addr, size, kind = found[name]
        if size < minimum or kind not in "bBdD" or not any(
            lo <= addr and addr + size <= hi
            for lo, hi in ((0x02000000, 0x02040000), (0x03000000, 0x03008000))
        ):
            raise ValueError(f"invalid native RAM extent: {name}")
        if any(addr < end and addr + size > start for start, end in extents):
            raise ValueError("native RAM symbols overlap")
        extents.append((addr, addr + size))
        result[name] = addr
    for name, expected in CALLBACKS.items():
        addr, size, kind = found[name]
        if size <= 0 or kind not in "tT" or (addr | 1) != expected:
            raise ValueError(f"native callback drift: {name}")
        result[name] = addr | 1
    return result


def exact_elf_image(objcopy, elf, rom):
    with tempfile.TemporaryDirectory(prefix="xgba-r32-elf-") as td:
        path = Path(td) / "binary"
        subprocess.run([str(objcopy), "-O", "binary", "--gap-fill", "0xFF",
                        "--pad-to", "0x9000000", str(elf), str(path)], check=True)
        if path.read_bytes() != rom:
            raise ValueError("ELF does not reproduce every byte of exact candidate ROM")


def header(symbols, digest):
    out = ["/* Exact candidate-only ELF-derived ABI. Do not use with stock FR. */",
           "#ifndef XGBA_R32_FR_ABI_H", "#define XGBA_R32_FR_ABI_H",
           "#define XGBA_R32_FR_ROM_SHA256 " + repr(digest).replace("'", '"')]
    out.extend(f"#define XGBA_R32_{name} 0x{value:08x}u"
               for name, value in symbols.items())
    return "\n".join(out + ["#endif", ""])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("rom", "elf", "arm_bin_dir", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    rom = a.rom.read_bytes()
    digest = verify(rom)
    exact_elf_image(a.arm_bin_dir / "arm-none-eabi-objcopy", a.elf, rom)
    syms = parse_nm(subprocess.check_output(
        [str(a.arm_bin_dir / "arm-none-eabi-nm"), "-S", "--defined-only", str(a.elf)],
        text=True))
    with a.output.open("x") as f:
        f.write(header(syms, digest))
    print("PASS exact ELF reproduction", digest)
    for name, value in syms.items():
        print(f"{name}={value:08x}")


if __name__ == "__main__":
    main()
