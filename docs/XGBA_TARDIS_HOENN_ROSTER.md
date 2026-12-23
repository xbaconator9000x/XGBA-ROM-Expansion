# Native six-party and multi-box witness (H&S / Emerald Expansion)

This incremental witness is separate from the authenticated TARDIS route
and the earlier one-real-Cyndaquil Potion/TM acceptance. It builds an
explicitly fictional test roster from the native Cyndaquil record with
six unique party identities and three boxed test identities. All nine
are same-species Cyndaquil, not nine independently caught Pokémon.
The staged snapshots are representations of the same nine identities,
not additive ownership.

Both games use 100-byte party records and 80-byte box records for the
reviewed modern packed layout. The reviewed PC contains 14 boxes × 30
slots, split over native save sections 5–13. Records begin at storage
offset 4; box index 49 crosses the 3968-byte sector boundary. Local box
names, wallpapers, current box and other storage metadata are left
alone. Non-empty fusion storage, unknown metadata, bad checksums,
duplicate PID/OT identities, and a stale or mismatching pre-projection
roster refuse rather than overwrite. This supports a narrow reviewed
same-species move set, not arbitrary Pokémon, held items, forms, eggs or
status. The two pinned source headers agree for Cyndaquil 155, Tackle 33,
Leer 43, Ember 52 and Flamethrower 53.

Native acceptance:

* Both ordinary H&S (v2.0.6) and the exact tested EE TARDIS build cold
  Continue and display all six occupied Lv7 party slots.
* Start from an actual prior native Violet City Centre save and stage
  a fictional Lv8 six-party + three-box roster. In native H&S, physically
  approach the PC, choose Move Pokémon, move TESTG from Box 1 slot 1 to
  slot 2, and save through the native Start menu. Both native party
  records and all nine identities are preserved; only box slots 0 and
  1 differ in the saved roster, with the active save generation +1.
* Reconcile only that verified box-slot move onto EE's authenticated
  prior roster, preserve the true arrival/location and write checked
  Flash sectors. Fresh native H&S Continue and PC confirms slot 2.
* For the EE PC display alone, a **separate disposable diagnostic
  fixture** uses the reviewed engine's native Continue-game warp
  mechanism to the Oldale Centre. It is not the saved campaign
  location or evidence of walking to Oldale. Controller playback
  opens the PC, shows TESTG in slot 2, the last slot of Box 14, and
  the cross-sector record in Box 2. The canonical EE reconciliation
  snapshot is not modified by this diagnostic warp. Both cold PC
  witnesses leave their loaded Flash bytes unchanged.

No ROMs, native saves, test screens or proprietary graphics are
distributed by the repository. The source can reproduce the narrow
proof against private exact inputs:

```sh
python -m unittest discover -s tests -p test_xgba_tardis_hoenn_roster.py -v
python tools/xgba_tardis_hoenn_roster_transaction.py HNS_ORIGINAL.gba EE_TARDIS.gba mgba_libretro.so HNS_ACCEPTED.sav HNS_VIOLET_NATIVE.sav EE_ACCEPTED.sav NEW_OUTPUT_DIR
```

Expected acceptance marker:
`PASS_NATIVE_ROSTER_BOX_RECONCILIATION party=6 boxes=3 owned=9 hns_native_save=1 both_cold_pc=1 original_saves_unchanged=1`.

This is not yet a live TARDIS trip with a generalized ownership
ledger, cross-species conversion or Android release. No arbitrary
player-save conversion is exposed.
