"""Apply the R35 acceptance guard to four exact, authorized private saves.

Read-only diagnostic atop the existing coordinator's ordinary save readers.
This is not the live adapter or a way to seed the inventory.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct

from xgba_tardis_r35_tm_guard import verify_semantics, require
from xgba_tardis_shared_transition import native, read_roster
from xgba_tardis_hoenn_roster import unpack_record
from xgba_tardis_fr_roster import restore_fr_mon


def snapshot(blob, mode):
    generation, slots, bag = native(blob, mode)
    record = read_roster(blob, mode)
    require(len(record.party) == 1, 'expected only the reviewed Cyndaquil')
    mon = record.party[0]
    _, _, blocks = unpack_record(mon)
    require(struct.unpack_from('<H',blocks['G'])[0] & 2047 == 155, 'not Cyndaquil')
    attacked = blocks['A']
    slots_and_pp = tuple(zip(struct.unpack_from('<4H', attacked), attacked[8:12]))
    # Only move IDs and current PP are excluded; PP bonuses are in growth.
    # Existing native readers verify the record checksum derived from moves.
    stable = (blob[slots[0]:slots[0]+14], mon[:28], mon[30:32], mon[80:],
              tuple((k,v[:9]+v[10:] if k=='G' else v) for k,v in sorted(blocks.items()) if k != 'A'), record.boxes)
    return (stable, slots_and_pp, bag), mon, generation


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('fr_before','fr_after','home_before','home_after'):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    ordered=(a.fr_before,a.fr_after,a.home_before,a.home_after)
    blobs=tuple(f.read_bytes() for f in ordered)
    entries=tuple(snapshot(raw,mode) for raw,mode in zip(blobs,('fr','fr','hns','hns')))
    verify_semantics(*(s[0] for s in entries))
    require([unpack_record(e[1])[2]['G'][9] for e in entries]==[70,71,70,71], 'unexpected native friendship changes')
    require(entries[1][2] == entries[0][2]+1, 'FR teaching did not advance a native save generation')
    require(entries[2][2] == entries[3][2], 'home projection changed save generation')
    require(restore_fr_mon(entries[2][1],entries[1][1]) == entries[3][1], 'home did not preserve original provenance plus exact transfer')
    print(json.dumps({'meaning':'save-level R35 receipt only; residency independently witnessed',
                      'generations':[e[2] for e in entries],
                      'sha256':[hashlib.sha256(blob).hexdigest() for blob in blobs],
                      'moves':[33,43,53,0], 'pp':[32,30,15,0]},indent=2))


if __name__ == '__main__':
    main()
