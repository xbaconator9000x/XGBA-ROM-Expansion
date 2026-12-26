# TARDIS machine bag: source-derived semantic reference

This is a **host-only adapter proof**, independent of the native Potion witness.
No Flash bytes, native bag pointers, emulator frontend, actual TM teaching or
automatic travel are changed by this implementation. It does not enable this
feature on a live cartridge.

The versioned fixture at
`semantic-snapshots/curated/xgba_tardis_machine_profiles.json` records semantic
mapping facts and SHA-256 fingerprints from tracked upstream source at exact
pinned commits (not working-tree modifications or ROM dumps).

| Campaign | Source commit | Reviewed TM entries | Reviewed HM entries |
|---|---|---:|---:|
| FireRed | pret/pokefirered `ce6406d8c2eaf46d543c8a2606de0c3cb1951982` | 50 | 8 |
| Heart & Soul | PokemonHnS-Development/pokehns-expansion `167aa6d537b109bb229c231ddce4616974c4da71` (IS_HNS) | 92 | 8 |
| Emerald Expansion | rh-hideout/pokeemerald-expansion `79dd436920845ebc145577649de624f65298c209` | 50 | 8 |

FireRed's `sTMHMMoves` and item JSON independently agree; its native move
lookup indexes the table, and its teaching callback removes the item only
below HM01. Expansion uses the `FOREACH_TM/HM` macros to generate both native
item aliases and move lookup; item records and pinned configuration agree that
those TMs are consumable, HMs reusable. FireRed's HM08 Dive appears in the
native table but is not evidence that it is obtainable in that campaign or
usable in the overworld. All HMs remain campaign-local here, because they are
progression-sensitive.

## Policy and example

* Shared ledger keys use semantic move names and consumption policy (e.g.
  `("tm:THUNDERBOLT", "single-use", 2)`), never a donor's raw item ID.
* Only reviewed TMs and the previously reviewed common Potion are shared by
  design. Unavailable or policy-incompatible TMs stay in the canonical bag's
  escrow, returned intact when a compatible campaign is active; no matching
  by a similar number, no loss, no free consumable-to-reusable upgrades.
* HMs are reusable and have source-verified semantic move identities, but are
  explicitly local by campaign. Key items whose numeric ID and key pocket were
  confirmed in the pinned source are likewise local. Unknown/ambiguous item
  IDs are refused, not stripped or assigned a foreign meaning.
* Real example: Heart & Soul TM24 Thunderbolt = ID 605, FireRed TM24 =
  312, Emerald Expansion TM24 = 605. Heart & Soul TM51 Roost (ID 632)
  has no corresponding machine in either of the other reviewed profiles and
  stays in escrow. H&S HM08 Whirlpool and EE HM08 Dive both use numeric
  ID 689 but are different moves, and never cross the local inventory boundary.
* If a future profile uses reusable TMs, those make a separate canonical
  policy class. The strict reference will escrow rather than convert modes;
  preserving both a consumable and a reusable entitlement does not duplicate
  the same resource. All three current TMs profiles are single-use.

`decode(profile, slots)` normalizes the active reviewed bag to canonical and
local entries. `stage(profile, ledger, local)` creates a pure projection plus
escrow and never mutates either source or destination state.
`reconcile(projection, authoritative_native_after)` recovers native changes
to shared quantities (e.g. consumption, purchase, toss) and preserves escrow
and post-play campaign-local state. A coordinator must bind that receipt to
the active generation and exact verified save state, enforce one commit,
preserve other campaigns' local inventory, and prevent stale native projections
from being treated as additional ownership. Before writing any real bytes, a
native codec must additionally authenticate its exact ROM and validate native
pocket geometry, per-stack quantity limits, checksums and map/story context.
The generic reference's optional distinct-slot cap is **not** proof of a
game-specific bag's capacity. Unknown profile builds and unsupported items
must refuse until reviewed. No full-bag/safe-save migration claim.

## Reproduce

```sh
python tools/xgba_tardis_machine_profiles.py /path/to/pokefirered /path/to/pokehns-expansion /path/to/pokeemerald-expansion --check
TARDIS_FR_SOURCE=/path/to/pokefirered TARDIS_HNS_SOURCE=/path/to/pokehns-expansion TARDIS_EE_SOURCE=/path/to/pokeemerald-expansion python -m unittest discover -s tests -p 'test_xgba_tardis_machine_bag.py' -v
```

The CLI works on a fictional JSON array of `[native ID, quantity]` entries:

```json
{"source":[[605,2],[632,1],[689,1]],"destination_local":[[689,1]]}
```

`python tools/xgba_tardis_machine_bag.py johto hoenn fictional-bag.json`
prints the shared ledger, retained source HM, destination TM plus its
independent local HM, and escrowed Roost. It writes no files. The unit tests
exercise three-game conservation, a real conflicting HM slot, an unavailable
machine, synthetic differently numbered TMs, synthetic policy incompatibility,
unknown IDs and invalid capacities; source regeneration and the CLI verify the
entry point. These checks simulate native quantity changes; a future native
witness must actually teach/consume a move and then reload the reconciled bag.

## Native Hoenn acceptance (fictional pinned fixture)

`tools/xgba_tardis_hoenn_transaction.py` joins the actual H&S TARDIS
menu, authenticated same-process mGBA Hoenn entry, native Littleroot
Continue, actual Bag Potion use (Cyndaquil 16/24 → 24/24), and native
TM35 Flamethrower teaching (move 53, 15 PP, friendship +1). It then
saves natively, returns via the actual Hoenn TARDIS, and reconciles the
native Flash save while the original source remains suspended unchanged.
The unsupported H&S TM51 Roost is escrowed and restored only to H&S;
the consumed Potion and TM35 do not reappear. Both reconciled 128 KiB
Flash snapshots independently cold-Continue without a savestate and
show Flamethrower in Cyndaquil's move list and the correct native pockets.
Only after these checks does the wrapper atomically select the accepted
generation. Optional mGBA RTC bytes are preserved separately.

This is limited to one reviewed common Cyndaquil and these three item
IDs in exact fictional native fixtures; it is not arbitrary party, box,
bag, save conversion, cross-title compatibility or an Android release.
No commercial ROMs, native saves or original artwork are distributed.

The ARM C layout witness `tools/xgba_tardis_hoenn_layout_probe.c` was
compiled against both reviewed sources with their game define
(`-DPOKEMON_HNS` or `-DEMERALD`) and native include paths. The relevant
SaveBlock1 party-count/party offsets are H&S 0x238/0x23c, EE 0x234/0x238;
record size 100 bytes in both. EE items/TMs are 0x560/0x690, and the
H&S medicine slot used here is 0xe28, TMs 0xaa0. These are pinned layouts,
not universal addresses.

Run the exact local acceptance (user-provided or privately built inputs):
```sh
python tools/xgba_tardis_hoenn_transaction.py HNS_ORIGINAL.gba HNS_TARDIS.gba EE_TARDIS.gba mgba_libretro.so xgba-tardis-emerald-probe HNS_SEEDED.sav EE_LITTLEROOT.sav NEW_OUTPUT_DIR
```
Verified output: `PASS_JOINED_TARDIS_HOENN_TRANSACTION outbound=1 native_heal=1 native_tm35=1 native_save=1 guest_return=1 both_cold=1 roost_escrow_restored=1 flash_atomic=1`.

### Common consumables source checkpoint (R21)
The active coordinator now has a source-reviewed common list of 17 medicine
items and four standard Poké Balls for exact H&S, Emerald Expansion and stock
FireRed. Items are keyed by name and single-use policy, never by numeric
slot (FireRed ID 1 is Master Ball; H&S/EE ID 1 is Poké Ball). Native mechanics
of the destination are retained, including generation-specific healing
amounts. Unverified Unbound and Odyssey items remain in separate escrow;
existing Potion/verified machine rules for those profiles are unchanged.

H&S's pinned combined Bag has 39 ball slots before its independently
reviewed 160-slot TM pocket at 0xaa0, followed by 66 berry slots and 92
medicine slots starting at 0xe28. The medicine array crosses the 3968-byte
SaveBlock1 section boundary: 344 bytes in logical section 1, 24 in section
2. The coordinator maps logical offsets through authenticated physical
sections and checks both CRCs; never writes through a Flash footer.
EE's 16 ball slots precede TMs at 0x690; FR's 13 ball slots start at 0x430.
The exact source generator now verifies struct pocket order/counts, pinned
item records and source fingerprints in the profile facts. Unknown items
in tracked pockets remain regional; not every native pocket or held item
is implemented. Old incompatible ledgers are refused rather than silently
converted.

R21 tests use synthetic Flash, including reordered sectors, nonzero
encryption key, full 92-slot medicine array and untouched boundary bytes.
The three-world synthetic transfer models acquisition and consumption and
preserves the same canonical Pokémon identities, ball/medicine quantities
and TMs. This is source-backed verification, not a new native playthrough
or proof of the missing Ghost Grey/Radical Red games.

### Common berry pocket checkpoint (R22)

Ten ordinary status/healing/PP berries (Cheri, Chesto, Pecha, Rawst,
Aspear, Leppa, Oran, Persim, Lum and Sitrus) now share canonical
identities between the three pinned games. All verified identity,
pocket, use-policy and capacity checks are regenerated from the exact
source; native destination effects are retained. No held-item behaviour
or other berry identity is added. Unreviewed berries in these pockets
stay region-local, and unsupported world projections remain escrowed.

The native berry pocket offsets/counts are FR 0x54c/43, EE 0x790/46,
and H&S 0xd20/66. The current single-stack-per-identity adapter refuses
duplicate or over-999 stacks rather than splitting or truncating.
FireRed's native acquisition provisions its local Berry Pouch (ID 365)
and corresponding flag 0x847 at SaveBlock1 flags offset 0xee0. The
coordinator preserves unrelated keys and bits and provisions both
Berry Pouch and TM Case in one transaction when necessary. The actual
pockets and changed sections are authenticated and checksummed.
The local container never enters the shared item ledger.

A coverage marker records which previously visited native saves had
their berry pockets read by the new coordinator. An authenticated
legacy dormant save with a nonempty, untracked berry pocket refuses
migration, so upgrading cannot silently overwrite older berries.
New or active visited pockets follow the normal ownership rules.
Tests are synthetic native-layout transactions: cross-game quantities,
local Enigma Berry, containers, flags, collision, capacity, legacy
refusal, retained party identities. Actual native gameplay remains
unverified for this extension.

### Ordinary field items and evolution stones (R23)

Nine additional common items now use the same conserved semantic bag:
Repel, Super Repel, Max Repel, Fire Stone, Water Stone, Thunder Stone,
Leaf Stone, Moon Stone and Sun Stone. Source checks require exact native
field-use handlers, ordinary-item pocket and non-key status in all three
pinned sources. The effect is still executed by the destination game;
this work does not expand cross-game Pokémon evolution support.

H&S's combined 236-slot ordinary pocket begins at SaveBlock1 offset
0x564, preceding its 60-slot key pocket, 39-slot ball pocket and
independently witnessed TM offset. FR and EE use their existing ordinary
item arrays. Unknown H&S ordinary items stay in the regional bucket;
the adjacent key pocket is not written. Source checks verify the
array geometry and the regenerated fingerprints. All newly shared
items enforce the native 999 quantity ceiling, without truncation.

R22 upgrade: prior FR/EE tracked these items as region-local. Validate
the old bucket representation before removing those entries, count the
active native stock once, then add independently owned dormant stock.
H&S's previously untracked ordinary pocket is admitted once from the
authenticated dormant Flash when revisited, including its local items.
The catalog and pocket coverage markers prevent counting that same
stock again. If the combined quantity cannot be projected, the
transaction refuses without modifying the original saves or ledger.
This is not a migration from arbitrary third-party save formats.

Synthetic tests cover ordinary purchase/use changes, three-game
roundtrip, previously independently held quantities, preservation
of unrelated local items, repeat trips without duplication, wrong
pocket, full 236-slot capacity and migration overflow. No new native
gameplay or additional donor compatibility has been demonstrated.

### Actual native ordinary-item bag-only witness (R24)

The R23 source-reviewed ledger has now been exercised in ordinary native
Bag menus on the exact authorised Heart & Soul 2.0.6 original and the
verified Emerald Expansion debug executable, using the reviewed muted
mGBA libretro core. It is a deliberately **seeded diagnostic**, not a
natural acquisition or resident TARDIS journey. No old missing donor or
save was reconstructed. The H&S Route 29 test checkpoint had one native
Potion and one starter; a copied save received two Repels, one Leaf Stone
and two Oran Berries using the R23 projection. Normal H&S Use reduced
Repel 2→1, native Toss reduced Oran Berry 2→1, and normal Save advanced
the complete Flash bank 5→6. A fresh cold Continue retained exact Flash.

The actual native EE debug game created a separate six-member party and
empty bag with its normal Save. The canonical **bag only** projected the
four remaining item identities into that save; the EE party was preserved.
Using the last native Repel, then normally saving (generation 1→2),
removed that item while the Potion, Leaf Stone and Oran Berry remained.
A fresh Continue retained exact Flash. Reconciling the EE bag and
projecting it back into H&S left Leaf Stone in Items, Potion in Medicine,
Oran Berry in Berries, and no Repel. The final H&S cold Continue again
preserved exact Flash. Both original local parties were unchanged.

Run with private authorised paths to the H&S ROM, EE ROM, mGBA libretro
core, exact historic Route 29 test fixture, and a fresh private output
directory:

```sh
PYTHONPATH=tools python tools/xgba_tardis_common_native_witness.py HNS_ROM EE_ROM CORE HNS_TEST_SAVE NEW_PRIVATE_DIRECTORY
```

The witness checks the four input SHA-256s and preserves them. It emits
a hash-only receipt and per-stage PNGs and raw saves **locally only**;
never distribute the raw saves or ROMs. Save hashes vary with native
RTC/metadata across distinct runs, but each cold boot must be byte-for-
byte identical to its own complete saved/projection image. The menu
witnesses were checked at native 240×160. No music/audio is recorded.

This tests the conserved semantic bag through native gameplay, not
automatic continuous TARDIS mounting, shared party/boxes transfer,
FireRed native use of these added items or the other four games.

### R25: native FireRed common-bag and party round trip

The full coordinator was exercised with the exact reviewed Heart & Soul
and FireRed donors and a previously native H&S Route 29 save. Diagnostic
items were seeded in a copy; every use and the move learning were performed
through the ordinary FireRed game UI. FireRed created its own native TM Case
and Berry Pouch. A Repel was used (2→1), TM35 taught the imported Cyndaquil
Flamethrower (TM consumed), and an Oran Berry healed it from 14/20 to 20/20
(2→1 berries). Normal Save and cold boot preserved the result.

The first return exposed a bridge bug: FireRed's move IDs were retained
from the original canonical record while the newly learned move's PP was
copied. R25 restores the complete move-ID/PP substructure atomically;
reviewed move IDs and their PP limits remain source-pinned, and unsupported,
duplicate or invalid moves are rejected. Exact reprojection is still
mandatory. The same native save then returned to H&S with Flamethrower
15/15, HP20/20 and the remaining bag items; revisiting FireRed reproduced
its complete native Flash byte-for-byte. A fresh-process run repeated this.

Reproduce privately:
```
PYTHONPATH=tools python tools/xgba_tardis_fr_common_native_witness.py HNS_ROM FR_ROM CORE HNS_TEST_SAVE NEW_PRIVATE_DIRECTORY
```
Inputs and local outputs remain private. This proves full-coordinator
semantic transfer and native cold-load behavior, NOT a resident TARDIS
warp or seven-world/Android completion. The wider suite ran 159 tests,
144 passed and 15 skipped for unavailable fixtures.

### R26: scoped resident Heart & Soul live-memory reconciliation

R25's full coordinator saved the correct native bag and party, but the
resident H&S planner's Flash allowlist rejected changed bag bytes. The
live planner now admits only reviewed decreases of Repel (native 114),
Flamethrower TM (616) and Oran Berry (520) in their exact respective
pockets. Unrelated IDs, quantities and relative ordering are conserved;
malformed/duplicate/added or increased rows fail closed. Verify every
live pocket slot using the live key rather than writing the saved key.
The original H&S 2.0.6 native cold field probe independently identified
SaveBlock2 pointer 0x030041d4; the planner checks the trainer identity,
bounds, pocket decoding, and exact Flash changes before using it.
This continues to use the existing transactional Flash and RAM rollback.
Other item increases and regions are not newly enabled.

Host test:
```
cc -Wall -Wextra -Werror -std=c99 tests/xgba_tardis_hns_bag_plan_synthetic.c -o /tmp/hns-bag-test
/tmp/hns-bag-test
```
Private actual native runtime witness (not a full journey):
```
PYTHONPATH=tools python tools/xgba_tardis_hns_bag_plan_fixture.py NATIVE_HNS_TEST_SAVE NEW_PRIVATE_DIRECTORY
# Build xgba-tardis-hns-bag-native-probe with the same pinned patched mGBA.
xgba-tardis-hns-bag-native-probe HNS_ORIGINAL_ROM NEW_PRIVATE_DIRECTORY/seeded.sav NEW_PRIVATE_DIRECTORY/projected.sav
xgba-tardis-hns-bag-native-probe HNS_ORIGINAL_ROM NEW_PRIVATE_DIRECTORY/seeded.sav NEW_PRIVATE_DIRECTORY/combined.sav
```

The actual native H&S context was kept mounted during application and
rollback, with exact native Flash readback (5 live bytes changed for bag
only, 95 for combined party+bag). A deliberately stale RAM quantity was
rejected before mutation. The combined diagnostic models R25's already
observed Flamethrower and HP20 result; it is not another real TM lesson.
The exact prepared travel donors were not recovered after cloud reset.
No continuous TARDIS itinerary, Android support or all-seven result is
claimed by this test. Original user input is immutable; no raw save,
ROM, or screenshot is distributed.

### R27: FireRed resident Bag reconciliation

The FireRed resident planner accepts the five reviewed R25 items only:
Potion (13), Repel (86), Leaf Stone (98), Flamethrower TM35 (323) and Oran
Berry (139). It may install the local TM Case (364) or Berry Pouch (365)
only with their corresponding contents. Existing containers are not
removed; the only newly writeable flag is Berry Pouch acquisition and
it cannot be cleared. Unreviewed contents retain quantities and relative
ordering. The exact live party mirror, party count, trainer identity,
pockets, and flag must agree with native Flash before changing bytes.
The live quantity key is unchanged. Existing exact apply/readback and
rollback still govern the transaction.

Pinned pret FireRed source (ce6406d8c2eaf46d543c8a2606de0c3cb1951982) confirms
the item IDs, SaveBlock pocket offsets, and the Berry Pouch flag. The host
synthetic probe covers additions, unrelated items, duplicate
IDs, malformed quantities, container removal and incorrect flags. The
actual native probe uses an ordinary initial FireRed save and a diagnostic
projection from the reviewed source bridge, not a fabricated journey:

```sh
cc -Wall -Wextra -Werror -std=c99 tests/xgba_tardis_fr_bag_plan_synthetic.c -o /tmp/fr-bag-test
/tmp/fr-bag-test
PYTHONPATH=tools python tools/xgba_tardis_fr_bag_plan_fixture.py NATIVE_FRESH_FR_SAVE PRIVATE_PROJECTED_SAVE
xgba-tardis-fr-bag-native-probe AUTHORIZED_ORIGINAL_FR_ROM NATIVE_FRESH_FR_SAVE PRIVATE_PROJECTED_SAVE
```

This witness does not redo the R25 real TM/berry use, prove a complete
continuous TARDIS trip, or certify Android. Original user files stay
unchanged. No private ROM/save is part of the checkpoint.

### R28: reviewed FireRed resident first-arrival scope

The existing Flash bridge can apply a shared trainer and imported party to
a fresh FireRed checkpoint. A resident projection may now carry that delta
when the world has not been entered, the native party was empty, and the
candidate has a party plus exactly the previously-clear Pokémon-menu flag.
Trainer name (verified Gen III Latin subset) and four trainer-ID bytes can
change; gender, adjacent identity fields, encryption key, map templates,
other story bits and PC bytes cannot. Existing live party/count/mirror and
reviewed Bag checks still apply. Native old identity and flag values must
match before any mutation. Already-entered or gender-changing worlds are
refused for this path.

The reviewed FireRed source pin
`ce6406d8c2eaf46d543c8a2606de0c3cb1951982` confirms SaveBlock2 name at
0x000, gender 0x008, trainer ID 0x00A, flags at SaveBlock1 0xEE0 and
`FLAG_SYS_POKEMON_GET = SYS_FLAGS + 0x28` (0x828).
`SetUpStartMenu_NormalField` uses that flag; the Trainer Card creation
reads name and ID from SaveBlock2. This does not generalize changing a
rendered avatar or map-local phonebox templates.

With private exact author-owned original ROMs, generate a native blank
FireRed save using the existing R25 witness's `fr-new` worker. Then run
`PYTHONPATH=tools python tools/xgba_tardis_fr_first_live_fixture.py HNS_TEST_SAVE FR_BLANK_SAVE PRIVATE_PROJECTION`.
Build the configured `xgba-tardis-fr-first-live-probe` target and pass
`FR_ORIGINAL_ROM FR_BLANK_SAVE PRIVATE_PROJECTION PRIVATE_CAPTURE_DIR`.
The generator uses the ordinary shared bridge on unchanged copies; the
probe is a same-mounted native field diagnostic, not a seamless
TARDIS trip. No raw saves, ROMs, or captures are distributed.

On the exact original FireRed diagnostic, after native Continue verified
field callbacks, the mounted core accepted 195 live byte changes, kept its
existing Bag key and read back exact projected Flash. Normal Start showed
the imported name and Pokémon menu; selecting Pokémon displayed the
imported level-5 Cyndaquil. Flash and planned RAM rolled back exactly.
Already-visited world, stale live trainer ID, different gender and an
extra story flag failed before any Flash mutation. This is only a native
first-arrival transaction witness; exact prepared world travel remains open.
