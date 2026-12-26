# R74: reusable Ghost Grey / Radical Red native bag + party live plan

R74 composes the existing reviewed pair party transition and R72/R73
regional bag checkpoint adapters. **Opt-in staging only**: the current
resident coordinator's C integration remains independent and unchanged.
The new CLI writes one candidate Flash, one combined party/bag ledger, and
one hash-bound RAM byte plan. It does not publish CURRENT, arm requests,
change original saves, or imply continuous TARDIS gameplay.

## Live guard

The independent native diagnostic captures `XGBS`: mounted ROM SHA,
complete native Flash SHA, actual SaveBlock1/2 IWRAM pointer values, exact
safe field callbacks, and 256 KiB native EWRAM. An original ROM hash or
reviewed mounted resident build is required for bag-only plans; the merged
party plan requires the precise reviewed resident builds on both sides.
Both trainer identity and field map/position match the authenticated Flash.
All native pocket rows are compared to the native save; GG uses the actual
live rotated quantity key, not the saved key. RR validates unencrypted fixed
EWRAM pocket arrays. All six native party records (including inactive
templates) and the native party alias must match each side's saved checkpoint,
with two-member count matching. No new species/evolution/PC or held-item
support is enabled beyond the existing pair adapter. Native slot semantics
remain reviewed by the originating game; no new TM transfer mapping.

The combined Flash independently rechecks party records and bag projection,
uses a single canonical owner/generation for both ledgers, and refreshes
the pair ledger's full Flash hash **after** adding the bag projection.
Only changed native EWRAM bytes are planned. Duplicate addresses and plans
exceeding the existing 1600-byte host cap refuse. The `XGBP` binary plan
contains old/new Flash hashes, captured full snapshot hash and explicit
address/before/after records. The resident caller must recheck whole
snapshot, live stage and request generation immediately before applying,
then verify and atomically publish Flash + combined state together.
The existing source party and bag checks are not weakened.

## Actual native evidence

- Original GG donor, R72 native Save gen5. Live key 38127 (rotated on
  native Continue), bag projection changes two quantity bytes only, local
  Rare Candy untouched.
- Original RR donor, R73 native Save gen5. Live raw pocket projection
  changes three quantity bytes only.
- Existing exact resident GG candidate normal Save SHA
  `a745928422ca7a4d78029336c48e0d0490e2d2282714f4c9bd8f0ee2f0e5dff1`
  has two reviewed pair cards and Poké Ball×10. Exact resident RR dormant
  gen3 SHA
  `2a9f9abb2f1aa07425ce8aad43fdd0b514c0de21b6e355b97618f5c0bfe1f9ec`.
  Combined candidate Flash
  `73b59e8fc6015431c93a7cd52f48aac1b38b71ecbb219cdd26f8da288cc23f9a`
  retains both canonical party identities, projects the actual party delta
  and Poké Ball×10; **172** EWRAM byte writes (170 party aliases +2 bag).
- Replaying the actual R73 RR gen5 native normal Save in the exact supported
  RR resident candidate, then composing the reverse against the same
  dormant Ghost checkpoint, stages combined Ghost Flash
  `afab8d080e11fb74d0808c6414fea0bccf82663b7ec99375adf28a85343e177d`.
  Great Ball×6 and Poké Ball×2 projected, Potion×1 remains canonical escrow;
  the party semantic delta is unchanged in this exact reverse, so only
  **3** live bag bytes change. This is a composition of independently
  normal-saved native checkpoints, not proof of a continuous native trip.

For all four actual native mounted probes: verify snapshot and old/new
Flash hashes, deliberately change a planned live byte and refuse the
stale snapshot, restore it, apply Flash and native RAM bytes, compare the
entire captured EWRAM + pointer/callback header and Flash digest to the
planned result, then restore the original Flash and RAM and verify the
full snapshot exactly. No emulated frame executes between apply/rollback.
The probe does not claim a committed runtime transition; the active host
must still invoke the transaction through an authenticated TARDIS request.

Probe: `tests/xgba_pair_bag_snapshot_probe.c` uses existing pinned patched
mGBA static library and diagnostic helper (no common host change). Compile
with the same flags/includes as `xgba-ghost-foreign-summary`, linking
`libmgba.a -lm`. Its controller protocol supports the ordinary native
cold-continue script `tests/xgba_pair_bag_snapshot_controller.txt`.
Run in a private directory with exact original/resident donor and exact
normal-saved checkpoint. `snap before.bin` captures XGBS. Once the Python
plan is generated, run the same deterministic cold script up to snapshot
and use `apply plan.bin before.bin after.sav N` or
`applypair plan.bin before.bin after.sav N` for combined test. The probe
only allows reviewed bag and, for pair diagnostics, two party card address
ranges. Input SHA and candidate hash are verified; no native game bytes,
save or RAM snapshot included in source commit.

CLI `tools/xgba_tardis_pair_bag_live.py --help` accepts source/target names,
generation, combined state envelope, exact native source/target save,
their exact original donors, both live snapshots, and exclusive candidate
paths. The private test suite exercises the command line and refuses
overwriting already staged candidate outputs. Both plain and composed
plans are reusable through the public Python functions; a true resident
transaction and Android use remain follow-up work.

Regression: 23 passing tests across this new live plan suite, native pair
ledger, RR/GG native bag adapters and RegionalLedger; no skipped exact
fixtures in this run. Actual probe four passes recorded separately.
