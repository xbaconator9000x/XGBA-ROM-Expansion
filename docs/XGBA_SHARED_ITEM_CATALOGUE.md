# Shared origin item catalogue: FireRed, Ghost Grey, Radical Red, Heart & Soul (first four origins)

Use `--include-items` with the existing shared dex CLI to include item records
in the same content-addressed, origin-keyed sidecar. The eight-origin species
count stays 7,133; the optional item catalogue adds 2,268 item records and
4,320 static icon/palette pages. The four exact supported donor hashes are
pinned in the extractor. These are source resources, not a new save writer.

| Exact donor | Item records | Nonzero native held-effect records | Static icons | Dynamic icons unresolved |
|---|---:|---:|---:|---:|
| FireRed stock | 307 | 70 | 307 | 0 |
| Ghost Grey 1.0.5 | 315 | 78 | 315 | 0 |
| Radical Red 4.1 | 748 | 340 | 748 | 0 |
| Heart & Soul 2.0.6 | 898 | 368 | 790 | 108 |

Legacy FR/GG and RR use their exact header item registry pointer at 0x1c8,
44-byte records, and native item icon table literal at 0x9899c. Icons decode
from actual 288-byte LZ source geometry and 32-byte palettes. FR/GG stock
unused records and the RR slot-375 placeholder are explicitly excluded.
The two deep-sea GG/RR rows with native declared itemId 255 are preserved
as distinct native slot records 192/193; they are not alias-mapped.
H&S has an inline 44-byte item-info record with actual price, secondary
ID, name/description/effect and field-handler pointers, native held effect
and parameter, flags/pocket and battle metadata, and icon pointers.
Native H&S item pictures carry 288-byte decoded Smol geometry and exact
32-byte BGR555 palettes. Its dynamic TM/HM icons (108 records with both
static pointers null) are not guessed. The two native question-mark
placeholders are excluded. Actual native names and descriptions are retained
as encoded source bytes for exact custody.

The existing source-reviewed FR and H&S regional bag profiles are referenced
in 153 and 220 native rows respectively, with the original source pin,
semantic identity, consumption policy and regional-local flag; this does
not alter the existing profiles. No RR or GG item is promoted into that
shared transfer allowlist simply because the native ID agrees.

There is an explicit, separately reviewed held-item identity table for
Choice Band (FR/GG/RR slot186, H&S slot442), Leftovers (FR/RR slot200, H&S
slot472), Shell Bell (FR/RR slot219, H&S slot473). Each entry independently
pins its exact native name, description hash, held effect and parameter.
These identify the same named item across origins but do not imply equal
numeric effect enums: Leftovers in FR/RR is effect43, in H&S is effect41;
Shell Bell in FR/RR is effect62, in H&S is effect44. Held-item identities
are **not** authorization for a projection or cross-engine effect handler.
Where no previously reviewed bag rule exists the transfer policy stays
origin-local. Ghost Grey's Rotten Food, Half Locket, RageCandyBar, Candy
Corn, and other reskins remain origin-local despite reused numeric slots,
and some have different effect parameters. The exact native records—not
stock item names or guessed handler semantics—are the source of truth.

The integration test builds a complete eight-origin species store with these
four item origins, verifies all 4,320 asset readbacks against decoded or raw
native source data, optionally decodes each unique H&S Smol icon, and tests
explicit identity versus equal-ID counterexamples. Native RR/GG machine
move-to-item mappings and dynamic H&S TM icon generation, native item
behavior execution and portable held-item projection are not newly proven.
No donor ROMs, source icon pixels or encoded text payloads are distributed in
the source repository.

## All seven campaign item origins

The same `--include-items` option now also includes Emerald Expansion,
Unbound and Odyssey. The resulting eight-origin species store retains 7,133
species/form definitions and has **4,213 item records across all seven campaign
origins**. There are 1,620 records with native nonzero held-effect bytes,
7,993 exact static icon/palette pages, 216 unresolved dynamic machine
icons, and one explicitly unresolved native static palette.

| Added exact donor | Item records | Nonzero held-effect records | Static icon pixels | Unresolved palettes/graphics |
|---|---:|---:|---:|---:|
| Emerald Expansion | 873 | 366 | 765 | 108 dynamic machine icons |
| Unbound 2.1.1.1 | 723 | 308 | 723 | 1 static palette |
| Odyssey | 349 | 90 | 349 | 0 |

**Emerald Expansion.** Source commit 79dd436920845ebc145577649de624f65298c209
and exact build SHA256 recorded in the species catalogue are pinned.
The linked ELF symbols gItemsInfo (0x086969b8, 41,952 bytes) and
gTMHMItemMoveIds (0x086968c8, 240 bytes) and the compiled ARM ABI witness
`tests/xgba_shared_item_emerald_layout.c` prove 874 48-byte ItemInfo records
(including zero), all field offsets including native shop-criteria pointer,
and a 60-entry machine table including its row-zero sentinel. Native
item-to-move IDs for all 59 machine entries are preserved. The existing
58-machine source-derived bag rules are not expanded: the additional native
TM51 (item632, move261) remains origin-local. All 177 existing reviewed
bag profile rows are referenced without creating new transfer policy.
The 108 native dynamic TM/HM icon pairs have no static pointers and remain
explicitly unresolved.

**Unbound.** The exact original donated ROM header at 0x1c8 gives its
44-byte table 0x08876200. Native name accessor 0x089f324c bounds the slot
to 728 and tests the name field's fourth byte for 0x08/0x09 before reading
a name pointer; 33 native long-name pointers were validated and resolved.
Five blank/question-mark native names are excluded (including the deliberately
blank Choice Band slot186). In 83 named records the declared native item ID
differs from the actual slot, including extended machine rows and named
items with declared ID zero. These are retained independently by actual slot,
not normalized into the declared ID. Native icon registry at 0x0825a554 is
pinned by the native accessor literal at 0x9899c. All 723 icon picture
pages decode to 288 bytes. Slot503 has the mismatched palette header
0a200000, so its actual palette pointer is preserved but no raw palette is
invented. The existing native-witnessed Potion identity is referenced; all
other transfer behavior remains local unless reviewed elsewhere.

**Odyssey.** The exact owner UPS reconstruction from the prior species
catalogue supplies the donor, with the native 44-byte item table and static
LZ image/palette registries verified as above. Twenty-five native empty
names are excluded; six named rows with mismatched declared IDs are
retained by native slot. All 349 item icon pairs decode correctly.
Only the existing native-machine witnesses TM09/Bullet Seed, TM19/Giga
Drain and TM40/Aerial Ace receive exact machine move IDs and references to
their existing bag rules. The native-witnessed policy (reusable for the
first two, regional-local reusable for TM40) is not broadened.

The exact held-name/description/effect identity review now covers all 18
named origin records: Choice Band, Leftovers, and Shell Bell where the
native name and mechanics metadata match their explicitly reviewed identity.
The new Expansion native held codes are respectively 25, 37, 40, unlike
older engines. Unbound's blank Choice Band slot is not mapped. All held
effects stay origin-native-unmapped, and unknown IDs remain local.
Full union readback verifies 7,993 item graphics pages against donor
resources, including 565 unique Smol icon streams shared across the two
exact Expansion-line donors; identical payloads can occupy a single shared
content extent. No new portable held-item execution or native bag writer
is claimed.
