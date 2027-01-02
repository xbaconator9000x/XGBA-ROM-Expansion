# Single-owner visibility journal (pure synthetic protocol)

Parent: `b20ed0e7aa7eb7a03d032b9c347444ff6d40ce15` (physical mixed-SKU slot budget and visibility receipt).

## Existing source and integration boundary

The existing public `xgba_resident_pc_coordinator.Checkpoint` and
`xgba_resident_pc_multi_owner.MultiOwner` write a single private,
hash-checked owner envelope containing canonical store plus active/all
native Flash. Publication is CAS guarded under the same lock, writes and
fsyncs a temporary file, replaces the current file atomically, and fsyncs
the parent directory; uncertainty after replacement stops the peers.
The public MultiOwner registry is exact RR/GG with optional dormant H&S,
not the complete later seven-world owner, and its current bag validation
recomputes profile visibility. The public seven-native source planner does
not persist the new explicit physical-slot visibility receipt. No real
owner schema, existing saves, journal files or later private runtime are
modified here.

## Isolated pure model

The new `xgba_visibility_journal` module models a *single* canonical JSON
envelope, not a second independently mutable receipt file. It binds
schema and binding-registry digest, prior committed envelope hash, owner
generation, canonical bag ledger, exact visibility receipt, all seven
reviewed donor/runtime identities and native generation/hash pins, and an
opaque synthetic PC owner token. Each mirror contains a synthetic token
whose hash stands in for independently authenticated native bytes.
Decoded active-pocket evidence is keyed by both world and snapshot hash.
This is not an actual Flash format or a substitute for native/PC validation.

The model recomputes ordinary-save receipt settlement and target travel
projection before admitting a candidate CAS. A travel keeps canonical
shared quantities/local buckets and every non-target mirror exact; an
ordinary save retains all other mirrors and accounts only authenticated
active decoded stock. Recovery reads only the authoritative current
envelope and requires an independently trusted allowed current digest,
registry and decoded active snapshot. Missing/corrupt/untrusted current
does not cause promotion of a pending candidate. Modelled interruption
before pending sync, after pending sync, after atomic replacement and
directory durability uncertainty show old/new authoritative alternatives
without merging halves. The caller must supply trusted allowable current
digests after uncertainty; this does not implement a real durable
anti-rollback anchor or filesystem.

## Pure results and limitations

49/49 source-only Python unittest groups passed (42 preceding tests plus
seven synthetic owner-journal tests). New tests cover one-envelope
identity, ordinary-save settlement, full target reprojection and all six
dormant mirrors, prior/candidate CAS and duplicate replay, wrong
schema/checksum/duplicate JSON field/registry, forged dormant mirror,
missing independent decoded readback, same-SKU escrow acquisition
collision, pending refusal, and four publication/restart outcomes.
All owner tokens and mirror data are synthetic; tests use no actual ROM,
native save, native execution, private receipt or real journal writes.
The prior 42 source tests and all established native route receipts stay
unchanged.

Real integration remains blocked on separately reviewed seven-world owner
envelope source, canonical PC/native mirror authentication, explicit
receipt schema migration/recovery and actual atomic owner durability plus
native cold verification. No automatic legacy migration, native stage
hookup, public release, actual journal persistence or physical travel
certification is claimed.

From a normal checkout, rerun the 42 previous source tests and:

```sh
PYTHONPATH=tools:tests python3 -B -m unittest -v test_xgba_visibility_journal
```
