# Native selected TARDIS locations

Wade’s zero-based source-map coordinates:

* New Bark Town (Heart & Soul): **(23,11)**; player door approach (23,12); Professor stands (24,12).
* Littleroot Town (Emerald Expansion): **(2,16)**; south approach (2,17).
* Pallet Town (FireRed): **(20,13)**; south approach (20,14).

The source installers use these coordinates and reject blocked/occupied positions. No map metatiles, art, palette, native route menu options, or shared avatar/party logic were changed. H&S Professor now walks right twice, faces the player, and remains at (24,12); player walks from the house-side approach to (23,12) and faces north. The one-time intro and cold reopen are tested below.

For local exact existing builds, `tools/xgba_tardis_selected_positions.py` supplies an authenticated binary delta using existing native map object template coordinates and existing H&S movement script labels. It does not ship ROMs or artwork. This also avoids rebuilding entire GBA projects for a location change. Only the exact reviewed H&S Professor version and muted EE/FR direct menu binaries are accepted; source-installer rebuilds are not expected to have these exact hashes. The full source installers have been edited and their new placement cells checked against the real source map data; a clean rebuild of all three is not claimed.

Native binary outputs SHA-256:
* H&S `d200cc8f9bb25b9872a8af789d913673a6b909178a8ab2c8bd770d961731514c`
* EE `4353e1a9795d4dd871386ae6131c11178232d1a45da9569865c0cbc4a7bd2e39`
* FR `48c1875729bc41f70581ea609e3dacd97822c6a077867e740777d79605f9357c`

Four Python tests pass with the exact local source and ROM paths. Target coordinates and south approach are passable in the native map data and conflict with no original object/warp/coord/background event. Actual native movement below is stronger than the static map check.

## mGBA proof

H&S: native cold Continue from pre-intro original Flash, enter/exit house, Professor native event with change to final location, game-native Save via menu. New Flash generation 3, intro flag=1, unchanged story variable=2, player position (23,12), party count unchanged (0). Fresh separate Continue from that Flash: walk back into house, exit; no repeat of intro, Flash unchanged. Separate cold Continue and press A from saved player approach, step through messages, exact six-route menu opens. `tools/xgba_tardis_selected_professor_native.py` is the reproducible native witness (local files only).

EE and FR: old arrival Flash caches old object templates. A real map transition (enter house, leave house) refreshes them. A stale saved template produced an incorrect placeholder when attempting to walk the new map immediately from a pre-migration Flash; after the real exit/reentry the updated phonebox consistently renders and interacts. **Earlier saves need an actual map transition once after updating.** This is not a seamless migration of already-saved object templates; production arrival integration should perform a native map reload or equivalent reviewed save-cache normalization. Fresh games use the new template normally, and the existing native trip probes already perform the house transition.

The native harness `integration/mgba/xgba_tardis_positions_probe.c` builds in the same local mGBA environment as the existing direct probe; run with ROM, copied Flash, output directory, exact ROM SHA, mode (`fr` or `ee`), then key/frame pairs. It authenticates one expected native guest MMIO request, not a full destination journey.

FR D-pad route from reviewed Pallet arrival: `64,17 0,180 128,17 0,180 16,64 0,12 128,96 0,12 16,160 0,12 64,1 0,15 1,1 0,120 1,1 0,120 1,1 0,120 1,1 0,120 1,1 0,120`.

EE D-pad route from reviewed Littleroot arrival: `64,17 0,180 128,17 0,180 32,64 0,15 128,112 0,15 128,16 0,15 16,16 0,15 64,1 0,15 1,1 0,120 1,1 0,120 1,1 0,120 1,1 0,120 1,1 0,120`.

All three locations: actual native phonebox visible at selected spot, actual walk to unobstructed door approach, actual A interaction, native route menu. No altered screenshots or overlay art used. Full end-to-end cross-game transfer (including avatar/roster) remains separate.

The final revised EE selection (2,16) supersedes the earlier tested (2,2). Actual mGBA D-pad walk around the south face and authenticated destination request were replayed after the revision; raw native Flash remains unchanged.
