# RHH Emerald: opt-in native guest Flash probe

This is the game-side component for the Flash cold-continuation milestone, not
the complete acceptance. It is opt-in, Emerald-only, and requires the existing
three-battle native fixture. It does not change ordinary builds, the trainer
fixture without this option, the queue, or the published proof schema.

Build with the normal pinned RHH toolchain and the `expansion/1.17.2` checkout:

```sh
python3 tools/xgba_expansion_source_adapter.py --source upstream --target emerald \
  --require-tag expansion/1.17.2 --build --trainer-battle --flash-probe
python3 -m unittest discover -s tests -p 'test_xgba_expansion_flash_probe.py'
```

On boot after original Flash detection and heap initialization, the probe calls
`Save_ResetSaveCounters`, selects save pointers with the original
`GetSaveBlocksPointersBaseOffset`, then calls `LoadGameSave(SAVE_NORMAL)`.
Only an empty Flash result requests the test fixture's original new-game
callback. A valid result calls `CB2_ContinueSavedGame`; corrupt or unavailable
Flash is not automatically overwritten.

On an empty-file run, a physical SELECT event requests `TrySavingData` only
after three real battle exits, the retained-map check and two allocator
recoveries have completed, the field controls are unlocked, and the party is
nonempty. The opt-in probe handles this one input before the ordinary
registered-item shortcut. On a successful load, the probe observes the restored playable field
once and does not restart the scripted trainer battle. It does not write party,
coordinates or flags.

`gXgbaExpansionFlashProof` is a separate 64-byte EWRAM witness, with magic
`0x58464C31`. Its 16 32-bit fields are ordered in the guest source: state,
original load/write results, request count and save type, original layout and
map coordinates, count and fingerprint of party identity/species/levels, the
original starter and contest Poké Ball visibility flags, and the post-battle / continued-field witnesses. The
coordinates are signed; the fingerprint is observational, not whole-save
integrity. A status marker alone is not proof of persistence.

## Local native verification

The pinned Emerald build linked, and a private driver using the pinned mGBA
core exercised the existing three real battles and eight map transitions.
After the retained-map and allocator checks, physical SELECT invoked the
original game Flash writer exactly once. The completed save was 128 KiB.

A **separate** mGBA process loaded that same private Flash through the original
game and resumed the controllable field. The eight observed state words matched
the write (layout 10, map 0:9, position 11,1, one party member, matching party
fingerprint, and matching original field flags). Provider counts after cold
start were 3 successful reads and 0 failures. The save hash was unchanged and
the guest did not request a new write. A third process loaded a separate copy
with the sector data checksums invalidated, preserving signatures. Original
Emerald reported corrupt and left that copy and the valid save unchanged.

Remaining milestone work: add a repeatable host acceptance path to the shared
runner for fresh processes and explicit per-resource evidence after continue,
then reproduce both provider modes and extend to FireRed and LeafGreen. The
manual Emerald result does not update the shared CI gate or establish any
physical hardware result. No game or save data is published.
