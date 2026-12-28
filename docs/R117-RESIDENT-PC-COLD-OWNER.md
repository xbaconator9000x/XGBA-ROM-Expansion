# R117 — cold admission of the same paired native PC owner

The reviewed PC transaction previously assumed a live C session but the
only production opener was the separate visual-only manifest. This adds a
trusted desktop native entry point for the exact R105 Radical Red and R106
mixed Ghost Grey selector cartridges, backed by the recovered MultiOwner.

The host reads the one durable paired owner and passes both exact cartridge
buffers and its two complete native Flash mirrors to C (not paths or
exported save files). Native admission checks exact selector hashes,
geometry and bank checksums before any core starts. Both independent
cores mount volatile saves and run the previously reviewed native
Continue input sequences. If either does not reach the exact reviewed
PC-facing field, with its original complete Flash and zero token, the
whole mount is refused. This is an intentionally narrow cold admission,
not arbitrary saved-location recovery.

The active route comes from the durable owner, never a new player
identity. Both cores are frozen in RECOVERY_READY, including across
held-input frame batches. The trusted adapter compares both complete
snapshots against the durable mirrors, validates the exact native
field and every party/PC alias, then rechecks both native snapshots
under the owner lock before one-use acknowledgement. This pins the
active Flash hash and generation without rewriting the save or incrementing
the owner generation. Subsequent ordinary Saves can now be reconciled
even before the player ever chooses a new logical box. No legacy route
or visual manifest is enabled.

The desktop entry point is the opt-in `xgba_resident_pc` shared library.
`ResidentHandoff.open_recovered(library, owner)` returns an admitted
host or closes the partially opened session. `step_recovered(keys,
frames)` runs one native frame at a time, polling the event after
released input; it ends a batch on a successful PC/Save commit and
faults permanently on error. Keys stay locked until neutral input after
ack. `close_recovered()` releases the C session on its owning thread.

## Reproduction

```sh
PYTHONPATH=tools:tests python -B -m unittest test_xgba_resident_pc_frozen_plan test_xgba_resident_pc_multi_owner test_xgba_resident_pc_coordinator -v
cmake -S integration/mgba -B build/resident -DCMAKE_POSITION_INDEPENDENT_CODE=ON
cmake --build build/resident --target xgba_resident_pc xgba_resident_pc_handoff_native
build/resident/xgba_resident_pc_handoff_native --cold-admission-guard
```

36 affected tests pass, including newly compiled original C ABI fixture
cold admission, independent dormant alias/Flash errors, stale receipt,
ack failure, host frame and close guards. The real pinned mGBA desktop
shared library and native guard executable compile. The actual production
C admission rejects original inert and malformed cartridges before
allocation or core startup. The exact two donor selector cartridges
are not available for a positive native cold boot in this environment.
No successful donor dual-core Continue, actual new gameplay Save or
TARDIS handoff is claimed. The exact positive native gate and native
route/bag adapter still require acceptance; Android remains unchanged.
