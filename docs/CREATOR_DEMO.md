# Creator demo: stock Porymap to native Emerald

This is the release target, not an installation guide for a released product. Author in **one normal Porymap project**. A separate disposable build checkout is staging, not a second editor project. Do not edit the sidecar by hand.

## Existing proofs

| Checkpoint | What was demonstrated | Boundary |
| --- | --- | --- |
| Stock Porymap | Porymap 6.3.1 saved a four-metatile shelf edit in Cedar Room; the live mGBA buffer matched the authored external grid. | Single-room source fixture. |
| NPC placement and gift | Porymap's Events UI moved the Cedar guide, and the native build played the external dialogue from the new position. | Native NPC metadata was resident; this was not the automatic overflow build. |
| Automatic overflow | The two-room fixture linked within 32 MiB (252 bytes spare), with 31 grids external. Cedar and Wattle loaded from independent provider entries. | Gallery layouts are generated test data. No arbitrary scripts, graphics, or outdoor connections spill. |
| Failure and persistence | The missing Wattle entry refused travel while Cedar stayed healthy. A separate native run checked cold Continue from Cedar with the pack present and safe recovery with the pack missing. | Does not prove the whole creator workflow or cross-game save compatibility. |

## Release acceptance

1. From a clean checkout, build the pinned patched mGBA and initialise the supported Emerald source project using only documented steps. Require no distributed ROM or private save.
2. Edit a tile and the one-time item guide in stock Porymap. Save the project. Build and let the linker choose overflow from real linked size; no manual spill list.
3. Enter the route in patched mGBA and verify the actual edited tile and guide. Collect the item and confirm the result after in-game Save and a new emulator process selecting Continue. A second interaction must not award it twice.
4. Repeat with a missing and a corrupted pack. No unsafe doorway entry or save overwrite. Record the exact build revisions and capture gameplay.

### Minimum provider contract to stabilise

Keep the emulator transport independent of Pokémon: version negotiation, ROM/pack binding, resource ID, bounded range/length, integrity result, and explicit failure. Spell out physical offsets versus logical resource addresses; they are not interchangeable. The current fixed-size page limit is 16 KiB. Game adapters own the meaning of map, NPC or script bytes, save flags and recovery position. Exact wire fields and compatibility rules must be documented from the shipped implementation before calling this a public ABI.

CI should check the creator build, native replay and save recovery. Before retiring legacy workflows, identify required status checks and any reusable workflow or artifact consumers.
