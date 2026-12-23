"""Install a native direct TARDIS menu at both reviewed Unbound phoneboxes."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess
import tempfile

import xgba_tardis_direct_ee as common
from xgba_tardis_direct_routes import choices

GBA = 0x08000000
FREE = 0x1FFC000
PTRS = (0x9CB58, 0x9CFD4)
TABLE, COUNT = 0x3E04B0, 65
PROFILE_SHA = "eb680915c0d6fb3ee886a564769bce0de4835ba473037c3c677d52144096b5e7"
TABLE_SHA = "c7ceeb76d756bf8500d8a59868163dd29ce026beb9023bddd4f6e40f01fc3529"
CODE_SHA = "974e626cb7551c0bd566580ff1b628dfc7984606bb79c25e586b517da4a799a6"
SITES = ((0x731B24,14,3,3), (0x7738E4,18,25,11))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def request(toolchain):
    with tempfile.TemporaryDirectory() as tmp:
        obj, binary = (Path(tmp) / p for p in ("route.o", "route.bin"))
        flags = ["--defsym", "CURRENT=4", "--defsym", "RESULT_ADDR=0x020370d0",
                 "--defsym", "TARGET_ADDR=0x020370b8"]
        subprocess.run([str(toolchain / "arm-none-eabi-as"), *flags, "-o", str(obj),
                        str(Path(common.__file__).with_suffix(".s"))], check=True)
        subprocess.run([str(toolchain / "arm-none-eabi-objcopy"), "-O", "binary", "-j",
                        ".text", str(obj), str(binary)], check=True)
        return binary.read_bytes()


def build(rom, code):
    if len(rom) != 32 << 20 or sha(rom) != PROFILE_SHA:
        raise ValueError("Not the reviewed local Unbound phonebox fixture")
    if sha(code) != CODE_SHA:
        raise ValueError("Unexpected route routine")

    def read(offset):
        return struct.unpack_from("<I", rom, offset)[0]

    if any(read(p) != GBA+TABLE for p in PTRS):
        raise ValueError("Stock menu anchors changed")
    if (read(0x6e754), read(0x6e788)) != (0x020370b8, 0x020370d0):
        raise ValueError("Stock script variables changed")
    native = rom[TABLE:TABLE+COUNT*8]
    if sha(native) != TABLE_SHA:
        raise ValueError("Stock menu table changed")
    events = []
    for header, local_id, x, y in SITES:
        event = read(header+4)-GBA
        obj = read(event+4)-GBA+(rom[event]-1)*24
        if (rom[obj], rom[obj+1], *struct.unpack_from("<hh", rom, obj+4), read(obj+16)) != (
            local_id, 234, x, y, GBA+0x1FE8894
        ):
            raise ValueError("Expected native phonebox event")
        events.append(obj+16)
    start = GBA+FREE+len(code)
    script, labels = common.menu(start, GBA+FREE+1, current=4, static_id=COUNT, labels=True)
    pack = bytearray(code+script)
    while len(pack) % 4:
        pack.append(0)
    row = GBA+FREE+len(pack)
    for key in [f"route{route}" for route, _ in choices(4)]+["cancel"]:
        pack.extend(struct.pack("<II", labels[key], 0))
    ptr = GBA+FREE+len(pack)
    pack.extend(native+struct.pack("<IB3x", row, 7))
    if rom[FREE:FREE+len(pack)] != b"\xff"*len(pack):
        raise ValueError("Reviewed tail span occupied")
    out = bytearray(rom)
    out[FREE:FREE+len(pack)] = pack
    for offset in events:
        struct.pack_into("<I", out, offset, start)
    for offset in PTRS:
        struct.pack_into("<I", out, offset, ptr)
    return bytes(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("fixture", "output", "toolchain"):
        p.add_argument(key, type=Path)
    args = p.parse_args()
    data = build(args.fixture.read_bytes(), request(args.toolchain))
    with args.output.open("xb") as file:
        file.write(data)
    print(sha(data))
