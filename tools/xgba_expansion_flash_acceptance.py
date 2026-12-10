"""Validate native Emerald save, cold Continue and corrupt save in fresh processes."""
from __future__ import annotations

from pathlib import Path
import hashlib
import re
import tempfile

SAVE_BYTES = 128 * 1024
SECTOR_BYTES = 4096
SECTOR_SIGNATURE = b"\x25\x20\x01\x08"


def invalid_checksums(image: bytes) -> bytes:
    """Invalidate the checksums of both game slots without fabricating new data."""
    if len(image) not in (SAVE_BYTES, SAVE_BYTES + 16):
        raise AssertionError("Genuine 128 KiB Emerald Flash missing")
    invalid = bytearray(image)
    touched = 0
    for at in range(0, 28 * SECTOR_BYTES, SECTOR_BYTES):
        if image[at + 0xFF8:at + 0xFFC] == SECTOR_SIGNATURE:
            invalid[at + 0xFF6] ^= 1
            touched += 1
    if touched < 14:
        raise AssertionError("Native Flash is missing a complete signed main save slot")
    return bytes(invalid)


def witness(log: str, phase: str) -> tuple[int, ...]:
    lines = re.findall(rf"^RHH_FLASH_WITNESS phase={phase}((?: [\da-f]{{8}}){{16}})$",
                       log, re.M | re.ASCII)
    if len(lines) != 1:
        raise AssertionError(f"Expected one native Flash {phase} witness")
    fields = tuple(int(word, 16) for word in lines[0].split())
    expected = {
        "write": (5, 0, 1, 1, 1, 0),
        "continue": (3, 1, 0, 0, 0, 1),
        "corrupt": (6, 2, 0, 0, 0, 0),
    }
    if fields[0] != 0x58464C31 or (*fields[1:5], *fields[14:16]) != expected[phase]:
        raise AssertionError(f"Original Flash {phase} status or write count mismatch")
    if phase != "corrupt" and (not fields[6] or not fields[13] or not 1 <= fields[11] <= 6):
        raise AssertionError("Native Flash layout, flag hash or party witness is missing")
    return fields


def prove_phases(execute, private_parent: Path, *, enabled: bool) -> tuple[str, dict]:
    with tempfile.TemporaryDirectory(prefix="rhh-flash-", dir=private_parent) as path:
        root = Path(path)
        durable = root / "native-flash.sav"
        write_log = execute("write", durable).stdout
        write = witness(write_log, "write")
        valid = durable.read_bytes()
        invalid = invalid_checksums(valid)
        continuation = execute("continue", durable).stdout
        loaded = witness(continuation, "continue")
        if write[6:14] != loaded[6:14]:
            raise AssertionError("Cold Continue changed native layout, position, party or field flags")
        if durable.read_bytes() != valid:
            raise AssertionError("Cold Continue mutated the valid Flash file")
        rows = re.findall(r"^RHH_FLASH_RESOURCE id=(rhh\.[a-z0-9.]+) reads=([1-9]\d*)$",
                          continuation, re.M | re.ASCII)
        resources = {name: int(count) for name, count in rows}
        if len(resources) != len(rows):
            raise AssertionError("Duplicate cold Continue provider resource witness")
        prefixes = tuple(f"rhh.{kind}.{loaded[6]:04x}." for kind in "mp")
        if (enabled and not all(any(k.startswith(p) for k in resources) for p in prefixes)
                or not enabled and resources):
            raise AssertionError("Cold Continue provider evidence does not match requested mode")
        bad = root / "corrupt-flash.sav"
        bad.write_bytes(invalid)
        witness(execute("corrupt", bad).stdout, "corrupt")
        if bad.read_bytes() != invalid or durable.read_bytes() != valid:
            raise AssertionError("Rejected corrupt Flash was rewritten")
        return write_log, {
            "flash_bytes": SAVE_BYTES,
            "flash_sha256": hashlib.sha256(valid).hexdigest(),
            "phase_processes": 3,
            "write_requests": write[4],
            "cold_layout": loaded[6],
            "cold_map": list(loaded[7:9]),
            "cold_position": [int.from_bytes(x.to_bytes(4, "little"), "little", signed=True)
                              for x in loaded[9:11]],
            "cold_party_count": loaded[11],
            "cold_party_fingerprint": f"{loaded[12]:08x}",
            "write_layout": write[6],
            "write_map": list(write[7:9]),
            "write_party_fingerprint": f"{write[12]:08x}",
            "write_field_flags": f"{write[13]:08x}",
            "cold_field_flags": f"{loaded[13]:08x}",
            "cold_provider_reads": resources,
            "corrupt_refused_unchanged": True,
            "valid_unchanged": True,
        }
