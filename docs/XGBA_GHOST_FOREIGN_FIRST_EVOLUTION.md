# R71 — native first evolution of foreign Cyndaquil in Ghost Grey

This is a private, exact source-bound continuation, not a general release or
the entire journey. The actual expanded Radical Red evolution table is
0x17cd9b0 with 128-byte species rows and five verified native pointer references.
Its Cyndaquil record is (4,16,156,0), i.e. level 16 into its origin Quilava.
The unused legacy stock table says level 14; applying it would be wrong.
Quilava's original later edges are method 22 level 36 → 1299, and method 23
level 36 → 157. Those conditional edges and both later species remain
unmapped, not silently treated as stock evolution.

The origin namespace contains the full native evolution metadata, both origin
learnsets, and authentic Quilava resource pages. Destination slot 441 is
appended beyond the R67 Cyndaquil slot 440. Copies preserve each earlier
native graphics/stats/name/icon/coordinate/evolution/learnset prefix; the
original table bytes and IDs remain unchanged. The one intentional existing
foreign edge replaces the empty 440 evolution record with the exact native
level-16 condition and the newly appended target. Quilava's ordinary ability
is Blaze. Battle palette/icons match the destination's monochrome convention.
Only the two current mapped moves are bound for this private near-threshold
witness, and neither source species has a learned move at level16. Later
learnsets, hidden abilities, battle behavior on Quilava, TM and later
evolutions remain unverified.

## Native replay and integrity

An explicit disposable near-threshold fixture uses the exact R68 normal
post-rival save (which genuinely contains Cyndaquil level6 and Rowlet level5).
The test moves that same Cyndaquil to level15, XP2534 (one before level16),
recalculates its stats and puts one actual native Rare Candie into the key
items pocket. This is **staged XP**, not an organically played level6→15
campaign. It does not change the species, moves, PID/OT, IVs/EVs, catch
metadata or source campaign. The source save is immutable.

Using the native Gold avatar, the actual Ghost Bag key-items screen shows
Rare Candie, selecting Use and Cyndaquil produces the native Lv16 message and
standard animated evolution, ending with the genuine "Congratulations! Your
A evolved into Quilava!" screen. Native summary then shows Quilava, FIRE,
Blaze, Calm, no held item, XP2535, HP48/48, Tackle35/35 and Leer30/30.
Friendship increases +5 through the actual native candy. Rowlet is exactly
unchanged. Rare Candie is a reusable native key item, so one remains.

The first private run exposed a real bug: stock Dex conversion of foreign
slot441 accidentally set native national296, despite summary showing an
unknown number. The final candidate guards only the actual ordinary native
evolution Dex write callsite for slots440/441. It calls the same native
flag routines for original native species, while skipping the two unallocated
foreign slots. This deliberately does not pretend that a foreign regional
Dex entry has already been allocated. The guarded and unguarded ordinary
native saves differ in exactly four native bytes (the erroneous seen/caught
flag and both mirror copies), each differing by the same 0x80 bit. All other
section data is identical. No misplaced native Dex flag remains in the
guarded save. Other Dex entry points and trade evolution are unverified.

Guarded private ROM SHA256
`3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4`.
Derived private near-level fixture SHA256
`880856e4facb2a22ef1f21900a91d797d3757adebd738c9ede581e9642b37157`.
Ordinary native Save advanced generation 3→4 SHA256
`135effa77fb0a76c6490e62f520439961b5dca8715252c743087e4cc6c596543`.
Fresh native Continue reopened both exact 100-byte records in both live
party aliases. All three summary screens were byte-identical to the
same-session output; native Flash remained unchanged. The private screenshots
were individually reviewed. Four focused tests passed. This is a scoped
native evolution and persistence proof, not integrated origin custody of a
new form on reverse TARDIS travel or a released general species importer.

## Reproduction

Build the existing `xgba-ghost-foreign-summary` mGBA executable. Use exact
owner-supplied original Ghost/RR and reviewed R67 cartridge/private R68 actual
ordinary rival Save. Generate the new binding and threshold fixture with
`tools/xgba_ghost_foreign_evolution.py`; do not distribute the generated ROMs or
private data. In a new private directory run the probe with generated ROM and
save paths and exact hashes above, feeding
`tests/xgba_ghost_foreign_evolution_controller.txt`. Then in a separate
directory cold Continue the ordinary saved result with
`tests/xgba_ghost_foreign_evolution_cold_controller.txt`. Optional tests
read the exact private input, receipt, cold and unguarded directories through
the documented XGBA_R71_* environment variables.

No copyrighted ROM bytes, asset data, save records or rendered gameplay are
included in this source checkpoint.
