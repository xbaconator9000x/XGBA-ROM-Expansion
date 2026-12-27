# R97: reverse of R96, and original H&S TM35 correction

Verified exact original Radical Red 4.1 TM35 (323, Flamethrower move53) is
reusable (R75/R96). Exact Emerald Expansion 79dd4369 (3ffb4c29…) TM35
(616, Flamethrower move53) **is actually consumed by native teaching**.
FireRed source mapping remains single-use. Original Heart & Soul 2.0.6
(cdfb9e1f…) TM35 (616) **is reusable**: R97's native teach changed only the
third move, PP15, and friendship +2, left item616 ×1, ordinary Save 4→5 and
independent cold Continue retained the move and same quantity. Prior R96
single-use example used old H&S source-profile metadata as simulated
acquired ownership; it did not demonstrate H&S native acquisition or
consumption. Historical receipt is annotated rather than rewriting evidence.
R96 repeatable acceptance now names the verified EE consumable origin.

The conservative R91 index changes *only* the H&S TM35 binding, to reusable
and opt-in-only, pinned to the exact original ROM SHA and R97 native witness.
Do not project it as consumable through the historical source-generated H&S
bag profile. Other H&S machines have not been natively checked by R97 and
this is not a blanket reusable classification. No automatic regional key/HM
equivalence. Direct shared-reference count now 598, not 602.

R97 deliberately tests a selected fictional acquired entitlement, rather
than claiming actual cross-world acquisition. An ordinary native Hoenn
debug six-mon Save was created in the exact pinned EE build via the previous
native menu routine. An explicitly scoped diagnostic copy replaced the
debug party with the common unmodified native H&S Cyndaquil record and
staged one physical TM35 in the empty machine pocket. No map/story flags
or unrelated inventory edited. Both native Bag→TM35→Teach branches learned
Flamethrower, PP15 and friendship +1. In both the native EE code consumed
physical item616, independently observed before any gate ran.

* RR reusable selection: restore exactly its one consumed physical row with
  the current native encryption key; canonical reusable stays 1, separate
  consumable quantity stays 2. Save generation2, previous bank untouched;
  cold Continue confirms exact persisted party and TM35 ×1.
* EE single-use selection (normal local behavior): no physical restoration,
  canonical consumable quantity 2→1, reusable stays 1. Save generation2,
  previous bank untouched; cold Continue confirms identical learned party
  and empty TM pocket.
* Actual native cancel at recipient selector: no party, Flash or canonical
  mutation, physical item remains exactly ×1. Failed/incompatible changed
  state and stale ledger rejected by pure verifier; this is not a separate
  incompatible native recipient menu test.

A source-only isolated transaction gate authenticates exact original EE
ROM, live save pointers, party record and the entire sole-machine pocket,
including current encryption key. Native quantity must have dropped from
one to zero after exact successful learning before restoration is permitted.
No ROM code changes, global TM behavior, duplicated inventory or unrelated
pocket editing. The host must protect a transaction before restoring the
row, refresh menus, atomically publish authoritative ledger and native Save
or roll back, and prevent replay or intermediate control. **Not a resident
TARDIS transfer, arbitrary party or TM, native acquisition from RR, Android
or full bag integration.** All actual inputs remain private; only source and
hash metadata are retained.

Reproduction on the exact private seeds (original native EE debug Save
SHA aaa0b59e…, H&S starter Save 47ed04f6…):
```
PYTHONPATH=tools python tools/xgba_tm_acquired_reverse_accept.py CORE HNS_ROM EE_ROM HNS_SEED EE_DEBUG_SEED
PYTHONPATH=tools python -m unittest discover -s tests -p 'test_xgba_tm_acquired*.py' -v
PYTHONPATH=tools python -m unittest discover -s tests -p 'test_xgba_item_compatibility.py' -v
```

Native Save may incorporate clock-specific bytes. Exact native semantic
fields, old bank, selected entitlement and cold results are acceptance
conditions, not a fixed timestamp. 17 unit tests passed across corrected
R96/R97 and index suites; two optional private audit tests skipped.
