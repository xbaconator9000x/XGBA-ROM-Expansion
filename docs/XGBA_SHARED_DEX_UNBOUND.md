# Shared Unbound origin catalogue

The exact user-supplied Unbound 2.1.1.1 (32 MiB, SHA256
`7aa25bbf568f7cfcf6ee1cf2e9e6ff637350b3d0705c2375cabb6baa7d9739f7`)
now contributes 1,267 named, populated native records to the origin-keyed shared
catalogue. Native slots 252–276 and 412 are reserved, Missingno, or egg slots;
they are deliberately excluded. Distinct native slots, including forms, remain
distinct canonical keys. We do not infer National Dex or form family links.

The exact cartridge header pins the name, stats, move, ability, four battle
graphics, icon pointer/index/palette registries. The native code reference at
0x3ea7c pins the level-up table. The table contains three-byte move/level
entries terminating at move 0, level 255. There are 743 referenced native move
records, 253 nonzero abilities, and 21,870 level-up entries. All 5,068 battle
graphics pages are decompressed using their native LZ geometry, including the
multi-page 8192-byte sprite/128-byte palette and Unown palette aliases.
The 1,267 two-frame 32×32 4bpp raw party icon pages and their 1,267 native
palette pages are independently read from the pinned pointer and native palette
index registries; no destination palette mapping is inferred.

Use the existing six-origin sidecar command with `--unbound path/to/owned.gba`
in addition to the prior five donors. It produces 5,151 definitions, with no
cross-origin species deduplication. Raw donor ROMs and generated sidecars stay
private; the repo includes only extraction code and tests. The test
`test_xgba_shared_dex_unbound.py` reads back all six Unbound graphics/icon pages
per definition and checks origin-relative move and ability references. It also
compares every icon against the exact donor bytes. Unbound evolution, teachable,
egg, National Dex and form-link tables remain unresolved. This catalogue
does not yet make Unbound species executable in other game engines.
