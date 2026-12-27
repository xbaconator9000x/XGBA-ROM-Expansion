# R90: one player trainer identity with native obedience

Base dd311ada57820c0978fd464137115490fe99ba6a. No cartridge, raw save,
original code section, or user campaign data is distributed in this change.

The trainer contract seals the initial Johto player identity (entire 32-bit
TID/SID, native name, gender) once. First visits can copy those fields to an
exact reviewed *empty* native seed before prewarming it, and only those bytes
and active section-0 checksum may change. No starter, PC record, story/badge
flag, bag/key, encryption key, or progression field is rewritten.
The exact Ghost Grey empty seeds are reviewed; Radical Red first-visit blank
seed and other titles require their own review before onboarding. Already
progressed different-player saves are explicitly refused, not relabelled.

Opt-in joint ledger v2 stores the canonical player identity alongside the
existing PC and bag ledger. At both frozen native endpoints it compares the
native SaveBlock2 pointer and identity fields to the saved identity, requires
both worlds to match the sealed player, verifies every projected card's
original OT is immutable (including across revisions and boxed views), and
checks the resulting Flash still has the same player. Neither the new guard
nor the prior party/bag implementation transfers badge flags. V1 remains
for existing independent-trainer diagnostic fixtures; a caller with an
expected V2 trainer cannot decode a downgraded or different ledger. The
exact current R89 bootstrap is still V1 (intentionally independent trainer
fixtures) and is not magically a same-player campaign. Full all-world
onboarding and production enabling V2 await accepted same-player first
visits and broader roster adapters.

## Exact native evidence

The prior genuine R83 uninterrupted Johto -> Kanto -> Ghost Grey -> Johto
native saves were re-read for the **new trainer identity question**, without
replaying the battles or journey. All seven captured save stages have the
same complete player ID 0x661ec062, native name and gender. Kanto's original
Bulbasaur, Ghost Grey's original Rowlet and Johto's original Cyndaquil all
have that same exact OT identity, including after normal Save and native
wild battle. (R83 identity projection already worked for its bounded route.)

In contrast the independent R73/R76 native RR/GG diagnostic saves have
different original player IDs 0xce83b5ae and 0xa78a9d16. The original
Quilava and Rowlet keep their individual OTs throughout; each native game
considers its own one owned and the other one traded. This is correct for
those *independent fixtures*, not the desired production campaign.
Actual archived cold EWRAM confirms native SB2 fields byte-for-byte against
each native saved identity (RR 0x02024588, GG 0x020245d8). V2 refuses this
mismatched pair before staging any write.

Exact Ghost original empty seed 0eb8e50081a6b04b3ce2ca5d2b404dc51c259b8f2106a5f0c83e58fc5aec5a5f
is the exact pinned native seed. Using the actual R83 native Johto player, the new
identity-only Ghost seed SHA is
a7a966eac5c10f078bba01c0b776855c50ab567e9502c876d9b5f6c437741c6f.
Only allowed identity and checksum bytes changed; empty PC, party, both
native save banks and all regional progress retained. No actual campaign
modified. This file is local private test input and not distributed.
A fresh actual native Ghost Grey cold Continue of this new seed reached
Pallet (25,14), callbacks 08056535/080565b5, zero native party members;
SB2 0x020245a4 has all 14 expected player bytes and entire Flash is unchanged.

## Actual native ARM ownership and obedience diagnostic

Both exact original donors (Ghost 2acb9cfc... and RR 679d112c...) contain the
same reviewed machine code at IsTradedMon 0x0804425c -> IsOtherTrainer
0x08044288. It compares all four player ID bytes and native OT name.
The native battle obedience function at 0x0801d438 calls that same predicate
at 0x0801d47c and branches into original badge/level rules only for another
trainer. Code spans pinned by SHA in the adapter. No code patches.

The new C probe directly runs original native Thumb instructions in an
isolated mGBA core with the genuine original Lv16 Quilava native party card
for each world. It sets only disposable battle memory and a deterministic
RNG seed (not a saved game), and observes the actual native battle branch,
stopping before any disobedience side effect. Six cases passed in **each**
exact ROM:

| Candidate | IsOtherTrainer | Actual disobedience branch |
|---|---:|---:|
| Own same full ID/name, Lv16, no badges | 0 | 0 |
| Different genuine original OT, Lv16, no badges | 1 | 1 |
| Traded under local level ceiling (Lv5) | 1 | 0 |
| Traded with synthetic local final-badge fixture | 1 | 0 |
| Same visible TID, different SID, Lv16 | 1 | 1 |
| Same full number, different name, Lv16 | 1 | 1 |

This is a controlled native decision diagnostic, not a new played native
battle or blanket claim that all modern hack level cap systems are disabled.
The diagnostic explicitly verifies that the native player fields, full
party card and mock local badge bit have not changed. The production
adapter never sets any badge or modifies a Pokémon's OT.

Seven focused tests pass with the exact private owner source/receipt inputs,
including the actual 12 native machine-code cases. To reproduce:
build `xgba-trainer-identity-native-probe` and `xgba-trainer-first-visit-cold-probe` in the existing mGBA integration;
set XGBA_R90_INPUT to the private receipt directory, XGBA_R90_HNS to the
owner's exact Johto donor, XGBA_R90_PROBE to the native ownership executable and XGBA_R90_COLD_PROBE to the native cold executable; run
`python -m unittest discover -s tests -p test_xgba_trainer_identity.py -v`.
Without the private fixtures the two portable tests still run.
