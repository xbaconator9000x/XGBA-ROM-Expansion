# Monomyth in the shared XGBA Pokédex catalogue

`tools/xgba_shared_dex_extract.py` accepts an optional `--monomyth` flag:

```sh
python tools/xgba_shared_dex_extract.py path/to/FireRed.gba path/to/GhostGrey.gba \
  path/to/new-private-catalogue --heart-soul path/to/HeartAndSoul.gba \
  --monomyth path/to/Monomyth-v1.2.gba
```

This consumes only privately supplied exact donor files and creates one
origin-keyed store, not a separate copy per destination. Keep the resulting
manifest and data blob private: they contain donor-derived bytes. The input
files are read-only and no ROM is produced or modified.

The audited Monomyth 1.2 input is 32 MiB with SHA-256
`9001ae5e45e75c48582ed8c041d995e69685233a171abc1f2507715b68cd20ca`.
The 402 named species keep their original IDs, distinct from similarly named
species in any other origin. Native slots 402 and 403 are ellipsis placeholders
and are intentionally excluded. The catalogue preserves original names, raw
base stats, type and ability identifiers, 7,085 level-up links, 658 referenced
move records and 203 referenced ability names. It stores 804 native Smol pic
streams and 804 native 32-byte palettes. Picture metadata records the
compressed extent separately from decoded geometry (2,048 to 8,192 bytes).
The same store carries Pelagecko's existing native diagnostic page keys so
the RR showcase can find them without a parallel resource store.

FireRed, Ghost Grey, Heart & Soul and Monomyth together contribute 2,536
definitions. Extraction and mounting these records do **not** establish
native gameplay support for all species. Evolution, TM/tutor and egg moves,
national index and form links for Monomyth are not audited here: absent
metadata is represented as unknown, not proof that a species never evolves.
No destination slots or move/ability runtime implementations are allocated.
Existing narrow gameplay diagnostics are unchanged.

Test with the owner files and the optional pinned Smol decoder binary:

```sh
XGBA_FIRERED_DONOR=path/to/FireRed.gba \
XGBA_GHOST_GREY_DONOR=path/to/GhostGrey.gba \
XGBA_HEART_SOUL_DONOR=path/to/HeartAndSoul.gba \
XGBA_MONOMYTH_DONOR=path/to/Monomyth-v1.2.gba \
XGBA_SMOL_DECODER=path/to/compresSmol \
python -m unittest discover -s tests -p 'test_xgba_shared_dex*.py' -v
```
