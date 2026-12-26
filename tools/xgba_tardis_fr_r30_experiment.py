"""Verify the independently source-built FR TARDIS replay candidate, not a production route pin."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
from xgba_tardis_direct_fr import ENTRY, ANCHOR, TABLE, TABLE_COUNT, TABLE_REFS, TABLE_SHA, FREE, BASE

EXPERIMENT_SHA256 = "6a0304abe7a2ebea1441ba3b05823dd280f7d342de691527abc022b63c0a8910"


def verify(raw):
    if len(raw) != 16 * 1024 * 1024 or sha256(raw).hexdigest() != EXPERIMENT_SHA256:
        raise ValueError("Wrong independent FireRed experiment build; production pins unchanged")
    if raw[ENTRY:ENTRY + len(ANCHOR)] != ANCHOR:
        raise ValueError("TARDIS script anchor drift")
    if sha256(raw[TABLE:TABLE + TABLE_COUNT * 8]).hexdigest() != TABLE_SHA:
        raise ValueError("Native menu table drift")
    if any(unpack_from("<I", raw, a)[0] != BASE + TABLE for a in TABLE_REFS):
        raise ValueError("Native menu reference drift")
    if any(x != 255 for x in raw[FREE:]):
        raise ValueError("Reserved padding in use")
    return EXPERIMENT_SHA256


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    print(verify(parser.parse_args().rom.read_bytes()))
