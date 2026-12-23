# Radical Red 4.1 native party witness

Status: **native acquisition and read-only decode verified**. Not a shared
party writer, save migration, or route integration. No ROM, save, individual
Pokémon bytes, or savestate is distributed.

## Reproduce with private inputs

The original private archive was not accessible via the current connector's
binary transfer. [The author's official 4.1 patcher](https://patch.radicalred.net/)
advertises `patches/4.1.zip`, containing `4.1.ups` (SHA-256
`cc9279e126540f8f43088d4678bf72479da44e9e8c8c466372d5a1a0e0a5a223`).
Apply it locally with the user's exact FireRed 1.0 Squirrels image:

```sh
python3 tools/xgba_tardis_ups.py PRIVATE-FR.gba 4.1.ups PRIVATE-RR.gba
bash tools/xgba_tardis_rr_starter_replay.sh MGBA_LIBRETRO.so PRIVATE-RR.gba NEW-PRIVATE-DIR
```

The patched 32 MiB image was byte-identical to the pinned private donor,
SHA-256 `679d112cdfe699c2793d82c7e7999ac9dfca9e222ad5a85d4f8f1e457cd0283f`.
No alternative release was assumed compatible. The replay uses Python Pillow
only for PNG captures. It opens the exact original ROM in mGBA from New Game
with ordinary inputs, makes a fictional player Ra, goes downstairs and outdoors,
triggers Oak at the grass, chooses the right lab ball (the native Cyndaquil
selection), names it A, and saves through the menu. A separate emulator process
initialises with the 128 KiB Flash and presses Continue into party view. No
savestate, save injection into the acquisition run, scripted warp, or imported
Pokémon is used. The cold replay seeds only the game's unchanged native save.
The script compares before/after Flash for both cold reads exactly and emits
read-only receipts. It then also proves the genuine native party Item → Take
transaction on a disposable fictional save, saves from the menu again, and
cold-opens the native summary. The active generation increments once, the old
bank remains intact, and only byte `+0x22` in the 100-byte party record
changes (139 → 0). The four header bytes at `+0x1c..0x1f` are unchanged
and zero in both specimens; do not apply or populate their stock FR record
checksum by analogy. Native Flash sector checksums still validate.
This differential does not establish the purpose of those header bytes
for other RR species/records.

## What was verified

- Native choice identified Cyndaquil; native game confirmed Ra saved. Fresh
  Continue showed the same female Cyndaquil A, level 5, 20/20 HP. The summary
  displayed Calm, Oran Berry and public OT ID 46510; known moves showed
  Tackle 35/35 and Leer 30/30. Cold Flash unchanged. Two separately scripted/
  staged input acquisitions produced separate save digests but identical starter
  data for the tested timing.
- The exact donor contains the matching CFRU sector table at file `0x1148bf0`,
  with 14 logical regions per bank and 4080-byte full chunks. The reviewed
  [CFRU source table](https://github.com/Skeli789/Complete-Fire-Red-Upgrade/blob/b637a27898b14e25dd24d0f69a3e302f0069deb8/src/save.c)
  matched all 56 bytes in the actual donor. The slot signature is
  `0x08012025`, the footer begins at `0xff4`, and the whole logical bank
  validates with its native sizes. Loading is by logical sector ID with a
  generation/duplicate/incomplete-bank check, not fixed file positions.
  All three existing retail/expansion profiles rejected the native RR save.
- Within sector 1, native party count is at `+0x34`; the first 100-byte
  party record follows at `+0x38`. The one-member specimen decodes with
  fixed fields consistent with
  [CFRU's Pokémon struct](https://github.com/Skeli789/Complete-Fire-Red-Upgrade/blob/b637a27898b14e25dd24d0f69a3e302f0069deb8/include/pokemon.h).
  Its fixed plaintext growth/attack/EV/misc fields cannot be passed into
  the existing FR/H&S/EE record decoder as-is. The public ID is only the
  low half of the OT ID; the witness keeps the full 32 bits. The decoded
  IVs were 23/15/6/16/16/22 and EVs all zero in HP/Atk/Def/Spe/SpA/SpD
  order. Numerical IVs were decoded from the source-confirmed fields, not
  independently read off the game's letter-grade UI.

## Safe next projection gate

Identity fields (full PID and OT ID, verified Latin nick/OT) and common
Cyndaquil/Tackle/Leer data can be represented canonically. Match held items,
Poké Ball and provenance semantically, not by number: RR's test Oran Berry is
139 and its ball field is 3; present H&S and vanilla FR witnesses require no
held item and have different ball fields. Never treat the mismatch as consent
to clear the held item or overwrite met/engine-only data. A future reversible
writer should retain the untouched native donor record, reject unsupported
mappings, avoid copying RR cached stats onto a ruleset with different base
stats, verify held-item return/provenance and all unowned bytes, test native
Save/Continue after a mutable change, then widen profiles. This checkpoint
implements none of those writes. Multi-member parties, alternate abilities,
eggs, custom moves, PC, Dex, bag, different versions, and travel remain out of scope.

Run focused tests:

```sh
python3 tests/test_xgba_tardis_rr_party_witness.py -v
XGBA_RR_ROM=PRIVATE-RR.gba XGBA_RR_STARTER_FLASH=NEW-PRIVATE-DIR/repro.sav \
  python3 tests/test_xgba_tardis_rr_party_witness.py -v
```
