# R49: exact natural Odyssey live PC projection in the actual coordinator

The previous interactive resident Odyssey adapter validated only selected Flash
sectors and the two reserved end-of-PC cards. This blocked general
canonical-projected compatible PC slots and did not independently verify the
whole active Flash bank before planning live changes.

The new exact natural walk ROM adapter is part of
`xgba-tardis-coordinator` (not a standalone conversion). It checks all fourteen
native sector checksums for both snapshots, unique active generation/bank,
same offsets/generation, actual trainer identity and party RAM/mirror, and
all 420 native 80-byte PC records at the exact saved/live locations. It
allow-lists only reviewed identity on first arrival, bounded party/PC changes
and corresponding checksums. First arrival keeps the native Talrega pair
shape and gender; the canonical bridge still requires exact initial local
custody. Later identity rewrites, regional bag/machine or metadata writes,
foreign bytes and stale RAM fail closed. The R48 durable transaction remains
the publication/rollback mechanism. No new ROM hash accepted; a large live
write count still fails rather than silently dropping records.

Local pinned actual mGBA linked both production coordinator and new
`xgba-tardis-r49-odyssey-live-test`. Synthetic bus/Flash tests passed first
arrival with existing local pair and party mirror, PC edits including a
sector boundary and final card, readback and rollback; refusals for PC
header/metadata, local bag, unrelated Flash, bad checksum, same-generation
twins, newer incomplete generation, avatar rewrite, stale native PC/party,
wrong ROM, and revisit identity rewrite; positive revisit party/PC update.
The synthetic records are not gameplay data. This extends the actual
coordinator's source; **not** a new joined native fourth-world proof. Exact
natural Odyssey arrival save and current resident private test inputs require
recovery or a new natural prerequisite within the next joined run. The
previous three-world native proof and prior Odyssey saved-checkpoint
gameplay remain valid as their own evidence.
