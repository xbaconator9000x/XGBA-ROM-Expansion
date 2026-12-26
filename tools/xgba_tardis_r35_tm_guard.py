"""Diagnostic acceptance gate for the reviewed resident FR TM35 mutation.

Does not modify ROMs, saves, or live state. The coordinator adapter supplies
native-decoded snapshots, then verifies the exact destination Flash delta.
"""
from collections import Counter

OLD = ((33, 32), (43, 30), (0, 0), (0, 0))
TAUGHT = ((33, 32), (43, 30), (53, 15), (0, 0))
FR_TM35 = ('machines', 323, 1)
HNS_FLAMETHROWER = ('machines', 616, 1)


def require(test, error):
    if not test:
        raise ValueError(error)


def only_consumed(before, after, owned):
    a, b = Counter(before), Counter(after)
    require(a[owned] == 1 and not b[owned], 'reviewed entitlement was not consumed exactly once')
    del a[owned]
    require(a == b, 'unrelated inventory changed')


def verify_semantics(fr_before, fr_after, home_before, home_after):
    """Each tuple is (stable_record, move_and_PP_slots, decoded_bag_rows).

    stable_record is the entire decoded trainer and party record, excluding
    only the active mon's move IDs and current PP; it includes PP bonuses.
    This is deliberately fixture-specific and never used to infer TM
    entitlements for arbitrary gameplay.
    """
    for before, after in ((fr_before, fr_after), (home_before, home_after)):
        require(before[0] == after[0], 'unrelated trainer or party data changed')
        require(before[1] == OLD and after[1] == TAUGHT, 'expected one learned Flamethrower at 15 PP')
    only_consumed(fr_before[2], fr_after[2], FR_TM35)
    only_consumed(home_before[2], home_after[2], HNS_FLAMETHROWER)


def verify_flash_delta(previous, candidate, party_span, machine_span, crc_spans):
    """No inactive records or unrelated Flash bytes may change."""
    require(len(previous) == len(candidate) == 131072, 'wrong Flash geometry')
    spans = (party_span, machine_span, *crc_spans)
    require(party_span[1] - party_span[0] == 100, 'party span must cover one active mon')
    require(all(0 <= a < b <= len(previous) for a, b in spans), 'invalid allowed range')
    require(all(b-a == 2 for a,b in crc_spans), 'invalid checksum range')
    require(all(b <= c or d <= a for i,(a,b) in enumerate(spans) for c,d in spans[i+1:]), 'overlapping allowed ranges')
    changed = {i for i,(a,b) in enumerate(zip(previous,candidate)) if a != b}
    require(all(any(a <= i < b for a,b in spans) for i in changed), 'unrelated native Flash byte changed')
    for lo, hi in (party_span, machine_span):
        require(any(lo <= i < hi for i in changed), 'expected native field unchanged')
    return changed
