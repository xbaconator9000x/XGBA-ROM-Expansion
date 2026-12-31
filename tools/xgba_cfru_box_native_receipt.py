"""Verify test-only native CFRU deposit/withdraw and cold snapshots.

Inputs must be independently captured by the authorized native mGBA runner.
This verifier reads files only; it never edits Flash or runtime state.
"""
import argparse
import json
from pathlib import Path
import struct

from xgba_cfru_compressed_box import PROFILES, RR, authenticate, digest, require, verify_deposit, verify_withdrawal
from xgba_shared_pc_ledger import View
from xgba_tardis_rr_party_witness import RR_LAYOUT
from xgba_tardis_shared_potion import checked_sections
from xgba_tardis_unbound_bag_witness import banks as ub_banks


def _flash(world, raw):
    bank, sectors = checked_sections(raw, RR_LAYOUT) if world == RR else ub_banks(raw)
    base = sectors[1]
    count, = struct.unpack_from('<I', raw, base + 0x34)
    require(1 <= count <= 6, 'Invalid saved party count')
    start = base + 0x38
    party = tuple(raw[start + i*100:start + (i+1)*100] for i in range(count))
    storage = b''.join(raw[sectors[i]:sectors[i]+RR_LAYOUT[i][1]] for i in range(5, 14))
    return bank, party, storage


def _native(world, raw):
    require(len(raw) == 541184, 'Invalid capture geometry')
    flash = raw[0x48000:0x68000]
    bank, party, storage = _flash(world, flash)
    addr, = struct.unpack_from('<I', raw, 0x45010)
    offset = addr - 0x02000000
    require(0 <= offset <= 0x40000-len(storage), 'Invalid native PC pointer')
    require(raw[0x24029] == len(party) and
            raw[0x24284:0x24284 + len(party)*100] == b''.join(party),
            'Party RAM and ordinary saved party do not agree')
    require(raw[offset:offset + len(storage)] == storage, 'Storage RAM and ordinary saved PC do not agree')
    return flash, bank, party, storage


def verify(world, rom, initial_flash, deposit, deposit_cold, withdrawal, withdrawal_cold):
    authenticate(world, rom)
    seed_g, seed_cards, seed_pc = _flash(world, initial_flash)
    require(len(seed_cards) == 3, 'Requires reviewed distinct two-transfer fixture')
    boxed_member_indices = (0, 2) if world == RR else (0, 1)
    d, dg, dp, db = _native(world, deposit)
    w, wg, wp, wb = _native(world, withdrawal)
    require((dg, wg) == (seed_g+1, seed_g+2), 'Expected two ordinary save generations')
    require(_native(world, deposit_cold) == (d, dg, dp, db), 'Independent deposit cold changed state')
    require(_native(world, withdrawal_cold) == (w, wg, wp, wb), 'Independent withdrawal cold changed state')
    require(dp == (seed_cards[2],) and wp[0] == dp[0] and len(wp) == 3, 'Unexpected party custody delta')
    changed = bytearray(seed_pc)
    results = []
    for prior, actual, index in zip(seed_cards[:2], wp[1:], boxed_member_indices):
        off = 4 + 58*index
        require(seed_pc[off:off+58] == bytes(58), 'Fixture slot is occupied')
        raw = db[off:off+58]
        view = View(world, (prior,), None)
        face = verify_deposit(world, rom, prior, raw, view)
        verify_withdrawal(world, rom, prior, raw, actual, view)
        changed[off:off+58] = raw
        results.append(dict(slot=index, species=face.species_id, held_item=face.held_item_id,
            packed_sha256=digest(raw), preserved_ivs=face.ivs, preserved_evs=face.evs,
            pp_before=list(prior[52:56]), pp_after=list(actual[52:56])))
    require(bytes(changed) == db and wb == seed_pc, 'Unrelated PC bytes changed')
    return dict(world=world, generations=[seed_g, dg, wg], storage_bytes=len(wb),
        deposit_flash_sha256=digest(d), withdrawal_flash_sha256=digest(w),
        deposit_cold_snapshot_sha256=digest(deposit_cold), withdrawal_cold_snapshot_sha256=digest(withdrawal_cold),
        unrelated_native_PC_bytes_unchanged=True, party_slots_verified=3, cards=results)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('world', choices=PROFILES)
    for label in ('rom', 'initial_flash', 'deposit', 'deposit_cold', 'withdrawal', 'withdrawal_cold'):
        p.add_argument(label, type=Path)
    a = p.parse_args()
    files = (a.rom, a.initial_flash, a.deposit, a.deposit_cold, a.withdrawal, a.withdrawal_cold)
    print(json.dumps(verify(a.world, *(f.read_bytes() for f in files)), indent=2))
