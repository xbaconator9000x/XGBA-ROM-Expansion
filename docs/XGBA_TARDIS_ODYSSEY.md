# Odyssey native Talrega test

Source-only private development checkpoint. No ROM, save, private savestate or
approved artwork is enclosed. Based on the existing exact-donor XGBA Radical
Red fixture and return lane. At native Talrega (3:7), the orange phonebox is at
(14,14), approached from (14,15). The placement builder retains all 20 original
map object entries, plus the original warp, coord, map and sign script data.

The true object pointer table is 0x1226280 (lookup literal at 0x5F2F4 in this
donor); the generic ROM scanner starts eight entries late. Registered local
event ID 21 borrows static-unused graphic ID 106 and inserts an otherwise-unused
native palette tag 0x117B with explicit native terminator 0x11FF. The hardware
base OAM is 64×64 square 4bpp, not merely a 64×64 software dimension; the pinned
default 32×32 subsprite table is deliberately not inherited. Static-unused does
not establish that out-of-scope narrative scripts cannot use the same graphic ID.

Build in order:
1. `python tools/xgba_tardis_odyssey_fixture.py ORIGINAL.gba APPROVED-MUTED-ORANGE.png LOCAL.gba`
2. `python tools/xgba_tardis_odyssey_return.py LOCAL.gba LOCAL-RETURN.gba ARM_TOOLCHAIN_BIN_DIR`
3. For this proof **only**, `python tools/xgba_tardis_odyssey_diagnostic_door.py LOCAL-RETURN.gba DIAGNOSTIC.gba`

The first two builds leave the original story path alone. The diagnostic third
build changes only the three triplets that point from the opening house exit to
a stock Talrega door. It intentionally bypasses normal campaign progression
and must not be enabled as a real player's destination. No flash-sector
contents or story flags were inserted or modified to arrange the test; the
probe takes a private early-game state recorded from real inputs, opens the
diagnostic door with the controller, then approaches and interacts with the
phonebox with normal controller inputs. The private opening state and private
Heart & Soul Flash witness are SHA-pinned in the probe and not redistributed.

Compile the probe analogously to the Radical Red probe, against the same
patched mGBA static library and XGBA device interface (including sibling
`xgba_tardis_first_trip.c` from the base source). The starting private Odyssey
state is still in map 5:1 at tile (5,12). No flash is mounted in Odyssey.

This does not establish a save-backed or ordinary story arrival in Talrega,
cold resume from Odyssey Flash, shared party/items, cross-travel from every
world, or a finished seven-campaign build. The test gate must not be interpreted
as unlock approval for production travel.
