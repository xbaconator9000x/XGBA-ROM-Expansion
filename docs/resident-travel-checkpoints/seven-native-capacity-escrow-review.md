# Seven-native per-SKU capacity escrow (source-only review)

Parent: `472a0a21b956ecc4e6e35b165144f7ef0aa816a9`.

The canonical quantity ledger accepts up to 65,535 per SKU. The reviewed
compact native writers for H&S, Ghost Grey, Radical Red, FireRed and Unbound
use the existing 99-per-SKU writable stack contract. Ghost Grey and Radical
Red also explicitly enforce that limit. Odyssey's reviewed reusable
machine quantities are exactly one. The historical Emerald adapter permits
multiple 999-unit stacks, bounded by its verified physical pocket geometry.

The old seven-native planner chose compatible semantics for native
visibility, irrespective of output quantity. A pure planner regression
with 120 Potions into Radical Red passed the oversized SKU to the actual
common source stack function, which refused it with
`Invalid shared pocket row or quantity`. No native execution or failed
player journey is claimed.

The current seven-native planner now filters **whole** over-limit SKUs out
of its target native visibility profile and retains their exact quantities
in the existing canonical escrow result. It does not partially project,
truncate, consume, fabricate stock or grant a local key. Its return value
continues reporting both visible and escrow quantities. Existing machine
case gating remains independent. Target writer bounds and native
authentication are unchanged. The Emerald limit is the theoretical
single-SKU maximum of the actual pocket's slots multiplied by 999;
other counter occupancy can reduce free capacity. Mixed-SKU/full-pocket
allocation, arbitrary engine limits and legacy pair-route integration
remain separate work, not guaranteed here.

During an ordinary-save reconciliation only, an independently captured
prior-native visible SKU whose quantity exactly matches the canonical
quantity remains visible, even when it exceeds the adapter's writable
projection capacity. This preserves actual existing native stock and
accounts for actual use rather than pretending it was newly projected.
If the same SKU is acquired while fully escrowed, the existing
visible/escrow collision guard refuses the ambiguous settlement. There is
no guessed merge or duplicate disposal. Additional acquisition accounting
requires further review.

## Source-only results

35/35 ordinary Python source tests passed (29 preceding regression groups,
six new capacity tests). The baseline actual source stage/pocket contract
reproduced the 120-Potion rejection. The new tests exercise all five compact
99/100 boundaries, Odyssey case and qty1/2, Emerald 999/1000 and its pure
multi-stack writer, theoretical physical slot bound, RR whole-SKU escrow
with visible Ball use and exact reappearance in Emerald, prior observed
large native stack use, and same-SKU acquisition collision rejection.
The stage and save-reconciliation adapter boundaries are supplied synthetic
decoded tuples. No native cartridge, emulator, ROM asset, player save or
private fixture was used. Existing native travel receipts and source
profiles are not recharacterised or rerun.

From a normal checkout, rerun the previous 29 source tests and:

```sh
PYTHONPATH=tools:tests python3 -B -m unittest -v test_xgba_seven_capacity_escrow
```

This is an isolated source-only checkpoint. No player state migration,
physical gameplay certification, native execution or release is included.
