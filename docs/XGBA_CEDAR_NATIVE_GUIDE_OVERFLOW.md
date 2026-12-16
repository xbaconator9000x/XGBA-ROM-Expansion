# Creator demo checkpoint: resident Cedar guide, external layout
Experimental host-tested increment. The default still accepts only the original no-event map shape. The opt-in command adds the known Cedar guide fixture:

    python tools/xgba_porymap_auto_spill.py --source DISPOSABLE_PROJECT --cold-recovery --cedar-native-guide --output NEW_BUNDLE

This uses the existing guide validator (one static non-trainer with an ordinary native interaction script and an empty map-entry table). The script must be self-contained native game code; the prior external-gift-data glue is not added by this builder. Moving the guide in the saved Porymap project does not affect that split. The capacity measurement and spill planner externalise the block grid only. Native assembly retains the authored object metadata and script. Return/inbound warps must be explicit and reciprocal. Shared events/scripts, dynamic returns, seamless connections, coordinate/background events and active map-entry scripts are not supported.

Host regression verifies opt-in scope, grid-only stubbing, byte-identical authored event and script data, restoration after staging, and refusal of unsupported transitions. Existing pack ABI and automatic spill order are unchanged. This is not a native replay pass. A native build/replay of the combined creator route, item persistence and once-only flag through cold restart, and startup without a private seed remain open.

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
porting to a different game. Never run staging against a checkout with
unsaved edits or reuse an existing output directory. Concurrent builds
against the same source path are refused by the CLI.
