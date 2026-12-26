# R74 — native foreign Rowlet PC custody in Radical Red and Ghost Grey

This exact private continuation starts from the R73 ordinary native RR save
containing evolved Quilava and the origin Ghost Rowlet. Gold walks from
Pallet along Route 1, runs from two ordinary wild encounters, reaches native
Viridian City, enters its Pokémon Center, and opens the actual PC.
No native party/box is directly manipulated during this native gameplay.

Using Deposit Pokémon → Rowlet → Store → Box1, the native party retains only
Quilava, and the actual compressed Rowlet is in the first slot. Native Save
advances generation5→6. Fresh native Continue reads the full stored data,
opens the native PC, and moves Rowlet to the adjacent second slot. That actual
move establishes the **58-byte native RR box record stride** (not the
100-byte party record, not its 80-byte prefix). Normal Save advances gen6→7.
A second cold Continue opens Box1 slot2 and withdraws Rowlet natively.
The native PC clears the matching slot; both party records remain correct.
Save advances gen7→8 and a fresh native Continue reopens it without changing
Flash; both live party aliases and the 33,744-byte native storage payload
match normal Flash exactly. The three native summary screens are byte-identical
to the previous same-session output.

The RR native summary confirms origin ghost Rowlet, GRASS/GHOST, Scrappy,
native RR slot252, XP168 level5, HP19/19, held None, original OT and catch,
Startle35/35, Growl40/40. No learned move or identity is lost. Native
BoxMonToMon restores two unused move-slot PP fields to 35 and sets one
opaque native byte from 0 to 128; the remaining 97 bytes of its party record
are unchanged. These observed normalization fields are not treated as new
moves or canonical identity. Quilava's RR card is byte-identical throughout.

## Cross-origin custody projection and actual native Ghost PC

The separate reviewed projection consumes the exact normal RR boxed Save,
preserves canonical key ghost-grey.1.0.5.species.0001, original PID/OT and
origin encrypted record, captures the exact native compressed RR box bytes,
and retains Box1 slot2. Canonical XP169 is not replaced by RR's projected
XP168. The ordinary source RR exact compressed record is checked against
the observed native encoding: 28-byte header, species/item/XP and growth
fields, four packed 10-bit move IDs, six EV bytes, and reviewed origin/IV
fields. Unknown nonzero held items, unreviewed condition/ribbons, different
origin/species or altered saves fail closed. Only the first two native
RR slots are proven; do not infer general capacity from 58-byte stride.

The exact native Ghost prior Save already owns the corresponding Rowlet
party card. The projection moves its original encrypted 80-byte boxed
prefix into matching empty Ghost Box1 slot2 and clears its duplicate party
slot. It does not copy compressed RR bits into Ghost. Original source files
remain immutable; this is a private static custody projection, not an
already integrated resident TARDIS transfer or simultaneous ownership.

Actual Ghost cold Continue reads the entire 33,744-byte native storage
payload and both party aliases exactly, with only Quilava in the party.
Gold walks out of Pallet, along Route1, runs from three actual wild
encounters, completes the normal Ghost telephone dialogue, enters native
Viridian hospital and uses its PC. The original Ghost Rowlet is visible in
Box1 slot2 with actual native icon and art; native Withdraw restores its
**entire original 100-byte Ghost encrypted party record byte-for-byte**, clears
the native box slot, and displays regional Dex #001, Grass/Ghost,
Scrappy, XP169 level5, HP19/19 and original OT/catch. The other participant
Quilava only gained +2 friendship from walking; all other fields stayed
exact. Native Ghost normal Save gen4→5, separate cold Continue both party
aliases and full storage exact, three summary screens byte-identical and
Flash unchanged. The reconstructed complete native Ghost controller was
then replayed from the exact private projection and reproduced the
ordinary native Save hash exactly.

No arbitrary species, held-item transfer, nonempty box collision, full
capacity, general native box codec, shared coordinator integration, or
same-session cross-world PC custody is claimed. The two independent native
gameplay proofs read and withdraw the same canonical origin record from their
separate exact private snapshots. The stored/withdrawn source native footage
and saves are private; no donor ROMs, raw party cards, artwork or private
proof records are included in the source checkpoint.

## Exact private evidence

| Native normal save | SHA256 |
|---|---|
| RR deposited gen6 | 81130b1b05e9da685c214bc4ff412e25643ee78edbe36ea6b643ad4b4547325e |
| RR moved Box1 slot2 gen7 | c118d11a579322ca2e8b499b35aa9704cb3ac298ad7926edff4bab7815549b5c |
| RR withdrawn gen8 | 2580aad9bbbfd13b6989846cd96f39f3ed88ed8375ba8ad2b6ab09d5096a572e |
| Ghost static projected gen4 | 6c5428863194f15c4ee029afa0f9d060b885bf3ea5baa66bf84d01b1df6491e2 |
| Ghost native withdrawn gen5 | 560195da8521709f7af4f958b02d3ece793b3ac3492b7ffcc0bf603d9af7f824 |

Four focus tests passed. Source helper:
`tools/xgba_foreign_rowlet_pc.py`. Native RR probe CMake target
`xgba-rr-foreign-pc` with exact privately reviewed RR cartridge and the
specified save and hashes, plus the controllers in tests. The existing
`xgba-ghost-foreign-summary` probe accepts the R71 exact guarded ROM, generated
Ghost projected save and hashes. Use a fresh output directory for every
controller; optional tests consume explicit XGBA_R74_* input and receipt
directories. All files containing actual gameplay or source bytes remain
private.
