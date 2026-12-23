# Odyssey native destination menu

Source-only counterpart to the local Odyssey menu trial, based on revision
30309bee6b4f98ecde989670684df2e482c219f1. The process uses the clean native
Odyssey return ROM (SHA-256
538241efdc1b630252c0ac83c532c10f4bc3375a669c350e0f18fc30145be38f)
and the shared guest request assembler/links already in the draft.

Run `python tools/xgba_tardis_binary_guest_direct.py odyssey CLEAN_RETURN.gba ODYSSEY_DIRECT.gba ARM_BIN`.
The exact tested 32 MiB output SHA-256 was
cf763fdf82055ff01fa78176fa2574e0eb3c3b919cef39e6d61da73fa096aad4.

Cold Continue from the previously recorded native Odyssey Flash restored the
phonebox in Talrega. The new menu actually showed Past: Kanto, Past: Hoenn,
Future: Kanto, Dimension: Borrius, Dimension: Kanto, Home: Johto and Cancel.
Talrega omitted itself. With nothing armed, the native prompt visibly said
“This destination is not ready. Your adventure is safe.” The tool preserves the
65 original native menu records and adds only row 65 to their relocated copy;
the original table is left untouched. Only the pinned phonebox script and both
native menu table pointers are touched outside the reviewed erased ROM span.

The computer reset before any authenticated Odyssey-to-Radical-Red run could be
verified or screenshots retained. No such direct roundtrip is claimed here.
The previous cold Odyssey-to-H&S witness is separate and unchanged.

After recovery, the pure route-exclusion and wrong-ROM refusal tests passed; the optional exact private-ROM delta tests remain skipped until the pinned fixtures are recovered.
