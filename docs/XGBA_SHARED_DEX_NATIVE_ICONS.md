# Shared native party icons

The eight-origin shared catalogue now includes exact native 32×32 4bpp
two-frame (1,024-byte) party icons and their native palettes for all 6,731
catalogued species/form records across the seven campaign origins, plus 17
native female icon variants (seven Heart & Soul, ten Emerald Expansion).
This is a source asset catalogue; destination-specific palette approximation
and native runtime bindings remain separate.

Newly covered exact origin records:

| Origin | Species/form icon pairs | Female pairs |
|---|---:|---:|
| Stock FireRed | 413 (386 species + 27 Unown forms) | 0 |
| Ghost Grey 1.0.5 | 294 | 0 |
| Radical Red 4.1 | 1,348 | 0 |
| Heart & Soul 2.0.6 | 1,427 | 7 |

Stock FireRed/Ghost Grey and Radical Red use their own exact header icon
pointer/index/palette registries at offsets 0x138, 0x13c and 0x140.
Stock Unown graphics form records use their original native graphics slot.
Every palette descriptor is checked for the native tag 56000+index and
zero padding. No palette or icon is transferred to a destination ROM.

Heart & Soul uses inline 268-byte species records instead. Its exact native
icon accessor near 0x1ce60c selects the female pointer at record +128 when
appropriate, otherwise the default pointer at +108. Native icon palette
index access near 0x1ce720 reads record +142 low three bits; the female branch
at 0x1ce544 extracts bits 3–5. The native palette loader at 0x1ce6ec loads
six 32-byte descriptors from the table at 0x08d39cc0. These code literals,
the origin SHA256, pointer bounds, and native palette tags are checked.

Monomyth has a different custom native animated icon format. Its exact
native icon creation routine at 0xd2528 loads the icon pointer registry
0x089df520 and native icon palette index bytes at 0x089dfb78; the six-palette
loader at 0xd25f4 uses 0x089dfd10. All 402 catalogued Monomyth records now
carry the verified native palette and icon pointer. The native icon pixel
codec/frame storage extent is unresolved; these records explicitly report
that limitation and do **not** pretend the encoded input is a raw icon.

The expanded catalogue exceeded the old 8 MiB shared manifest read limit.
Only the opt-in shared catalogue limit is now 16 MiB, and its JSON is
compact. The ordinary resource-manifest limit stays 1 MiB and the existing
100,000-resource and all range/hash/path checks remain unchanged.
The regression test checks ordinary loading still rejects this larger file.

The tests build the eight-origin sidecar, verify all 13,898 icon graphics
and palette page reads against their original exact ROM bytes and hashes,
and cross-check the old scoped Ghost Rowlet icon against the new native
origin key. Origin definitions retain their own IDs and pointer provenance;
no donor ROMs, graphic bytes or palette payloads are included in source.
