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
