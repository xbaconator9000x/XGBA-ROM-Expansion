# RHH Emerald: opt-in native guest Flash probe

The native Flash check is opt-in, Emerald-only, and requires the existing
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

## Repeatable host acceptance

With the pinned mGBA source checkout and the already built Flash-enabled
Emerald fixture:

```sh
python3 tools/xgba_expansion_native_acceptance.py --source upstream \
  --mgba upstream-mgba --target emerald --trainer-battle --flash-probe \
  --output flash-proof
python3 -m unittest discover -s tests -p 'test_xgba_expansion_flash_acceptance.py'
```

The native runner opens three independent emulator processes in each provider
mode: real game write after the three battles, cold Continue without changing
Flash, and corrupt-save refusal on a distinct copy. It compares layout, map,
coordinates, party fingerprint, and field flags; provider-enabled cold boot
must reacquire both map and primary tileset pages and report their resource
IDs. Disabled mode must not read from the host provider. The save file is
private and is removed on both success and failure. A positive acceptance
report is only emitted after all phases complete, not after a source-level
unit test or the map smoke workflow. This path does not establish FireRed,
LeafGreen or hardware acceptance.
