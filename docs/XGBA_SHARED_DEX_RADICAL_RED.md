# Radical Red 4.1 in the shared dex

Pass `--radical-red PRIVATE-RR.gba` to `tools/xgba_shared_dex_extract.py` alongside the existing donor inputs. Only the pinned 32 MiB build is accepted. The five-origin union contains 3,884 definitions, including 1,348 populated Radical Red slots (through native slot 1,375). The 27 empty slots are excluded; same-name populated slots are preserved separately. Native alias tags are retained, not treated as evidence of form relationships.

The RR origin stores full native stat rows, both move-name widths, referenced abilities, level-up entries and actual decompressed front/back/palette pages. Four-page compressed payloads are preserved in full. Existing content-addressed extents are reused automatically. Source-only extraction, no new runtime destination bindings or native battle claims. Evolution, teaching, eggs, National Dex and form relationship data remain unresolved; no guess-based links. No ROMs or extracted donor content ship with this source.
