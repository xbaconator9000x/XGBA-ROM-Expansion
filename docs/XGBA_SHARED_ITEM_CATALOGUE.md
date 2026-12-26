# Shared origin item catalogue: FireRed, Ghost Grey, Radical Red, Heart & Soul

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
