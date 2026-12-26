# R73: Radical Red 4.1 native extended bag custody

This exact donor-specific saved-checkpoint adapter joins the existing
RegionalLedger partition/project/depart pathway, alongside the R72 Ghost Grey
adapter. It does not alter the common resident host or install live RAM writes.
No game data or original assets are distributed.

The original owner-provided 32 MiB Radical Red 4.1 SHA
`679d112cdfe699c2793d82c7e7999ac9dfca9e222ad5a85d4f8f1e457cd0283f`
contains a native expanded section descriptor at 0x1148bf0 and actual item
pocket descriptor at 0x1147e08. Exact verified layout, distinct from Ghost Grey:

| Pocket | Native EWRAM | Slots |
|---|---:|---:|
| Items | 0x0203bb20 | 450 |
| Keys | 0x0203c228 | 75 |
| Balls | 0x0203c354 | 50 |
| Machines | 0x0203c41c | 128 |
| Berries | 0x0203c61c | 75 |

The resident native save handler at 0x090b8cb4 computes native ordinary section
CRC before copying the three extension tails: section0 (0xf24:0xff0,
204 bytes), section4 (0xd98:0xff0, 600 bytes), section13 (0x450:0xff0,
2976 bytes). Then it writes 4080 bytes each in fixed native sectors30/31
with zeroed footer. Total 0x2ea4 bytes starting at native EWRAM 0x0203b174.
This matches Unbound's independently documented extension mapping but is
verified against the RR executable, actual RAM, ordinary Save, and fresh cold
Continue; RR uses its existing section CRC and 0x08012025 signature, not
Unbound's different signature. Quantities in this extended array are ordinary
unencrypted halfwords, not FireRed's encrypted native slots. No core CRC is
rewritten when changing extension-only rows. Whole Flash digest freshness
covers both banks and unauthenticated extension/fixed sectors.

The five reviewed shared identities are Master, Ultra, Great, Poké Ball and
Potion. Native item record hashes, exact native capture/medicine handler spans,
literal names and effect descriptions establish identities; raw equal IDs
alone do not. Native Potion restores HP by 20; ordinary destination medicine
mechanics apply. All other items, including every TM/HM, are regional local
until their exact semantics and consumption policy are reviewed. Local machine
and berry context requires native TM Case/Berry Pouch respectively. No new
container is generated. Shared quantity projection is conservatively capped
at 99; native local rows validated up to 999. A regional local row cannot be
overwritten or moved; a would-be hole before a local item is refused.
Malformed slots, duplicate IDs, wrong pockets, stale full Flash or native
generation, custody mismatch, unexpected footer and newer incomplete bank fail
closed. Only explicitly changed reviewed row bytes may differ.

### Actual native verification

A valid previously native-saved generation4 checkpoint (R72)
SHA `e093c7f2e7f57412114ab69db72ad1cdc34364b109db28091367a170b4c415a3`
had a genuinely empty extension bag. A projected checkpoint
SHA `e2bc5c4aa41a7a25eb49c5ab9c2ba691143cba561e2ba247a874c5207fbde51b`
was loaded in the **original unmodified Radical Red** donor in the pinned
mGBA volatile `xgba-ghost-foreign-summary` probe. Native ordinary Bag
screen displayed Potion×2, Great Ball×7, Poké Ball×2. All five native EWRAM
arrays matched projection. Ordinary native Toss, quantity1 and confirmation
reduced Potion×2 to ×1 and Great Ball×7 to ×6. Native Save completed using
actual menu and ordinary native overwrite (wait until Flash write completes;
a deliberately captured incomplete save was correctly refused). New actual
generation5 SHA `b2dc9c57fa92251e1f585c51ccbc6930ad19abecac5ea6b82b84bdbb8083ab81`.
A fresh process cold Continue displayed Potion×1, Great Ball×6, Poké Ball×2.
Full Flash unchanged during cold inspection, and all **778 slots** across
five exact native RAM arrays matched authenticated native Flash. Screenshots
inspected individually; the original unmodified diagnostic uses RR's
own player sprite, not the separate H&S avatar runtime.

### Two-world ledger check

Uses the previous R72 actual Ghost Grey normal Save, containing Great×7,
Poké×2 after actual Toss, and local Rare Candy key68×1. Regional departure
merges already escrowed Potion×2 and Thunderbolt TM×1 and projects the exact
same RR checkpoint verified in the native menu. Native RR ordinary Save
has Potion×1, Great×6, Poké×2. Regional return applies the changed ball counts
to the actual Ghost native save; Potion×1 and Thunderbolt TM×1 remain escrow
in Ghost, Rare Candy stays at exact regional native bytes. This is an exact
two-world *checkpoint ledger test* using actual gameplay saves, not an
uninterrupted trip or native return scene. Local TM and other local item rows
are verified with explicit synthetic pockets using original donor metadata,
not actual TM acquisition/use. No H&S avatar, general all-game bag UI, Android,
universal held-item mechanics or native TM sharing claim.

Replay scripts run in new private directories with the original exact donor
and projected save. The source files ship no game assets or savestates.
Fixture paths: `XGBA_RADICAL_RED_DONOR`, `XGBA_RR_BAG_SEED`,
`XGBA_RR_BAG_NATIVE_AFTER`, `XGBA_RR_BAG_COLD_RAM`,
`XGBA_GHOST_GREY_DONOR`, `XGBA_GHOST_BAG_NATIVE_AFTER`.
Run `PYTHONPATH=tools python -m unittest discover -s tests -p 'test_xgba_tardis_rr_bag.py' -v`.
Seven new tests, five Ghost tests, five regional checks and six existing
machine-bag checks passed; one optional source-profile regeneration skipped.
