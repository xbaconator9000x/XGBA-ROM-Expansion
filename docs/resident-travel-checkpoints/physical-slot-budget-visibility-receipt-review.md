# Physical mixed-SKU slot-budget / visibility receipt (pure design)

Parent: `239be0be879c12ead288a4e2a26d1b0f2c318bac` (the existing seven-native per-SKU capacity escrow).

The current central BagAdapter exposes aggregate inventory but all seven
underlying reviewed adapters already expose complete decoded physical
pocket arrays: H&S, Ghost Grey and Radical Red `slots(...)[3]`, FireRed
`read_fr(...).pockets`, Emerald `read_ee(...).pockets`, and Unbound/Odyssey
`read(...).pockets`. The pure design obtains exact pocket counts and
shared-item routing from existing source constants. Odyssey's identical
previously inline geometry is now a named constant; the native reader still
uses those same values. No new native geometry is inferred.

## Source reproduction and pure model

The existing pure compact writer refuses mixed valid SKUs when a synthetic
50-slot Radical Red ball pocket has 49 local rows and two distinct shared
SKUs. The existing Emerald pure writer also refuses 1,000 Potions with
insufficient physical free slots, even when previously decoded local
inventory has many repeated rows that aggregate to only one local ID.
Existing fragmented shared stacks can require more physical slots than
the optimistic minimum of total quantity / 999.

The isolated `xgba_slot_budget` model plans whole SKUs in deterministic
canonical semantic/policy order. It applies the existing per-SKU and local
TM Case visibility gate before tentative selection. Each tentative full
SKU runs the actual existing pure compact or historical Emerald stack
projection, including fragmentation and overlap checks. Only capacity
refusal escrows the SKU; other malformed input errors are not waived.
Every local physical stack quantity and relative order is retained.
Visible and escrow partition the exact canonical shared ledger; no partial
quantity, automatic item grant or source identity change is made.

The model is deliberately **not** wired into current resident/native
staging or save reconciliation. Ordinary pickups/tosses may change slot
budget after projection. Recomputing the previous visible/escrow split
from current free slots would incorrectly treat a previously escrowed SKU
as visible. Instead, the pure visibility receipt binds schema, active
world and owner generation, canonical ledger digest, exact previously
reviewed donor/runtime identity, ordinary native snapshot generation and
hash, complete physical pocket digest, and exact visible/escrow partition.
It binds candidate readback and validates subsequent prior/after snapshots
against the receipt. Existing visible source quantity and actual ordinary
pickup/toss observations are accounted; previously hidden stock is not
automatically created when slots free, and same-SKU acquisition overlapping
escrow fails closed. Receipt persistence, authentication, atomic owner
journal commit, crash recovery and real native readback still need separate
verification before the model can be activated. Synthetic caller-supplied
hashes are not native authentication.

## Source-only tests

42/42 ordinary Python source tests passed (35 preceding groups, seven new
physical slot-budget tests), running exact public source modules and the
candidate model in an in-memory read-only loader. The new tests reproduce
actual pure writer capacity failures, verify exact seven decoded row-count
geometries and shared routes, reject incomplete/short pockets, prove
deterministic canonical allocation and exact local repeated/fragmented
row handling, verify visibility receipt version/source/owner/snapshot
binding and stale/forged/readback refusal, and account distinct pickup/toss
through two synthetic saves while keeping escrow conserved. Same-SKU
acquisition in escrow is refused. Synthetic pocket rows, identity metadata
and hash strings are ordinary unit-test inputs, not actual native saves,
ROMs or acquisition evidence. No native execution or private receipt was
used. No release, owner state or historical native travel result changes.

From a normal checkout, rerun the preceding 35 source tests and:

```sh
PYTHONPATH=tools:tests python3 -B -m unittest -v test_xgba_slot_budget
```
