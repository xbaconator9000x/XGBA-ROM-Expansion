# Emerald Expansion source-built shared origin

The existing native Emerald Expansion source pin
`79dd436920845ebc145577649de624f65298c209` provides a source-built ROM SHA256
`3ffb4c299ee30996c2e7fac47310e3c01cea3e18c532ce5e193504a0bf4c60fd`.
This is an exact build profile rather than a claim of support for arbitrary
Expansion builds. No donor ROM, binary resources, or generated catalogue pages
are distributed with this source. The source and local linked ELF identify
gSpeciesInfo at 0x086dfe60 (0x65730 bytes), gMovesInfo at 0x086c4fb4
(59,840 bytes), gAbilitiesInfo at 0x08c7e934 (8,960 bytes), and gMonIconPalettes
at 0x085ade04 (192 bytes). The ARM layout probe in
`tests/xgba_shared_dex_emerald_layout.c` produces 264-byte species,
64-byte move, 28-byte ability, 12-byte evolution and 4-byte level-up
records under the source build's ARM APCS ABI. Native header pointers are
checked as well as the entire ROM hash.

This adds 1,571 named, populated native species/form records, excluding the
empty native slot 1435 and the egg sentinel 1573. Counts: 773 move records, 317
abilities, 22,955 level-ups, 50,945 teachable entries, 4,387 egg entries,
686 evolution edges and nine deliberately distinct EVO_NONE offspring-only
edges (not evolution methods). Every evolution target resolves. All 8,857 form links also resolve. Native form
references and National Dex values are retained. Evolution extra-condition
pointers and raw rows are preserved but not interpreted; form-change runtime
rules are not yet compiled into cross-origin handlers.

All 9,639 battle/party graphics and palette pages are checked, including 2,935 unique decoded Smol streams. Battle pictures preserve actual native geometry: exact Smol source streams
with decoded lengths and native raw BGR555 palettes. Party icons use the
source's 1024-byte (two 32×32 4bpp frames) icon records and six 32-byte
native palettes selected by the species record's index; female graphics/icon
variants retain their own pages wherever present. These are origin assets,
not destination compatibility mappings.

Pass `--emerald-expansion path/to/pinned-build.gba` along with the previous
six donor arguments to produce a seven-origin catalogue with 6,722 records.
This includes Monomyth, not Odyssey; the supported data catalogue is distinct
from a seven-world travel claim. Tests read all new pages, all referenced move,
ability and evolution links; the optional source compresSmol decoder validates
each unique native stream. No new gameplay binding is claimed.
