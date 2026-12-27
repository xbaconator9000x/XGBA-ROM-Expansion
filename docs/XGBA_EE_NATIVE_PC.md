# R80: native Emerald Expansion PC operation and canonical custody

The exact locally built, unmodified Emerald Expansion source checkout
`79dd436920845ebc145577649de624f65298c209` (ROM SHA-256 `3ffb4c29…`)
has 420 80-byte records and a 34,144-byte full storage payload, including
400 fusion bytes, which must be empty. The native Flash table is checked
against the exact reviewed binary and all 14 checksummed sector spans.
The party count is the byte at SaveBlock1+0x234 and the six records start
at +0x238. The ELF and ROM pointer literals identify live count/party at
02035be0/02035bf0 and dynamic SB1/PC pointers at 03005234/03005238.
A different executable, unknown hidden party record, occupied fusion
storage or duplicate identity is refused.

Actual native mGBA controller replay opened Oldale's PC, deposited the
same imported Radical Red Cyndaquil from the R77 ordinary Hoenn save,
then used ordinary Start/Save. A fresh native process Continued, saw
Cyndaquil in Box 1 slot 1, withdrew it through the actual native menu
and Saved again. A further independent fresh process Continued and
opened the party. Generations 2→3→4, exact full Cyndaquil and helper
cards restored, trainer identity and all unrelated native PC bytes
preserved. Cold observation does not modify cartridge Flash.
Genesis is an explicitly disposable diagnostic save: R77 has only one
available party member, so a fictional second Cyndaquil was added as
the untouched helper, and the existing native Continue warp enters
Oldale. No campaign save, live RAM, or cartridge was modified; no claim
of an actual catch or a continuous trip is made.

The ledger observes the exact canonical RR PID+OT in EE box slot 0 and
later returns that same canonical owner to party slot 1. The static RR
box record and EE box record are independently retained and checked
against the existing RR→EE Cyndaquil projection. This does not enable a
new native RR travel route, nor generalize unsupported mon IDs or the
R77 art-enabled executable. The exact stock Hoenn cartridge uses its
native Brendan, not the Hoenn Gold avatar variant.

For private replay, build `integration/mgba/xgba_tardis_avatar_probe.c`
with the repository's native mGBA headers/static core and linker dead
stripping (or replace the source of the existing first-trip target).
Then run `python tests/xgba_shared_pc_ee_replay.py PROBE EXACT_EE.gba
R77/ee-native.sav R77/rr-native.sav PRIVATE_NEW_DIR`. The two private
saves came from ordinary native menus in R77 and are not included here.
The adapter is opt-in; neither other world adapters nor campaign
coordinator behavior changed.
