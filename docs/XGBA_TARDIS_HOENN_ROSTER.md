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

## Three real starter records and provenance correction

The expanded narrow semantic profile covers real Johto native starter
records, not just test clones: Cyndaquil, Chikorita and Totodile. The
additional donors were acquired through the **actual original H&S Elm
starter selection**, declined nickname, and native Start Save from
separate copies of the exact pre-choice fictional trainer save. The
three records are staged together explicitly; they were not obtained
in a single playthrough. Both pinned source definitions agree on all
three species IDs, base stats, types, normal ability slots, growth
rates and the reviewed move names/IDs. The two new actual donor moves
are Chikorita Tackle/Growl and Totodile Scratch/Leer.

A real native summary revealed another cross-game ID collision: H&S
met location 63 is New Bark Town, but EE location 63 is Meteor Falls.
Identical raw bytes do **not** preserve the interpretation. The prior
single-Cyndaquil TM proof did not check that summary field. The revised
roster adapter keeps the exact original New Bark provenance in the
canonical H&S record, uses EE's explicit MAPSEC_NONE 209 (native
“met somewhere”) while visiting Hoenn, and restores the exact original
location on the reverse projection. Unknown or mutated location and/or
unmatched identities refuse. It does not claim that native EE has the
missing Johto map name; that would require a deliberate summary UI
extension. All the updated nine-member PC checks are repeated with
the semantic projection instead of raw location IDs.

```sh
python tools/xgba_tardis_hoenn_mixed_transaction.py HNS_ORIGINAL.gba EE_TARDIS.gba mgba_libretro.so HNS_ACCEPTED.sav EE_ACCEPTED.sav CHIKORITA_NATIVE_DONOR.sav TOTODILE_NATIVE_DONOR.sav NEW_OUTPUT_DIR
```

Actual cold Continue displays all three starters with the original
level/HP/identity; native Chikorita and Totodile move summaries match
the reviewed records. Chikorita's native H&S summary says New Bark
Town; native EE now truthfully shows met somewhere instead of Meteor
Falls. Reverse restoration reconstructs the exact original records.
This remains an independent roster projection proof: the full
multi-species physical TARDIS transaction is not yet joined.
