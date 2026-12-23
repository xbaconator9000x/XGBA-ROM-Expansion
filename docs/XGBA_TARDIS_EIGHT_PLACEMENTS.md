# XGBA eight TARDIS placements

These are the eight user-selected positions from the placement editor. Coordinates
are zero-based map tiles. Checking the immediately southern approach does not mean
a user can enter from every direction. All eight placements and approaches are
free of static collision and published event occupancy on their pinned maps.
Static path counts in the manifest start at the stated local anchors; they do
not verify spawn, native cutscenes or access at any specific point in the story.

## Radical Red diagnostic fixture

Run with the exact provided donor and exact previously approved muted orange
32×48 PNG. No copyrighted ROM, save or art is bundled.

```sh
python3 tools/xgba_tardis_radical_red_fixture.py ORIGINAL.gba APPROVED-ORANGE.png radical-red-private-fixture.gba
```

The tool verifies the SHA-256 of both inputs, reserves a verified erased ROM
span, copies each original Pallet event entry unchanged, adds a stationary
object, and uses the actual base graphics bank. The borrowed graphics ID 239
does not appear among discovered static map objects (437 maps decoded); this is
not a claim about dynamic script references across the entire game, so this
remains a local proof, not a release. The original ROM and saves are not written.
The eight-map manifest marks local source maps separately from the runtime
arrival gate.

mGBA proof: went through the player's house door into native Pallet Town,
walked round the east of the lab to (20,14), then pressed Up to face and A to
talk to the orange TARDIS at (20,13). The native text box displayed “The
orange phonebox hums.” The exact active native map header and player tile were
verified from the test state. Only local interaction was implemented; there is
no travel request, remote landing, return or persistence gate in this fixture.
