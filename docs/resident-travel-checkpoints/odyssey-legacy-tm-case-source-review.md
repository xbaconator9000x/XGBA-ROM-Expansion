# Odyssey legacy TM Case gate (source-only review)

Base: public checkpoint `7e05cc2b3f393f323898072a4c001b58c981878c` (R199).
This is an isolated source repair, not a new native gameplay milestone.

The older direct Odyssey machine writer provisioned item 364 (TM Case) when
asked to project nonempty reviewed reusable machines without a local case.
This was also reachable from the legacy route coordinator's
`rewrite_bag(..., "od", ...)` / `stage`, and the old synthetic regression
explicitly expected automatic provision. This is an actual source-policy gap,
not a claim that a player encountered it on the newer seven-native route.

The newer seven-native planner already filters machine visibility according
to destination-local case ownership and preserves gated stock in escrow.
Its general Odyssey codec independently refuses nonempty machine projection
without the case. Neither is modified here.

The legacy direct writer now refuses a nonempty prior or desired reviewed
machine set if the native case is absent. It never grants a local key or
repairs malformed prior stock; callers must use the seven-native planner for
gated escrow. Its existing local TM40 custody, slot/quantity guard, pocket
hole guard, save generation/checksum and exact byte-scope checks are retained.
An explicit key-row readback guard is added. The legacy direct writer and
route caller remain valid when the case is already owned. Synthetic fixtures
must provision their own local case explicitly; this is not an acquisition
witness or a reason to manufacture stock.

## Source-only regression

21 ordinary Python unittest cases passed using the exact public base module
sources, exact source-derived machine-profile JSON and the two candidate
files in an in-memory read-only module loader. No native emulator, cartridge,
player save, private fixture, physical device, or ROM asset was used.
The source fixture is synthetic. Tests covering subprocess CLI and optional
pinned-source regeneration are not included in this run.

Reproduction from a normal checkout:

```sh
PYTHONPATH=tools:tests python3 -B -m unittest -v \
  test_xgba_tardis_odyssey_machine \
  test_xgba_tardis_shared_transition \
  test_regional_bag \
  test_xgba_tardis_machine_bag.MachineBagTests.test_source_derived_machine_counts_and_actual_conflict \
  test_xgba_tardis_machine_bag.MachineBagTests.test_complete_three_campaign_roundtrip_with_escrow_and_debit \
  test_xgba_tardis_machine_bag.MachineBagTests.test_synthetic_different_tm_number_never_changes_move \
  test_xgba_tardis_machine_bag.MachineBagTests.test_policy_mismatch_escrows_both_directions \
  test_xgba_tardis_machine_bag.MachineBagTests.test_refuse_unknown_duplicate_invalid_and_capacity
```

There is no broader adapter, native execution, automatic key acquisition,
player save migration, release, or claim of repairing an environment/tool
restriction. The current native seven-world source/checkpoint and sealed
owner state are not changed.
