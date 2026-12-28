# R118 — one durable PC, party and regional bag owner

The previous MultiOwner kept two exact native Flash mirrors and one
paged PC/party ownership document, but did not own shared inventory.
The opt-in `MultiOwner(..., shared_bag=True)` now adds a regional
bag to that **same** file and CAS publication. The bag schema pins the
exact original/selector cartridges, Pokémon binding registry and
reviewed regional item mapping. PC-only R113 files remain unchanged
and cannot be silently opened as joint owners. New joint initialization
uses only the active native bag for shared quantities; dormant bags
supply only their own local pockets. A trusted existing regional ledger
may be explicitly supplied where it has already established escrow.
No migration or inference from stale dormant quantities.

Every recovery validates both native mirrors and local buckets, canonical
bag order, the active shared projection and the same PC/bag generation.
Every page change carries inventory unchanged into the new generation.
Ordinary Save reconciles the active world's complete native inventory
while preserving unavailable canonical semantic tokens and other
worlds' local items. The existing R117 frozen host now authenticates the
native bag mirrors at cold admission, page prepare/commit and Save
prepare/commit; the checked original pockets, native callbacks, full
Flash and live SaveBlock pointers use the existing exact bag ABI.
The numeric selector eligibility is explicit, only R105 RR and R106
mixed Ghost; original-only Ghost, legacy transports and arbitrary
ROMs remain excluded. Regional keys and unsupported native TMs remain
local as in the existing conservative adapter. No new item effect
or universal item compatibility claimed.

A new `travel_joint` method stages the PC/party plus independently
validated bag projection across a paused peer pair in one transaction.
This is a **PC-context diagnostic handoff**: both peers must be at the
exact reviewed closed selector field and provide full frozen snapshots
(EWRAM, IWRAM, Flash, LCD), both have zero selector token. It keeps the
source unchanged, merges disjoint destination party/PC and bag plans,
checks the final complete native readback and publishes once; failure
before publication demands byte-exact rollback, ambiguous publication
leaves the peers stopped for cold recovery. The old PC-only route
is explicitly refused for joint owners. It is not a native TARDIS portal
adapter, because those contexts and the actual selector donor pair
still need verification.

The original fictional native-layout fixture uses actual RR extended
bag and Ghost encrypted pocket decoders/writers (only donor pins
substituted in the fixture), and full-size checked party/PC snapshots.
RR 10 balls → stale Ghost 90 corrected to 10; native-shaped Ghost Save
consumes seven, then Ghost → RR corrects dormant RR ten to three.
Keys remain separate, a reusable TM semantic escrow survives, canonical
Pokémon and ownership unchanged. Tests cover page/Save readback and
exact cold joint recovery, invalid bag aliases, wrong mode/generation,
partial RAM apply and publication rollback, explicit uncertainty stop.
No actual donor gameplay or native guest-triggered route is claimed.
