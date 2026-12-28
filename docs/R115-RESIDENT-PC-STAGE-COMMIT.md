# R115 — guarded staged native PC transaction

R114's prepare-only bridge now has a trusted native stage/resolve API and
a single-owner publication path. The current visual-only manifest is
still ineligible, and the native origin-only Ghost selector is excluded.
The host must have observed ARMED and READY, pin the canonical owner SHA,
and freeze the actual resident session on its owning thread.

The C stage validates the exact observed full snapshot, independent
reviewed RR/Ghost Flash sector geometry/checksums, current bank generation,
unchanged unrelated bytes (including inactive bank, party, callback, LCD,
and token), and the full native PC mirror against the projected Flash.
It writes only the PC EWRAM span and full verified Flash. Stage ID is
one-use and resolution binds the two exact snapshot hashes. The native
core remains frozen until publication; the Python owner checks complete
staged readback, publishes using the existing canonical generation CAS,
and acknowledges only after durable success. A pre-publication error
requires exact rollback; ambiguous post-rename durability or failed
acknowledgment leaves the core frozen for recovery, never blind rollback.
After confirmed publication C clears the native selector token and
requires neutral input. No generic guest memory writer or UI command is
exposed. Legacy TARDIS routes are disabled once this shared-PC owner is
used, pending the corresponding unified native travel adapter.

## Verification scope

- The actual pinned patched mGBA coordinator and native test executable
  compile. Its original inert two-core diagnostic uses the production
  projection writer and verifies complete EWRAM and 128-KiB Flash
  apply/rollback while the dormant serialized core stays identical.
- The actual C page guard, production ABI shape, and Python canonical
  publish/rollback/ack sequence run through a compiled original C fixture
  using full fictional RR/Ghost save layouts. Wrong token/owner, stale
  request, unrelated memory/Flash, wrong profile, prepublication failure,
  uncertain publication and failed acknowledgment are checked.
- Actual donor-selector gameplay, the production stage/resolve event path
  on reviewed donor cores, native token acknowledgment during gameplay,
  unified native travel, Android/JNI and the seven-game round trip are
  **not yet verified**. Do not enable the visual-only manifest on this
  evidence.

Reproduce fixture checks (no donor assets or saves):

```sh
PYTHONPATH=tools:tests python -B -m unittest test_xgba_resident_pc_frozen_plan test_xgba_resident_pc_coordinator -v
PYTHONPATH=tools:tests python -B - <<'PY'
from test_xgba_resident_pc_frozen_plan import *
t=Frozen('test_rr_plan_only');t.setUp()
try:
    a=arm(t.o,t.event(RR,ARMED));e=t.event(RR)
    raw=t.raw(t.rr,e.token,FIELD_COORDS)
    p=prepare(t.o,a,e,raw).prepared
    projected=p.candidate+raw[RAM:RAM+IWRAM]+p.after.flash+raw[-LCD:]
    open('/tmp/xgba-before.fixture','wb').write(raw)
    open('/tmp/xgba-after.fixture','wb').write(projected)
finally:
    t.doCleanups()
PY
cmake -S integration/mgba -B build/resident-pc -DCMAKE_POSITION_INDEPENDENT_CODE=ON
cmake --build build/resident-pc --target xgba_resident_pc_handoff_native
build/resident-pc/xgba_resident_pc_handoff_native --original-projection /tmp/xgba-before.fixture /tmp/xgba-after.fixture
```
