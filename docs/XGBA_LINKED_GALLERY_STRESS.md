# Linked creator gallery stress fixture

This fixture tests meaningful map data, not padding. It creates 3,000
procedurally arranged, distinct exhibition hall layouts with passable
corridors and stock indoor metatiles. Every hall has a registered map header,
native warp events and reciprocal routes. Cedar Room links to both ends,
so you can visit the last hall without crossing the whole chain. The halls
are generated QA locations, not a handcrafted campaign or original-ROM
content. The normal Cedar demo is unchanged. The fixture uses groups of 100: the pinned
engine stores both warp addresses as signed bytes. The creator refuses new
map addresses above 127 rather than linking a map that cannot be entered.

Use a disposable checkout at the exact Emerald revision in the
[Cedar guide](XGBA_CEDAR_NATIVE_GUIDE_OVERFLOW.md). Set up the same ARM tools,
then run:

```sh
python3 tools/xgba_porymap_linked_galleries.py ../gallery-project
python3 tools/xgba_creator.py build ../gallery-project ../gallery-bundle
python3 tools/xgba_porymap_linked_galleries.py ../gallery-project --audit-bundle ../gallery-bundle
python3 tools/xgba_creator.py play ../gallery-bundle
```

Use the normal Littleroot entrance to Cedar Room. From there, the bottom-left
exit leads to the first hall and the bottom-right exit to the last. The centre
exit still goes back to Littleroot. Start a separate save for this build.

The measured build linked at **33,544,220 bytes**, compared with **69,339,824**
bytes if all eligible grids stayed in the ROM. It kept 457 grids inside,
and put 2,544 distinct linked grids in a **35,805,778-byte sidecar** (34.15 MiB).
Gallery 2999 occupies 14,080 bytes starting at physical pack offset
35,791,360, or logical offset 69,345,792. The audit traversed all 3,001
registered fixture rooms. It does not claim that a player walked into all
3,001 rooms, or that hand-authored assets from other games are supported.

In the windowed Linux player, ordinary movement from Littleroot into Cedar
and through its right exit loaded Gallery 2999. The emulator read its exact
offset again after startup verification, and rendered the hall and its
walkable floor. Within the hall, native Save wrote Flash with
map address (104, 99) and position (47, 73). A separate emulator process
selected Continue, reread that same late pack entry, and returned to the
saved hall. The source maximum of 127 matters: the first large fixture
put a destination in slot 149, which failed at warp time; the signed address
check now rejects that case before build. A separate copy with one byte
flipped in Gallery 2999 was refused by `play` before the save was created.

The audit re-verifies the finished bundle, proves the pack exceeds 32 MiB
physically, checks distinct grid bytes and reciprocal graph reachability, and
requires the last linked hall's physical read offset to exceed 32 MiB. The
ROM still fits the normal cartridge window. This tests external map block
grids only; graphics, sprites, map metadata and arbitrary scripts are not
moved into the pack. Do not ship a built ROM, sidecar or save with the source.
