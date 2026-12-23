#!/usr/bin/env python3
"""Read one native Radical Red 4.1 Cyndaquil from an exact reviewed donor.

This is a read-only proof, not a save editor or a party transfer codec.
"""
import argparse
from dataclasses import asdict, dataclass, replace
import json
from pathlib import Path
import struct

from xgba_tardis_shared_potion import checked_sections, digest
from xgba_tardis_party import common_chars, u16, u32

RR_SHA = '679d112cdfe699c2793d82c7e7999ac9dfca9e222ad5a85d4f8f1e457cd0283f'
RR_SECTOR_TABLE = 0x1148bf0
RR_LAYOUT = (
    (0, 3876), (0, 4080), (4080, 4080), (8160, 4080), (12240, 3480),
    *((n * 4080, 4080) for n in range(8)), (32640, 1104),
)
COUNT, PARTY, RECORD = 0x34, 0x38, 100
RR_READ_ONLY = 'Common fields decoded; native cross-title projection explicitly disabled'


@dataclass(frozen=True)
class Starter:
    pid: int
    ot_id: int
    nickname_bytes: str
    ot_name_bytes: str
    nature_id: int
    species_id: int
    native_held_item_id: int
    experience: int
    moves: tuple
    pp: tuple
    iv_h_a_d_s_sa_sd: tuple
    ev_h_a_d_s_sa_sd: tuple
    level: int
    hp: int
    max_hp: int
    stats_a_d_s_sa_sd: tuple
    ball_native_id: int
    met_location_native_id: int
    met_level: int


def read_starter(record):
    if len(record) != RECORD or record[18:20] != bytes((2, 2)):
        raise ValueError('Only one occupied English non-egg RR record is reviewed')
    common_chars(record[8:18])
    common_chars(record[20:27])
    if 255 not in record[8:18] or 255 not in record[20:27]:
        raise ValueError('Unreviewed string layout')
    # 4.1 native specimen uses fixed (not PID-permuted) growth/attack/EV/misc
    # offsets. Treat unreviewed header payload and advanced flags as opaque.
    pid, ot_id = struct.unpack_from('<II', record)
    species, held, xp = struct.unpack_from('<HHI', record, 0x20)
    moves = struct.unpack_from('<4H', record, 0x2c)
    pp = tuple(record[0x34:0x38])
    iv = u32(record, 0x48)
    level = record[0x54]
    hp, max_hp, *other = struct.unpack_from('<7H', record, 0x56)
    met = u16(record, 0x46)
    if (
        species != 155 or held not in (0, 139) or moves != (33, 43, 0, 0)
        or pp[0] > 35 or pp[1] > 30 or any(pp[2:]) or level != 5
        or not 0 < hp <= max_hp or any(v == 0 for v in other)
        or iv >> 30 or record[0x50:0x54] != bytes(4)
        or record[0x2a] != 3 or met & 127 != 5
    ):
        raise ValueError('Only reviewed RR Cyndaquil starter fields are supported')
    return Starter(
        pid, ot_id, record[8:18].hex(), record[20:27].hex(), pid % 25,
        species, held, xp, moves, pp, tuple((iv >> (5 * n)) & 31 for n in range(6)),
        tuple(record[0x38:0x3e]), level, hp, max_hp, tuple(other), record[0x2a],
        record[0x45], met & 127,
    )


def read_flash(raw):
    generation, sections = checked_sections(raw, RR_LAYOUT)
    base = sections[1]
    if u32(raw, base + COUNT) != 1:
        raise ValueError('Only a one-member RR party is reviewed')
    mon = read_starter(raw[base + PARTY:base + PARTY + RECORD])
    if u32(raw, sections[0] + 10) != mon.ot_id:
        raise ValueError('Starter OT does not match native trainer ID')
    return generation, mon


def inspect(rom, raw):
    if len(rom) != 32 << 20 or digest(rom) != RR_SHA:
        raise ValueError('Expected exact reviewed Radical Red 4.1 ROM')
    if tuple(struct.iter_unpack('<HH', rom[RR_SECTOR_TABLE:RR_SECTOR_TABLE + 56])) != RR_LAYOUT:
        raise ValueError('ROM sector table mismatch')
    generation, mon = read_flash(raw)
    return dict(rom_sha256=RR_SHA, flash_sha256=digest(raw), generation=generation,
                starter=asdict(mon), projection=RR_READ_ONLY, native_write=False)


def compare_native_take(rom, before, after):
    """Compare a genuine starting save and a second save after native Take."""
    initial = inspect(rom, before)
    saved = inspect(rom, after)
    generation, sections = checked_sections(before, RR_LAYOUT)
    next_generation, next_sections = checked_sections(after, RR_LAYOUT)
    if next_generation != generation + 1:
        raise ValueError('Expected one subsequent native save generation')
    if any(before[off:off + 4096] != after[off:off + 4096] for off in sections.values()):
        raise ValueError('Prior generation bank unexpectedly changed')
    a, b = sections[1] + PARTY, next_sections[1] + PARTY
    _, first = read_flash(before)
    _, second = read_flash(after)
    if first.native_held_item_id != 139 or second != replace(first, native_held_item_id=0):
        raise ValueError('Expected native Oran Berry take without changing common fields')
    changed = [i for i in range(RECORD) if before[a + i] != after[b + i]]
    if changed != [0x22]:
        raise ValueError('Expected only held-item low byte to change in the party record')
    return dict(first_flash_sha256=initial['flash_sha256'], **saved,
                native_party_record_changed_offsets=changed,
                native_party_record_header_0x1c_0x1f_unchanged=True)

def exact_file(p, size):
    if p.stat().st_size != size:
        raise ValueError(f'Expected {size} bytes for {p.name}')
    return p.read_bytes()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    parser.add_argument('save', type=Path)
    parser.add_argument('--after-native-take', type=Path)
    args = parser.parse_args()
    rom = exact_file(args.rom, 32 << 20)
    raw = exact_file(args.save, 128 << 10)
    result = (compare_native_take(rom, raw, exact_file(args.after_native_take, 128 << 10))
              if args.after_native_take else inspect(rom, raw))
    print(json.dumps(result, indent=2))
