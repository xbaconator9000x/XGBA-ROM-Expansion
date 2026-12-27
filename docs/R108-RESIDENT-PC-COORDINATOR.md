# R108: reusable resident shared PC service

Base `329d37abd2752f5aac4700795069f1908b4bf159`. The R105/R106 exact
RR/Ghost native selector and native party/PC layouts are retained unchanged.
Instead of a test calling `Receiver.arm` and `consume` with its selected
page, a resident host can now call the production service to observe each
native frame and transact the actual guest-generated request. There is no
developer page number in this API.

## Host contract

1. Open/create an owner-private paired checkpoint file, using the reviewed
   active world, exact original donor, exact R105/R106 cartridge, and existing
   trusted identity/encoding registry:
   `Checkpoint(path, bindings, world, original_bytes, selector_bytes)`.
   For a first installation only, call `publish(store, flash, expected_sha=None)`
   with a previously verified **active** logical page and exact native Flash
   (cache epoch, observed owners, native save generation and box title must
   all match). It will not silently migrate unreviewed inventory or stale
   page data. An existing checkpoint must not be overwritten.
2. `recover()` returns the canonical store, its paired complete native
   Flash, and the checkpoint hash. Mount exactly that certified Flash and
   selector cartridge on the local native core, then bind
   `ResidentPC(checkpoint, session)`. It refuses any mismatched core.
3. The host calls `advance(frame_callback, frames)` (callback executes
   exactly one native frame and releases input) or `poll()` immediately
   after each equivalent serialized native frame. The existing resident
   session adapter uses the same memory/Flash/LCD interface as R105/R106.
   Return statuses to a host user-visible notice layer. An exact observed
   shared-chooser opening arms one request. Only the exact closed field
   with a guest token can resolve it. Cancellation, invalid capacity,
   unsaved aliases, wrong context, stale token, timeout and replay do
   not change ownership. Expiry cannot re-arm the same interaction.
4. A complete ordinary native Save observed at the reviewed field is
   reconciled automatically, after exact live party and PC alias readback.
   The active box title remains a native projection; it is not ownership.
   Unsupported acquisition/release and unreviewed record changes refuse.
5. `faulted` is a hard stop: no more frames through this service until both
   durable halves are recovered and the host remounts them. A checkpoint
   CAS conflict is also a hard stop, rather than an invitation to rebase a
   stale running core onto another owner's save.

## Atomic publication

The local POSIX checkpoint is one atomic envelope, with checksum, exact
world/donor/cart and complete trusted binding pins, canonical state and
active native Flash. It uses a private regular file, private CAS lock,
temporary file, fsync, atomic replace and directory fsync. Every update is
recomputed from the prior committed state and must be either the existing
reviewed named page operation or ordinary native reconciliation. Hidden
canonical owners, other world caches and capacity cannot silently change.
This closes the earlier logical-store-only durability gap: a cold mount
never pairs a new logical page with an old native Flash.

The existing checked transaction writes only allowed native PC bytes and
sector checksums; an ordinary save is game-authored. A pre-publication
failure restores original live PC and Flash with full readback. If rename
completed but directory durability is uncertain, the service stops, retains
the new native/paired state, and requires joint checkpoint recovery.

## Verification and limitations

New independent tests use fictional complete native-shaped Flash and
EWRAM (synthetic exact pins and LCD witness bytes **only inside tests**).
They drive the service's frame callback, actual existing selector receiver,
codec, page transaction, native box name, local story marker, ordinary save
reconciliation, cold recovery, 111/next/previous paging, cancellation,
invalid/expired/unarmed request, unsaved live alias, external CAS conflict,
forged hidden-owner edit, corrupted envelope, atomic failure and uncertain
publication. No donor/ROM/native save included.

This is a host-side reviewed resident service for the RR/Ghost selector
cartridges and their scoped PC sites, not a newly verified emulator gameplay
run, all-game capability, TARDIS trip, or C coordinator wiring. The
separate C TARDIS coordinator and Android UI still need to call an adapter
to this production boundary (including displaying its host notices).
Earlier R105/R106 actual native selector and ordinary-save proofs remain
unchanged. No R104/R107 travel replay or proof was claimed.
