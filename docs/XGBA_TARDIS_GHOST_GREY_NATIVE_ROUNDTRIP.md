# Native Heart & Soul / Ghost Grey round trip

Ghost Grey 1.0.5 is pinned by SHA-256 to the exact local donor. The fixture adds
the selected orange phonebox at Pallet Town group 3/map 0, tile (25,13).
Its native standing approach is (25,14). No stock actor graphics slot is
borrowed: the installer copies all 152 graphics pointers, appends graphics
ID 152, extends the single validated bound, and copies all 18 existing
object palettes to an extended table with tag 0x111c. It also copies all
original event references and adds one stationary object. No shared inventory,
party, flags, native save layout, or prior stock objects are modified.

## Reproduction

Use the previously supplied local ROM and the approved muted orange 32×48 PNG.
Use the existing XGBA source checkout for the native provider and prior
Radical Red request assembler, artwork validation and script helpers.

```
python3 tools/xgba_tardis_ghost_grey_fixture.py ORIGINAL.gba APPROVED.png GHOST-RETURN.gba ARM-TOOLCHAIN-BIN
```

There is no starter-to-Pallet opening playthrough claim. For this controlled
test, `xgba_tardis_ghost_grey_stage.py` creates a different diagnostic-only
cartridge, temporarily replacing the upstairs decorative PC dialogue with a
native one-way test warp. Using that cartridge, the fictional player interacts
with the PC and uses the real in-game Save menu while standing at (25,14).
The clean fixture used for the actual cartridge-mount test has its original
PC dialogue, has no staging warp, and the probe rejects the diagnostic
cartridge hash. None of the game's saves are edited by the staging tool.

Build the same patched mGBA provider and probe. The standalone CMake project under integration/mgba/gg-probe
expects `-DMGBA=/path/to/patch-mgba -DXGBA=/path/to/XGBA`, or the probe can be
linked against the already-tested static library. Pass exact local H&S and
Ghost fixture ROMs, copied native Flash and an empty evidence directory.

The native Johto menu selection "Future: Kanto" authenticates route 3 before
Ghost Grey is mounted. Ghost Grey cold-Continues the copied native Save to
Pallet, checks the live coordinates, uses native movement, and accepts the
native phonebox yes/no Home prompt. The native return authenticates route 7.
Both requests must be consumed exactly once, the dormant H&S CPU/PPU and LCD
must remain byte-identical until resumed, and both independent Flash copies
must remain unchanged. With the XGBA registers unarmed, the native prompt
refuses safely in stock mGBA.

This is an exact, restricted destination proof, not integration into a release
launcher. No original ROM bytes, ROM images, save files or artwork are supplied.
