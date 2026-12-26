# R73: exact three-world common resident diagnostic

The same C coordinator, via `--shared-mixed-resident`, now admits the exact
Ghost Grey/Radical Red pair plus a separately reviewed stock FireRed 1.0
context. A prospective FR projection is validated before startup. Existing
five-world and pair entry modes remain unchanged. Only GG↔RR↔FR is admitted.

**Not a general cross-ROM cartridge.** Stock FR lacks Scrappy. It cannot run
Ghost Rowlet with its correct ability; the exact Rowlet record remains in
explicit non-playable canonical custody while FR is active. RR Cyndaquil is
the only compatible native card in this scoped pilot. Its canonical record
stays in the paired ledger, while a reviewed stock Blaze/Tackle/Leer view
with the original PID/OT is installed in native FR. Catch labels are
localized in this representation, not overwritten in canonical ownership.
Returning restores the native RR Flash including Ghost Rowlet; no replacement
ability is invented. Mutation of the FR party, arbitrary new records, common
bags/PC, additional routes, and in-world custody warning are not implemented.

The private local builder requires the owner's exact FireRed 1.0 binary,
H&S donor, orange authored PNG, ARM toolchain; the separate seed preparation
requires exact existing R51 and R68 normal saves. No ROM, save or asset is
shipped here. Use `python tools/xgba_tardis_mixed_fr.py build ...` or
`prepare ...` for usage. All outputs are exact-hash gated in C. Native
prewarm brings hidden contexts to boarded, live field state before the
session's first travel; no game boot/reset/title or input injection occurs
at the visible warp midpoint. Native Flash and live aliases checked against
the existing common transaction preflight.

Actual receipt: one common host process, GG→RR→FR→RR via native A/D-pad controls,
three native fade/exit transitions, actual FR party LCD with Lv6 Cyndaquil
22/22 and H&S player sprite in Pallet; RR Flash is identical before and after
FR visit (SHA e093c7f2e7f57412114ab69db72ad1cdc34364b109db28091367a170b4c415a3).
FR Flash SHA ff77697b6afb8b26479b70c572e4cc0f3bde542c2e7a0285f01d5d67e043ff69.
No FR inventory/party modifications asserted; this proves topology and
explicit custody/restore, not universal sidecar gameplay. Synthetic tests
also cover subsequent RR→GG and stale generations/altered custody/dormant
bytes. Existing R72 tests remain intact.

Private controller: `tests/xgba_tardis_mixed_resident_controller.txt`.
Private optional test env: XGBA_PAIR_FIXTURES, XGBA_MIXED_FR_SEED (original
FR normal Flash), XGBA_MIXED_RECEIPT (native controller output directory).
