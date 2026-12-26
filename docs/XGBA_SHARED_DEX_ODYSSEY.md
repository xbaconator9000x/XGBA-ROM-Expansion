# Odyssey origin catalogue

The original owner-supplied Odyssey UPS patch is pinned by SHA256
`c1f670850b199c49e4b620897b7bfa7c2cfff08a23a9dcf7be2dd022ddc6211f`.
Applied to the owner's exact stock FireRed base, it reproducibly yields the
previously tested 32 MiB Odyssey donor SHA256
`44c7e3eafab19c39df7c39d54bafb78a1d9caf7c371244b6f5efb12cfd98d0d0`.
The private patch-restoration helper checks the exact input hashes, sizes,
UPS CRCs, all bounded writes and the exact output hash. It accepts no unrelated
ROM or patch. The patch and ROM are never distributed by this repository.

The exact donor exposes 411 named and populated native species slots, including
all repurposed 252–276 slots. None are treated as the stock old-Unown
placeholders. Its header pins the species names, 28-byte stats, 13-byte move
and ability names, 12-byte move records, four battle graphics registries,
raw icon pointer and palette index tables. Two native code literals pin the
level-up and evolution tables. Native 9-bit move/7-bit level entries and
the five 8-byte evolution rows per species are validated, including the
required empty rows and valid target IDs.

The origin catalogue adds 440 move records, 112 nonzero ability references,
5,609 level-up entries and 205 actual evolution edges (all targets resolve).
All 1,644 battle graphics pages are LZ decoded using their exact native
geometry (including 4096/8192-byte multi-page sprites and 128-byte palettes).
Every species has a further 1024-byte two-frame 32×32 4bpp raw party icon
and its 32-byte native palette, directly verified against the donor bytes.

Pass `--odyssey path/to/exact-owner-built.gba` with the preceding seven
origin arguments to build the eight-origin shared catalogue: 7,133 native
records (all seven campaign game origins plus Monomyth). This is strictly
a data extraction milestone, not an interchangeable gameplay claim.
Odyssey teachable/egg/National Dex/form family links remain unresolved:
stock identity indexes are not presumed valid for repurposed species.
Neither Odyssey's native ability behavior, conditional evolutions, nor
regional TM semantics are rewritten.

In tests, `XGBA_ODYSSEY_UPS` and `XGBA_FIRERED_DONOR` can reconstruct the
exact owner ROM; `XGBA_ODYSSEY_DONOR` and the other existing origin variables
run the complete eight-origin readback test. No copyrighted game resources
are bundled with the test or source.
