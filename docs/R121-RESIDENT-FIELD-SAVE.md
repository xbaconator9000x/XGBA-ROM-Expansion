# R121 — ordinary field Save in paired portal mode

This explicitly scoped extension makes the R120 paired native owner recognize
an ordinary changed Save outside the fixed PC-facing field. The PC selector
itself still requires the exact original reviewed coordinates and LCD; its
page read/write gate is unchanged. The portal route and cold admission retain
their reviewed Pallet/boarding restrictions, not arbitrary warp entry.

The C coordinator observes a changed native Flash only from an eligible
released-input field frame, with the original exact selector ROM, reviewed
native callbacks, no selector token and no boarded phonebox. A complete
newer checksum-verified bank must agree with the live field position/map.
The existing independent joint guard additionally checks the entire party,
PC and bag alias mirrors, disjoint memory spans, and regional Flash layout
against that **same** snapshot. No write is authorized. Partial bank or
unsettled mirrors are tolerated while Flash changes, but a stuck mismatch
with 120 eligible stable frames refuses instead of silently publishing.
Four stable eligible frames remain the minimum. The PC-only owner retains
its original fixed-field behavior.

The trusted Python Save path is explicitly opt-in for the paired portal
owner. It compares the real native saved coordinates and callbacks, exact
ROM identity, whole bag aliases and party/PC mirrors; the existing
single-owner CAS commits the observed native Flash once and only then
acknowledges the original C event. The native ack rechecks the exact frozen
snapshot and new generation. Neither the active nor inactive core is
mutated by this Save handoff.

Verification: the actual pinned patched mGBA desktop library and executable
compiled. Two original inert mCores per profile exercised the production
top-level Save observer and actual one-use native Save acknowledgement at
a non-PC mock location (RR and Ghost). Wrong live position, token, boarded
state, pocket mirror drift, stale event, replay and 120-frame refusal were
tested. Whole active and dormant serialized states and native Flash stayed
unchanged during freeze/ack. The Python fixture exercised actual regional
item codecs, canonical party/PC ownership, dormant preservation, reusable
TM escrow, stale and invalid map rejection. 59 affected tests passed;
the final bounded settle adjustment's new three tests were rerun and passed.

Scope: these are original fictional native-layout input fixtures and actual
mGBA code, not an observed commercial-game Save menu, actual TARDIS round
trip, general map admission, new arbitrary Pokémon/held-item support or
Android release. The exact paired donor builds are still required for native
gameplay acceptance. No protected ROMs, music, saves or art distributed.

Reproduce (after preparing the pinned patched mGBA checkout):

```sh
cmake -S integration/mgba -B build/resident -DCMAKE_POSITION_INDEPENDENT_CODE=ON
cmake --build build/resident --target xgba_resident_pc xgba_resident_pc_handoff_native
PYTHONPATH=tools:tests XGBA_FIELD_SAVE_NATIVE="$PWD/build/resident/xgba_resident_pc_handoff_native" \
  python -m unittest test_xgba_resident_pc_field_save.FieldSave \
  test_xgba_resident_pc_frozen_plan test_xgba_resident_pc_host \
  test_xgba_resident_pc_bag_owner test_xgba_resident_pc_joint_guard test_xgba_resident_pc_portal
```
