# R75: real same-session shared party and bag

New opt-in common coordinator mode:
`--shared-pair-bag-resident manifest.tsv ghost-grey bridge.py original-ghost-save ghost-original.gba rr-original.gba`.
The existing exact two resident cartridges, native bootstrap seeds, and
authorized original donors are required. No original input is modified.
The old pair, three/four-world, and five-world modes are unchanged.

The native common host captures both authenticated boarded contexts (actual
Pallet TARDIS coordinates GG25,13/RR20,13, exact live callbacks, full EWRAM,
mounted ROM and saved Flash hashes). The active ordinary Save must have
been made outside that exact phonebox; the one reviewed dormant RR seed
at 21,14 is also allowed. Live position is not faked to match an old save.
The R74 Python composed planner verifies actual saveblock pointers, local
trainer and all native bag pocket rows (including regional TMs), the
rotating Ghost quantity key, both live party mirrors and the shared
generation. Its candidate Flash/ledger/plan are staged, never published
by the child. The C host rechecks both complete snapshots, hash-bound
plan, exact allowed addresses, duplicates and independent native Flash
write bounds (party/ball or RR item/ball extension only, no machine or
regional key pocket writes). The existing R43 rollback-capable transaction
publishes one authoritative owner/party/bag ledger only after native
write/readback/RTC checks. Unsupported destination, changed data outside
the approved region, stale snapshot, unsafe callbacks, stale save or
unreviewed party mutation fail closed.

## Actual continuous native proof

One common C host, no reset/title at the warp midpoint, three authentic
native TARDIS requests:

1. Ghost Grey ordinary native Save at TARDIS (generation 4) contains ten
   Poké Balls and both existing reviewed party identities. The first
   native travel to RR commits 172 bytes (170 party alias + 2 bag bytes).
   RR's actual Bag shows Poké Ball ×10.
2. In native RR, walk from Pallet box into player's house, ascend stairs,
   open bedroom PC and withdraw its **existing Potion ×1** (no artificial
   Potion injected). The PC is empty; the native Bag shows Potion ×1.
   Toss one Poké Ball using the real Bag menu. Walk back to the box and
   ordinary in-game Save (RR gen4): Potion ×1, Poké Ball ×9, both party
   cards unchanged and PC item removed. Return directly to Ghost Grey.
   Only one bag byte changes; GG Bag shows nine Poké Balls, no native
   Potion (Ghost's incompatible medicine remains distinct); canonical
   Potion ×1 is escrowed, never deleted or aliased.
3. Toss one more Poké Ball using the actual Ghost Bag and normal Save
   (GG gen5). Return directly to RR. One bag byte changes; actual native
   RR Bag displays Potion ×1 and Poké Ball ×8. Both Pokémon persistent
   PID/OT, origin/XP and complete per-native cards remain identical.
   Projected final native RR Flash SHA
   6e60aacdc47b756ba21c0d2b6a48b48cbf2302076a52618a2377721b0965fb23.

The entire controller replay was rerun with the strengthened C Flash
allowlist, reproducing all six native/projected Flash fingerprints exactly.
Only the two reviewed campaigns are admitted. No native regional TM
acquisition in this replay; local TM/machine pocket preservation is
tested independently in the existing adapter and excluded from the
new host's allowed writes. No claim of arbitrary items/species,
worldwide inventory, seven-world demo, PC item synchronization, or
Android packaging.

Reproduction controller:
`tests/xgba_tardis_pair_bag_resident_controller.txt`; receipt checks:
`tests/test_xgba_tardis_pair_bag_resident.py` with
XGBA_PAIR_BAG_RESIDENT_RECEIPT, XGBA_GHOST_GREY_DONOR,
XGBA_RADICAL_RED_DONOR. Owner-private gameplay receipts contain no ROM
or assets for distribution.
