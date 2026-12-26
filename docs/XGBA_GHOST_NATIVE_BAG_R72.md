# R72: exact Ghost Grey regional bag checkpoint adapter

This is an isolated native save adapter for the original owner-provided Ghost Grey
1.0.5 SHA256 `2acb9cfc6e31400a6fe254cb2f0f061e9e997849a647c39a77cd0e897b2e965c`.
No donor or native save is distributed. It uses the existing RegionalLedger
partition/project/depart operations, not a second inventory ledger. An authentic
resident checkpoint coordinator can use this staged projection; it does not yet
install a resident live-RAM transaction hook or integrate Radical Red.

The exact embedded 14-section Flash length table at 0x3fec94 agrees with the
ordinary FireRed length table. Active section 0 halfword 0xf20 encrypts native
quantities; the native section 1 pockets are Items 0x310/42, Key 0x3b8/30,
Balls 0x430/13, Machines 0x464/58, Candy 0x54c/43. Native item definitions
at 0x3db028 have the 44-byte ABI, pocket byte 26, native battle function
pointer at 36. A full 4096-byte native capture routine 0xa1e1c and exact
reviewed item rows match the named capture items, not merely slot numbers.
Master Ball, Great Ball and Poké Ball only are reviewed as shared single-use
identities. Ghost Ball (raw2), renamed medicines/candy, stones, every Ghost
TM/HM and all key items are local. Foreign Potion or Thunderbolt TM stays
canonical escrow rather than becoming Rage Candy Bar or an unverified Ghost TM.
Native local machine rows remain exact and require a native TM Case (364);
Candy requires its native Candy Case (365). No automatic tool/container
provisioning, TM effect execution or conversion of renamed items is claimed.

Projection changes just approved native ball rows and active section checksum.
Known local rows keep their physical index and encoded bytes; all other pockets
and the inactive bank are immutable. Duplicate, malformed, wrong-pocket,
stale-generation/hash, hidden-hole, over-limit and local-custody mismatch cases
fail closed. Shared stack projection is deliberately bounded to 99 per ball;
the read adapter validates native rows and key quantities. All unrelated bytes
are compared before returning immutable output. This is a checkpoint writer;
callers must own the actual atomic transaction and rollback.

### Native verification

Private source save generation4 SHA
`evolved-normal.sav: 95a9852381ce3d908af1289e360a83c70768e902f7c88eb11c8306dec92f775d`, from
the previously controller-driven Ghost evolution ordinary Save. It contained
Poké Ball ×10 and Rare Candy key raw68 ×1. Staged projection
`d0682583233bae7c8bdae57816a84a819fb52f71812f900c71bb2bfacf684cc3`
cold loaded on the **original unmodified donor** in the actual pinned mGBA
probe `xgba-ghost-foreign-summary`. Controller navigated START > Bag > Poké
Balls; visible Poké Ball ×3 and Great Ball ×7. Actual native Toss selected one
Poké Ball, confirmed quantity and yes, resulting in Poké Ball ×2 / Great
Ball ×7. Ordinary native START > Save produced generation5 SHA
`2b0ec4edb20468b1d11d2361ee87c22142bfad4aedcadbbaa0a6e1e2df636163`.
Another fresh mGBA process cold continued and displayed ×2 / ×7 again.
Section authentication/readback confirms native Rare Candy unchanged at key raw68
×1 and exactly both shared quantities. Regional departure into the FireRed
profile preserved foreign Potion ×2 and Thunderbolt TM ×1 escrow and the
updated ball counts; this is not a physical TARDIS trip. Ghost's monochrome
native LCD is intentional. Native screenshots reviewed, not distributed.

The controller scripts use the existing probe's volatile input and exclusive
private output files, and should run in fresh private directories. The test
module is parametrised with exact owner donor and previous native Save paths:
`XGBA_GHOST_GREY_DONOR`, `XGBA_GHOST_BAG_SEED`,
`XGBA_GHOST_BAG_NATIVE_AFTER`. Native local Ghost Ball and TM custody tests
use explicitly synthetic pocket edits with exact native format then verify that
their byte spans remain unchanged. They do not claim actual TM teaching or
native acquisition.

Run `PYTHONPATH=tools python -m unittest discover -s tests -p 'test_xgba_tardis_ghost_bag.py' -v`.
Five new tests plus five regional ledger checks and six existing machine bag
checks passed; one optional source-profile regeneration skipped.
