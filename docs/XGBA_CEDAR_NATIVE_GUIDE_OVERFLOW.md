# Creator demo checkpoint: resident Cedar guide, external layout
Experimental host-tested increment. The default still accepts only the original no-event map shape. The opt-in command adds the known Cedar guide fixture:

    python tools/xgba_porymap_auto_spill.py --source EMERALD_PROJECT --cold-recovery --cedar-native-guide --output NEW_BUNDLE

This uses the existing guide validator (one static non-trainer with an ordinary native interaction script and an empty map-entry table). The script must be self-contained native game code; the prior external-gift-data glue is not added by this builder. Moving the guide in the saved Porymap project does not affect that split. The capacity measurement and spill planner externalise the block grid only. Native assembly retains the authored object metadata and script. Return/inbound warps must be explicit and reciprocal. Shared events/scripts, dynamic returns, seamless connections, coordinate/background events and active map-entry scripts are not supported.

Host regression verifies opt-in scope, grid-only stubbing, preserved authoring files, and refusal of unsupported transitions. Existing pack ABI and automatic spill order are unchanged. The prior native replay proof and remaining limits are below.

## Build the supplied editable fixture

This example targets Linux with Python 3.10+, an Emerald-capable ARM toolchain,
make, and the upstream build dependencies (including libpng development
headers). Use a fresh clone of `rh-hideout/pokeemerald-expansion` at
`79dd436920845ebc145577649de624f65298c209`. The example creates no private
ROM inputs. Run the first command once on the disposable clone; its generated
room and galleries are normal Porymap data.

```sh
python tools/xgba_porymap_overflow_fixture.py EMERALD_PROJECT --native-guide
# Open EMERALD_PROJECT in stock Porymap, edit Cedar, save, then close the editor.
python tools/xgba_porymap_auto_spill.py --source EMERALD_PROJECT \
  --cedar-native-guide --cold-recovery --output FRESH_BUNDLE
```

Move the guide to another open elevation-3 tile and edit a shelf to distinguish
the saved layout. The script gives one Nest Ball, sets the demo flag only if the
bag accepts the item, and does not grant a duplicate. The demo reserves
`FLAG_UNUSED_0x91F` from the pinned base; choose a dedicated unused flag if
porting to a different game. Save your edits before building and choose a new output directory outside the
project. The builder copies saved files to a separate temporary Git checkout;
it never writes measuring stubs or patches into the editor project. It carries
tracked source and new non-ignored files under data, graphics and sound, not
ignored build products. If saved inputs change during the build, no bundle is
published. Killing the build can leave its temporary checkout but not altered
authoring files. Concurrent builders for the same source are refused.

## Combined native replay

On the pinned Emerald base, the generated fixture with the resident guide
linked at **33,554,172 bytes** (260 bytes spare). The same measuring plan
estimated 33,962,712 bytes all-resident. It spilled 30 grids; Cedar's 338 bytes
were read from pack offset 408,320 / logical address 33,962,752 and checked
against the live native map buffer.

With ordinary mGBA key input, the guide awarded one Nest Ball. After native
Save and a separate process selecting Continue, the same room loaded and the
guide refused a duplicate. The completed Flash generation contained one more
Nest Ball and the now-set quest flag. Missing and corrupted packs both routed
to the safe Littleroot warning and left the complete Flash image unchanged.

The source-only replay tools are in `evidence/cedar-creator-native/`. Apply
its witness patch only to a disposable replay checkout before building the
pinned mGBA harness. Pass the resulting binary as `--emulator` to `replay.py`,
with the auto-spill output as `--bundle` and the Emerald linker map as
`--linker-map`. Running with `save.keys` from a known compatible Littleroot
test save at (10,4) into `guide-save` yields a private replay save. Run
`continue.keys` from that save in three new capture directories named
`cold-valid`, `cold-missing`, and `cold-corrupt`. For the last two, override
`--data-file` with a nonexistent path and a copy with a byte flipped within
Cedar's manifest-defined range, respectively; keep the manifest untouched.
Run `assert_replays.py` with the parent of those capture directories and the
original test save. Replay captures contain saves and stay local.

This replay tests a generated Porymap-format project, not a freshly saved
GUI edit. It starts from a compatible existing test Flash save, not from
a clean New Game. Both points remain outside this combined check.


A completed bundle appears at the requested path only after every file is
written and checked. An ordinary validation or I/O failure cleans temporary
files and leaves the requested path free for retry. A killed process may leave
a hidden staging directory, not a published bundle. Use a private output
parent on a local filesystem; do not create or modify that destination from
another tool during publication. Concurrent XGBA publishers running as the same
user are refused, including builds from different projects.
