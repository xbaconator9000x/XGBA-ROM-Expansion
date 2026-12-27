# R90: one canonical inventory, explicit source identity and destination support

This extends the **review index**, not the seven native bag engines or the R89
joint PC/bag runtime. The previous exact donor extractor already covers **4,213
native item records across all seven worlds**; nothing is duplicated or
re-imported into a per-world sidecar. Existing regional bag and PC transactions
remain unchanged. A host can use this review index to plan safe bindings; an
actual native destination still needs its reviewed pocket/state/handler
implementation and transaction readback.

The deterministic machine-readable index consolidates **581** existing explicit
records (324 shared adapter reference records, 239 region-bound records, and 18
held identity-only records) from all seven donor pins. Ghost and Radical Red's
newer native bag reviews are now linked, and Radical Red's reusable
TM35 is clearly an *opt-in native checkpoint* rather than resident-host enablement.
Reference coverage counts all 3,486 directed reviewed-source/destination decisions.

## Rules

- Shared ordinary consumables use a semantic identity such as `item:POTION`
  plus single-use policy. Native IDs, raw effect enums, prices, and wording do
  not themselves decide equivalence; destination-native mechanics remain the
  already-reviewed behavior. Native acquisition/consumption reconciliation
  remains the authoritative quantity source.
- Key items and HMs are scoped to the original world; an equal name, description
  or ID never auto-grants another world's key. Unreviewed machine/pocket classes
  cannot authorize conversion. Regional key pockets remain independent.
- TM identity is the **move**, plus the acquired consumption policy. A reusable
  TM does not silently become a single-use TM, and a consumable cannot become
  a reusable entitlement. An unavailable or incompatible machine stays in
  escrow. Existing exact profile rules govern any native quantity projection.
- An origin-held effect receipt keeps the original donor pin, native slot,
  native record/description hashes and held effect/parameter. It is not
  equivalent to another item with the same numeric effect. Unique items can
  stay in canonical custody until an explicit destination effect binding is
  verified. No held effect is newly executable and no unknown item is dropped.
- The optional private candidate audit compares narrow literal names, pocket
  categories, description hashes, held code/parameter and known reviewed
  source pins. It returns **review hints only**, never updates any native profile.
  Equal slot/different name is rejected. Same name+description still requires
  actual field/battle handler and acquisition-policy review.

## Exact private donor observations (this run)

Reviewed the authorized original Ghost Grey 1.0.5 and Radical Red 4.1
cartridges, authenticating their SHA-256 before extraction. The new review
read 315 + 748 = 1,063 definitions and validated 13 previously reviewed rows.
It generated two same-semantic/policy name-hint pairs, 153 equal-slot
different-name rejections, 13 held effect/parameter conflicts, 18 same-held
code but unproven behavior cases, 73 regional/unknown-pocket blocks,
39 exact-name/category/description candidates still needing handler review,
26 differing-description candidates and one identity-only held escrow.
The 3 ordinary Ghost ball bindings exist in the explicit index; the literal
name matcher deliberately does not decode all custom glyphs.

The actual Ghost **Kinder Egg** is native slot 197, effect code 40,
parameter 0. RR slot 197 is **Lucky Egg**, same numeric effect/parameter
but different name and exact description digest. Both descriptions mention
EXP, but neither a cross-world XP effect nor equivalence has been proven.
The committed source-only origin receipts preserve the exact Kinder Egg
identity, not rename it to Lucky Egg. The existing Ghost RageCandyBar,
Candy Corn and Rotten Food similarly retain their own exact identities.
The receipt snapshot contains no native text/graphics payloads or ROM bytes.

## Reproduce

```sh
python tools/xgba_item_compatibility.py --output reviewed.json
python tools/xgba_item_compatibility.py --match heart-soul.2.0.6 605 firered-stock.1.0
python tools/xgba_item_compatibility.py --match radical-red.4.1 323 firered-stock.1.0 --allow-opt-in
python tools/xgba_item_compatibility.py --catalogue PRIVATE/manifest.json --output private-review.json
python tools/xgba_item_compatibility.py --donor ghost-grey.1.0.5 YOUR_OWN_GG.gba --donor radical-red.4.1 YOUR_OWN_RR.gba --output private-pair-review.json
python -m unittest discover -s tests -p test_xgba_item_compatibility.py -v
```

This is not a shared bag UI rollout, unconstrained native projection, held item
effect patch or a new seven-world playthrough. The full native proof and
installation remain outstanding; unrelated already-passed tests need not be
rerun merely to regenerate this source index.
