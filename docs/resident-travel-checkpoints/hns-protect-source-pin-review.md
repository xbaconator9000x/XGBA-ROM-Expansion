# H&S Protect source-pin policy guard (source-only review)

Parent: `11d792d74c2528751d652ec0fc86d3f674870dbd` (Odyssey legacy local TM Case source repair).
Original public R199 code: `7e05cc2b3f393f323898072a4c001b58c981878c`.

The pinned source declares TM17 Protect as single-use, whereas the earlier
R165 exact native witness established reusable Protect for the authenticated
original H&S runtime. The existing default profile correctly keeps both
canonical Protect policies out of unverified Johto and retains its local
machine custody. Existing default calls examined used the pinned metadata.

A changed/custom metadata manifest with a different Johto source pin bypassed
the guard: pure reproduction changed only the source pin, after which
`load_profiles` exposed item 598 as nonlocal single-use and `stage`
projected it. This is a source-input policy defect, not a newly observed
native gameplay bug.

The loader now rejects unreviewed Johto source pins. Even when a manifest
claims the expected source pin, its Protect identity must be exactly the
one expected source row: missing, changed or additional Protect aliases are
refused. Default exact metadata retains the same regional-local behaviour for
Protect and the same other source rules. The original exact native donor hash
and reusable policy branch are unchanged, as are the seven-native adapters.
This does not enable or broaden any runtime or source profile.

## Source-only tests

25 pure Python unittest cases passed using the public pinned source module
contents and profile JSON plus the candidate guard and new tests in an
in-memory module loader. The tests do not load any ROM or private native
save/receipt. The changed-pin test uses fabricated metadata and a short
invalid donor string, not a cartridge. Additional tests reject missing,
altered and duplicated Protect identities and verify exact pinned metadata
keeps both Protect policies escrowed.

The 25 include all 21 prior Odyssey/legacy-route/regional/machine-policy
source checks, the existing R165 no-donor runtime guard test, and three new
source-pin tests. The earlier exact native witness is retained but the
reviewed donor positive branch has not been rerun against real native data.
Subprocess CLI, optional source regeneration and private native witness
tests are excluded.

From a normal checkout, run the 21 tests listed in
`docs/resident-travel-checkpoints/odyssey-legacy-tm-case-source-review.md`,
plus:

```sh
PYTHONPATH=tools:tests python3 -B -m unittest -v \
  test_xgba_hns_tm_source_pin \
  test_xgba_hns_tm_native_policy.NativePolicy.test_unverified_runtime_fails_closed
```

No native runtime work, protected assets, owner-state writes, release,
or expansion into unknown profiles is included.
