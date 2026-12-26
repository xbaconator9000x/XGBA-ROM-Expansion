# R48: use one verified transaction in the actual resident coordinator

The R43–R47 native replay harness used a stronger transaction than the interactive
`xgba-tardis-coordinator --shared-resident` command. This change removes that
split: both paths now share the same Flash/RAM/RTC/ledger commit implementation.

The coordinator selects exactly one existing destination adapter, refuses
unapproved changes before mutation, verifies the staged candidate and live
native preimages, applies and reads back Flash and planned live RAM edits,
checks the unchanged 16-byte native RTC trailer, and then publishes the
canonical ledger by same-directory rename and fsync. Partial writes and
failed publication restore and independently verify prior Flash and RAM;
unverifiable recovery or post-rename fsync uncertainty halts the session.
A zero-delta travel still publishes the ledger but does not rewrite Flash.
Candidate symlinks, FIFOs, and replacement between precheck and publish are
refused. No new game profiles or save permissions added.

New test target `xgba-tardis-r48-transaction-test` exercises the actual
production adapter with real on-disk candidate/ledger files, mock mCore
Flash/bus operations, and native VFile RTC metadata. Local compiled
against pinned mGBA fd9dc5c2...: 10 cases passed including changed and exact
commits, stale Flash/RAM, symlink/FIFO, partial restore, substituted candidate,
failed rename, and retained RTC. Actual production coordinator and R47 witness
compile/link. This is new integration/safety work, **not** a repeat of the
previous three-world native gameplay or a claim of four-world completion.

The cloud restored an older workspace snapshot after the last run: the
R47 source, controllers, exact pinned hashes, and prior verified result
remain in GitHub, but its locally saved ROM/Flash assets from the previous
workspace snapshot are not present. Recover only private user-authorized
inputs needed for a new integrated proof; no raw ROM distribution or
unnecessary repeats. For durable future checkpoints, preserve exact generated
controller scripts, source and reconstruction instructions in Git, and
private locally generated Flash receipts through an authorized durable
storage destination rather than assuming scratch survives.
