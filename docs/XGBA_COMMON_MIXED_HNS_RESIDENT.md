# R74: four-world common resident pilot (New Bark)

The exact R73 resident proof now admits the reviewed H&S New Bark context
as a fourth campaign. The restricted new mode is `--shared-mixed-hns-resident`
with the R73 manifest plus exact H&S boarding cartridge/seed; final CLI
argument is the original empty-party H&S native New Bark seed. Neither the
three-world, pair, nor five-world pilot is loosened.

One actual process: Ghost Grey → Radical Red → stock FireRed → Heart & Soul → Radical Red.
The FireRed menu's Home: Johto goes **directly** to native New Bark, not by
RR or a reset/title screen. Existing context activates at black midpoint,
then Gold walks out from the orange box alongside D. The actual native H&S
party screen shows the original Cyndaquil Lv6 and 22/22 HP. Returning
directly to RR restores exact previous native RR Flash SHA e093c7f2… with
both original cards and no withheld record. Actual in-game Save advanced H&S Flash generation 2→3, one-time D intro
flag 0→1, base story remains 2, native position (23,12). Native card is
identical before/after, and the saved Flash has SHA 9fe42346210f3e65073b30455fb7ea40e2e405beeafd3c91997bed80cf4a07df. H&S prewarm validated
normal Flash and both live party mirrors, used native house entry/exit
for stale object-template refresh, and waited for actual D intro flag 1
with unchanged base story flag 2. This is a home *destination* proof, not
a new-game start in Johto or visible first-time intro.

Exact local authorized H&S cartridge can be rebuilt with the existing
`tools/xgba_tardis_recover_hns_walk.py` pipeline (correct H&S original and
**initial** private dictionary delta, not the tall delta, approved orange
art and approved D sprite sheet). ROM SHA
4eba64103cd7f700e800c6a972a12b7a2368daa76e09e8790d371124deb347e0.
Native pre-intro empty-party seed SHA
ed9c651aa19139495d3f629177f7f1077df2541bb539354f8db59c23fdc83;
prepare exact local projected save with
`python tools/xgba_tardis_mixed_hns.py normal-hns.sav reviewed-projected-rr.sav output.sav`.
Prepared native Flash SHA
cfec754a68c2c38226c2e3011cdf110ac02d47b2030e33ddd660bda6cf153b0b.
No extra species or assets embedded in this source.

The exact native RR Cyndaquil is installed in the empty H&S party:
original PID, OT, XP 186 Lv6, friendship, IVs/EVs, Tackle/Leer, HP and stock
Blaze preserved; H&S native Fire tera/ball and unknown met location
encode the local view while R73 canonical original provenance survives.
Ghost Rowlet stays explicitly in canonical custody while visiting FR or
H&S, because the H&S foreign species/ability projection is not reviewed.
No alias to another Pokémon or incorrect ability is made. The direct
FR↔H&S path retains the canonical pair parent state and custody hash.
No unsupported capture/PC/bag/party mutation or other destination is
authorized; exact view drift, unknown route, wrong generation or missing
custody fails closed. R73 original native story progression remains local.

Optional private tests: XGBA_PAIR_FIXTURES, XGBA_MIXED_FR_SEED,
XGBA_MIXED_HNS_SEED (original), XGBA_MIXED_HNS_RECEIPT. The controller
file is the exact user-input replay to reproduce the actual transition.
