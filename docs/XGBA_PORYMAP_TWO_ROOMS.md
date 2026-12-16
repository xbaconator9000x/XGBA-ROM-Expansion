# Two independent authored rooms, one measured automatic overflow build

Use the v9 dependencies. Run tools/xgba_porymap_second_room_fixture.py on a
fresh copy of the pinned pokeemerald-expansion source. The normal Porymap
JSON, map files and reciprocal warps describe Cedar and Wattle; no manual
spill list. The fixture uses the lab and May's house doors as visible
entrances. It is a disposable test, not a modification to upstream maps.
Build with xgba_porymap_auto_spill.py using --cold-recovery as in v9.

At 33,554,180 linked bytes the build fits by 252 bytes. An all-resident
build's measured estimate was 33,963,048. Thirty-one distinct grids spill;
only Cedar and Wattle are authored linked rooms in this test. Natural source
map IDs are 1:5 and 1:6. Their 338- and 330-byte metatile/collision grids
have distinct SHA-256s. The physical compact pack indexes them independently.
Both had the same live EWRAM buffer address after reload. This is a
sequential residency result, not measured whole-engine RAM use.

Build the same patched native mGBA using xgba-two-room-replay.patch instead
of the v9 replay witness. This fixture-only observer selects the two known
map slots; the runtime builder and game still select spill candidates by
ordinary authoring data plus actual linked capacity. Run
porymap-two-room-replay.py from the private Littleroot native seed at (10,4)
with the bundled two-route-good.keys. Then use two-route-omitted.keys with
--omit-wattle. It creates a provider that lacks only Wattle's index entry:
same ROM, same sidecar bytes, same grid digest witnesses. No binary artifacts
are included. Use verify-two-room.py with the evidence run folder containing
bundle, good and omitted.

The health run walked Cedar → Littleroot → Wattle → Littleroot → Cedar.
The omission run visited Cedar, saw Wattle reject north with the player
staying (14,9), and re-entered Cedar. The v9 Continue logic is still enabled;
a prior native regression against this same authored fixture loaded Cedar
correctly with its intact pack and stayed locked at Littleroot when the
entire pack was missing, with Flash unchanged.

Still restricted to supported indoor grids, resident metadata and stock
tilesets. No arbitrary scripts, outdoor connections, other engines, or
multiple rooms simultaneously occupying guest memory are claimed.
