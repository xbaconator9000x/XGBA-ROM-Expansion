# R93: two items that look alike have different stock-routine XP effects

**Superseding active-game evidence (R94):** the RR 150% stock-routine
result below is an isolated native CPU witness, not the active RR 4.1
battle engine. R94 traces the expanded reward path: actual normal XP ×1,
local Lucky Egg ×2.5, and distinct foreign Kinder Egg ×2. See
[XGBA_HELD_XP_BATTLE_R94.md](XGBA_HELD_XP_BATTLE_R94.md). The historical
R93 measured branch results remain valid for the isolated routine only.

This source-only investigation builds on R91's conservative 581-binding item
index and exact user-owned Ghost Grey and Radical Red donors. Do **not**
map Kinder Egg to Lucky Egg just because both use slot 197 and held-effect
code 40, parameter zero.

| Exact native engine/item | Base 101 XP | Base 257 XP |
|---|---:|---:|
| Ghost Grey: no held effect | 101 | 257 |
| Ghost Grey: Kinder Egg | 202 | 514 |
| Radical Red: no held effect | 101 | 257 |
| Radical Red: Lucky Egg | 151 | 385 |

Both original ARM7 Thumb routines use effect ID 40, but the Ghost branch
at native 0x08021dba contains a **200 percent** multiplier while the exact
RR routine contains **150 percent**; both use the original integer divider
(100 divisor). This was not inferred from text or a raw item enum:
the exact original getter (0x0809a924), parameter getter (0x0809a948)
and XP arithmetic branch were executed on mGBA, using a private in-memory
diagnostic that sets the original expected registers and returns from the
next native instruction. Original multiplication/division/store instructions
were untouched. Both originals and reviewed code/record/description
digests were checked before using the diagnostic.

## Selective foreign held-effect diagnostic

The private RR diagnostic materializes the Ghost original held identity
into exact unused-row slot 375, not its native local Lucky Egg slot 197.
The occupied slot check is tied to the exact RR donor and placeholder-row
digest, not a generally available allocation rule. Original name, price,
description and private source icon/palette contents were materialized and
read back; the exact already-identical no-field-use callback is retained.
Other native item rows and the original native RR XP branch remain byte-for-byte
unchanged. The diagnostic alias candidate hash is
`d7cc43bc6ff78b9670a2d91c74c01deafc009f43f6dac481e7545d59035f8897`.
Each trial used this same alias candidate before adding the per-input private
boot harness.

| Same private RR alias candidate | Base 101 XP | Base 257 XP |
|---|---:|---:|
| No held effect (native path) | 101 | 257 |
| Local Lucky Egg ID197 (unchanged native path) | 151 | 385 |
| Kinder Egg diagnostic alias ID375 (origin handler) | 202 | 514 |

The held effect and parameter for the alias came from the **native RR item
getter**, and the explicit origin-specific Thumb adapter used the RR native
integer division function. Its dispatcher distinguishes the exact alias
ID selected by the source identity binding; it does not globally double
Lucky Egg or match an arbitrary code40 item. The committed source-only
proof receipt records 14 measured CPU results, original/adapter path,
candidate identity and no-save-write flag. The emulator's mapped EWRAM
was read directly after a diagnostic completion marker. The test did not
load or write a player save and did not execute or distribute game music.

### Current integration scope

`select_effect` verifies the existing origin receipt and returns either
native-origin, foreign-handler-required or escrow. A foreign-handler-required
result has **no playable native destination slot**; the separate diagnostic
alias field is only for this exact isolated candidate. It is not a new
runtime support grant, and unsupported destinations remain escrowed.
The source-specific XP effect can now be distinguished without seven bag
engines; the resident TARDIS host still needs an authenticated origin
held-slot alias receipt, live selective battle hook, actual gameplay
verification, and joint checkpoint/cold-save readback. No change to the
existing shared host, native bag/PC writer, or gameplay save is made here.

### Reproduce locally

Use your own exact originals and an available mGBA libretro core:

```sh
python tools/xgba_held_xp_effect.py /path/to/mgba_libretro.so YOUR_GHOST.gba YOUR_RR.gba
XGBA_HELD_XP_CORE=/path/to/mgba_libretro.so XGBA_GHOST_GREY_DONOR=YOUR_GHOST.gba XGBA_RADICAL_RED_DONOR=YOUR_RR.gba python -m unittest discover -s tests -p test_xgba_held_xp_effect.py -v
```

No ROM, save, original text/image/audio payload or diagnostic candidate binary
is included in this source checkpoint. The private recipe validates donors
and builds only in process; source-only metadata and hashes are published
for reproducibility, not game contents.
