# R113 — one durable owner for the PC and travel

A separate per-world PC checkpoint cannot safely be committed beside a
different TARDIS ledger. This source checkpoint adds a common, private,
generation-CAS owner for exactly the reviewed RR and Ghost selector profiles.
The origin-only Ghost profile is explicitly excluded. Each world has a
registered Flash mirror, cartridge/donor digest and native cache metadata.
Only the active mirror can accept ordinary PC Save/selection transactions.
An inactive mirror can hold old projected bytes but is not an additional
canonical owner and must never execute as an independently owned party.

The existing `ResidentPC` selector service consumes the same owner using
an active-world handle. Page changes and ordinary Save reconciliation apply
the existing reviewed validators and preserve the other mirror exactly.
Travel computes the destination native page from that same logical store,
requires the complete source and destination saved mirrors and live aliases,
checks source read-only and performs complete target EWRAM/Flash readback
before atomically publishing both mirrors and canonical state. A request
cannot implicitly acquire/release a Pokémon or revert progression. Failure
before publication rolls back and verifies both peers. Directory durability
uncertainty after rename is fatal: recover both mirrors, never roll back
a committed owner.

Only the existing R105/R106 two-world profile family is represented.
Bag/quest state, new acquisitions, source/destination callbacks and native
TARDIS routing/acknowledgement are not expanded by this change. In particular
the C/JNI visual-only coordinator still safely pauses for PC requests.
The multi-owner API must be wired to the C frozen-core handoff and route
event generation before enabling the selector cartridges in that host.
Do not run a separate legacy TARDIS ledger alongside this owner.

## Verification

The actual Python resident PC selector and new single owner are exercised
with fictional but full-size native-layout RR/Ghost snapshots. The regression
visits Box 111 in RR, traverses to Ghost using the same canonical file, visits
Box 112, and returns to Box 111 in RR. Both peers' checked snapshots and
canonical identities are verified; stale former-active host, re-opened owner,
partial-write rollback, interrupted rename, changed dormant mirror and
publication uncertainty are checked. No originals, donor bytes or saves are
included. Native fixture recovery was unavailable on the read-only restored
computer, so this is not actual native emulator acceptance or Android/JNI
integration, nor a claim that the seven-world campaign now works.

```sh
PYTHONPATH=tools:tests python -B -m unittest test_xgba_resident_pc_multi_owner -v
```
