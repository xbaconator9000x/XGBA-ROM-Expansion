# R82 Emerald Expansion foreign Ghost Rowlet

Exact EE source pin `79dd436920845ebc145577649de624f65298c209` and stock
ROM `3ffb4c299ee30996c2e7fac47310e3c01cea3e18c532ce5e193504a0bf4c60fd`.
Private generated source adds a distinct custom native species 1573 (does not
occupy a disabled alternate species slot), custom ordinary move 848,
native ability Scrappy 113 and authentic Ghost Grey Grass/Ghost stats.
Existing local Rowlet 722 still has its original Grass/Flying stats and
native picture pointers. Existing ordinary move IDs remain stable; special
generated Z/Max move IDs and egg sentinel shift, so this is not a drop-in
arbitrary save compatibility promise. No origin dex/evolution table is
implicitly inherited.

The source binder reads exact owner Ghost donor bytes/metadata; it uses
compresSmol for authentic native front/back data and independently checks
decode equality. The native icon uses palette bank 1 with nearest available
BGR555 colors, transparency retained. Raw donor assets stay private.

The standard build compiled all source and linked successfully. Candidate
ROM SHA256 `ba3a141d2fd02b5cebc83031732da143e924d46c52eb0c542ee94f930d77fc9b`.
Compiled ELF verifies stats and distinct picture pointers, native Scrappy
and new Startle mechanics, and zero native inherited dex/evolution fields.

R79 Hoenn native Gen2 save was staged with R78's independently witnessed
Ghost Rowlet. Actual emulator party and summary show both Cyndaquil and
the distinct Ghost Rowlet, correct Grass/Ghost typing, Scrappy, HP19/19,
XP169, and native Startle 35/35; the native menu Save advances to Gen3
and preserves the two party cards byte-for-byte. Fresh cold process reads
that saved cartridge and yields the same native party, summary, stats and
moves LCD hashes, leaving Flash exact. No raw ROM, ELF or generated game
graphics included in source checkpoint.

The existing reviewed canonical bridge now accepts this exact EE bound ROM,
and its real saved party round-trips to Ghost source bytes exactly. This is
a bounded native Save and cold summary fixture on source-built **stock EE**,
not the H&S avatar TARDIS Hoenn transfer. Native battle and evolution, common
host live alias integration, arbitrary moves/items/species and unified dex
are not claimed.

To reproduce, run `tools/xgba_ee_foreign_rowlet.py <pristine_source> <ghost.gba> <stock_ee.gba>`
then build in the private working copy (`make -j6` with ARM GCC 14.2.1/Newlib).
Use `tools/xgba_ee_foreign_rowlet_stage.py` against the exact staged H&S save
and prior EE normal Save; `tools/xgba_ee_foreign_rowlet_native.py` drives
a normal save or cold Continue using the pinned mGBA core and candidate SHA.
`tests/test_xgba_ee_foreign_rowlet_receipts.py` reconstructs the private
source card from R79's exact seed and asserts canonical round-trip and
native Save generations.

