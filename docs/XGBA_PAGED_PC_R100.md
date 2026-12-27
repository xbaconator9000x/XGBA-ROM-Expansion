# R100 scalable shared PC placement

R77 already supplied the canonical PID+OT identity, full exact origin
record, trusted Binding/Revision/View encodings, and the native party/box
Snapshot/Owned types. R100 extends **logical placement**, without creating
a second identity system, rewriting the original ledger code, or touching the
common resident host. The old logical Position ceiling was 2,100.

A versioned logical store holds up to 1,000 30-slot boxes (30,000 logical
box slots) plus six native-compatible party members. Allocate boxes as
needed, expand explicitly, no silent deletion or shrink. The upper bound
is an intentional safe storage limit, not a GBA native PC memory claim.
Every canonical owner carries the same PID+OT ID, exact full 100-byte
origin card, origin and species ref, binding revision, and unique logical
position. Native projections use the existing R77 physical View and
Position shape. An opaque unknown card can remain boxed with origin and exact
bytes but must not project or withdraw until a trusted binding matches its
origin, species and exact revision; a missing or wrong native encoding
cannot become a default species. Trusted registry is external, not imported
as authorization from PC JSON. A checksum is corruption detection, not an
authentication signature.

## Page allocation and custody

* One logical 30-slot box layout for every game. Native reviewed windows
  may cover one box (RR first 30 slots, width58) or 14 boxes (GG 420 slots,
  width80). `page * native_capacity + physical_slot` uniquely maps to the
  logical position. Last-page padding cannot become new logical ownership.
* `relocate` supports deposit, withdrawal, explicit swap and moving between
  arbitrary logical boxes; party is compact with at least one playable
  member. `sort_boxes` compacts/sorts a range by species, origin then stable
  identity, never duplicating or reconstructing cards.
* `project` presents only reviewed destination encodings. Unknown/unsupported
  occupied slots become explicit escrow positions, not vacant canonical
  slots. Native deposit into an escrow hole or padding is refused; native
  reconciliation accepts precisely the previously visible identities,
  monotone trusted revision ranks, unique physical positions and a valid
  compact party. No implicit capture/release. The future native UI needs
  lock/escrow affordance and page navigation before allowing such operations.
* `stage_native` authenticates the entire snapshot using the existing
  native R77 profile, verifies the exact cached prior world Flash hash,
  generation and observed physical owners, then reuses the native rewrite
  codec for selected physical rows. Unregistered native box rows refuse.
  Exact readback is required by `commit_page`; stale plans cannot apply as
  new acquisitions. Only one active canonical store owns records; dormant
  world native snapshots and observed IDs are explicitly cached mirrors,
  not authorities. Page switching on the *same* native world replaces old
  visible slots, not appends. Reconciliation of an already edited canonical
  state refuses old active page epochs until reprojected.
* `migrate_v1` accepts a validated R77 Ledger, preserves its exact record
  revisions, native checkpoint hashes, generations and physical page-zero
  observations, and expands the logical capacity with no record loss.

## Durable store boundary

The v2 document stores canonical records and cache metadata, with canonical
JSON SHA-256, duplicate keys/identities/positions rejected and current
known records checked against trusted external bindings. Corrupt checkpoint
recovery refuses rather than guessing. A durable POSIX local publication
uses an exclusive lock, exact prior-file CAS SHA, consecutive generation,
no ownership/provenance loss, fsync temporary file, atomic replace, and
directory fsync. Interruption before replace leaves the old file recoverable;
directory-fsync failure after replace is explicitly uncertain, requiring
stop and recovery, never fake rollback. Uncommitted temp files do not
supersede the named checkpoint. Native Flash + PC/bag ledger atomic paired
publication is still the resident coordinator's responsibility. No Windows/
Android durable file protocol implied.

The native stage/commit API here uses ordinary Flash snapshots rather than
free-running UI hooks. On a real world switch the resident host must freeze
the sole active world, reconcile unsaved active changes before staging a
new page, clear or retain explicit dormant mirrors without ever treating
them as ownership (R77 clears transferred source box records), pair exact
native Flash/RAM changes with one durable publication, and support rollback.
Live native page switching, actual UI button placement, arbitrary imported
species conversion, real acquisition/release, and all-seven-game coverage
are not yet implemented. Standalone native snapshots are not permission to
run two active worlds or treat dormant native mirrors as new acquisitions.

## Scale and native acceptance

A deterministic **fictional** fixture contained 3,072 distinct canonical
owners (one party, 3,071 boxes) across 120 logical boxes, including 32 opaque
unknown origin records. Highest initial slot3599, expanded to 150 boxes and
moved a record to slot4499. Tested deposit/withdraw, relocation, sort,
serialize/recover, exact stable origin bytes, duplicate and corruption
refusal, stale generation, old ledger migration, pre-replace interrupted
publication, post-replace durability uncertainty, no implicit release and
all windows. Across nine synthetic 420-slot pages, 3,039 boxed owners
visible and 32 escrowed; across 120 synthetic 30-slot pages, 2,762 visible
and 309 escrowed. Every physical page's visible+escrow union exactly equals
the 3,071 boxed owners, disjoint with every other page. The native party is a
single canonical owner, not re-acquired in each page. The 3,072-owner
checkpoint was 1,013,226 bytes. These are synthetic records, not 3,072
native-converted playable species.

Separate **actual native** acceptance reused the exact authenticated R77
two-owner ledger and R76 origin records, no repeat of the already-accepted
TARDIS trip. Migrate and move actual Ghost Rowlet to logical slot3301
(1-based box111, slot2). Project RR page0: no boxed record. Project RR
zero-based page110: native 58-byte slot1. Project Ghost Grey zero-based
page7: native 80-byte slot361 (13th physical box, slot2). At each independent
cold native mount on the exact prior scoped RR / guarded GG candidates,
read the actual native PC storage pointer and verify **all 33,744 live
PC bytes**, active party/count and unchanged Flash. Exact origin bindings
still use the original authorized donor bytes. Both native cards are
preserved; the logical UID remains one owner, not two. The RR page0/page110
Flash hashes correspond to already-known native row clear/re-add; new
high-page GG record is at physical slot361, rather than previous slot1.
No synthetic species inserted into native cartridges, no native UI claim,
no new actual acquisition/travel, no live page-switch-while-mounted claim.
Nine unit tests passed.

Reproduce with prior owner-private archives and original/pinned candidate
donor files already in the authorized receipt directory:
```
PYTHONPATH=tools python tools/xgba_paged_pc_accept.py PRIVATE_RECEIPTS_DIR MGBA_LIBRETRO_CORE
PYTHONPATH=tools python -m unittest discover -s tests -p 'test_xgba_paged_pc.py' -v
```
The curated proof contains only hashes, counts and capacity/page metadata.
No donor ROM, private save, native audio or game artwork is distributed.
