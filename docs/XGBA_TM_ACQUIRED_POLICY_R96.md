# R96: acquired TM policy, scoped native proof

**R97 correction:** the R96 single-use entitlement was simulated using a historical H&S source-profile label, not acquired or consumed natively in H&S. R97 verified the exact original H&S TM35 is reusable (native teaching, ordinary Save and cold Continue). R96 repeatable acceptance now selects the verified EE source for the single-use class. See XGBA_TM_ACQUIRED_REVERSE_R97.md.

Based on R91's reviewed item identities, not numeric equivalence. Emerald Expansion TM35 native ID616 is Flamethrower/single-use; stock
FireRed ID323 is Flamethrower/single-use. Exact Radical Red 4.1 ID323 is
Flamethrower/reusable, native move53, verified R75. H&S→Hoenn native consumption
was already verified (XGBA_TARDIS_MACHINE_BAG.md). Do not retest it to count it
as new progress. RR's native case364 and TM35 row are precisely reviewed.

A canonical ledger holds the two classes separately. One selected entitlement
has a source pin, donor SHA, original item slot, move semantic, policy and
generation. Never substitute the other class. (Regional keys remain local.)
The native RR UI sees only one selected physical TM row; other entitlements
remain canonical, not duplicated in the native case. On successful teaching,
the reviewed transaction gate debits one acquired single-use entitlement and
removes the one projected native row. A reusable choice changes neither
canonical quantity. Cancel changes neither. The gate rejects a failed or
incompatible demonstration because successful learning must match all fields
of the expected recipient and move exactly; this is not a native incompatible
recipient menu test.

Private acceptance used the exact owner-supplied unmodified RR donor SHA
679d112c… and ordinary fictional Cyndaquil seed. The existing R75 diagnostic
fixture staged only TM Case and one TM35 in otherwise empty pockets. It did
not acquire the TM naturally or travel by TARDIS. Both runs used the same
native Bag → TM Case → TM35 → select Cyndaquil flow; native learned move53
and PP15. Same party record SHA in each branch. The normal Save advanced
generation 1→2, previous valid bank unchanged; an independent cold native
Continue verified the acquired single-use case is empty and reusable case keeps
item323. In a third actual menu run B cancelled at the recipient selector;
party, Flash and canonical ownership stayed unchanged. Receipt contains only
hashes and semantic metadata, no donor ROM, save, screenshots or audio.

The native host gate is deliberately scoped to an exact original RR fixture
with one sole projected machine row and Cyndaquil learning into the reviewed
empty slot. Native RR teaching itself remains reusable; the gate directly
clears that one protected reviewed RAM row after verified success, before
native Save. No game code, global TM policy, or unrelated pocket changed.
This is a bounded transactional proof, not a live resident integration: a
future host must intercept the learning completion before returning control
to the player, bind the ticket to authoritative acquired ownership/generation,
atomically publish Save + canonical ledger or roll back both, ensure menu
cache refresh, and handle arbitrary compatible recipients/replacement slots,
other TMs and worlds. Do not deploy this experimental gate to free-running
gameplay or report full cross-world TM use. No current host defaults changed.

Reproduce with private inputs:
```
PYTHONPATH=tools python tools/xgba_tm_acquired_policy_accept.py CORE RR_ROM RR_ORIGINAL_SEED
python -m unittest discover -s tests -p test_xgba_tm_acquired_policy.py -v
```
Native Save SHA may vary with native clock; semantic and binary party checks
remain exact. Seven unit tests validate source, unowned/duplicate entries,
both policies, cancel, failed learning and stale/replayed transactions.
