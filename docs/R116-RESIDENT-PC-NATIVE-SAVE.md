# R116 — settled native Save on the same canonical owner

The R115 guarded PC page acknowledgment now pins the exact native Flash
digest and generation. Once that owner is active, the native frame
observer checks the complete Flash only at the reviewed closed-selector
field. Four stable observations of a changed image must have a valid
reviewed section bank and a newer generation. A changed but invalid or
non-newer image is refused. Both cores remain frozen while the
`SAVE_READY` event is pending, and the event remains tied to the exact
route, selector profile and 64-bit session generation.

The trusted `ResidentHandoff` now handles this event separately from
page selection. An acknowledged canonical owner must exist in the same
host; the complete immutable snapshot is checked against the reviewed
field/callback/aliases, Flash generation and all native party and PC
records. The host reconciles through the same MultiOwner, pins its
previous successful receipt, validates the whole snapshot again before
publication and atomically publishes the ordinary native Save with its
canonical state and unchanged dormant mirror. Then (and only then) it
acknowledges the frozen native snapshot and updates its Flash baseline.
No native memory is written by this acknowledgement. Uncertain
publication or acknowledgement failure leaves the session stopped;
pre-publication failure preserves the genuinely executed native Save in
the frozen core rather than overwriting it with an older Flash image.

This is intentionally not a separate travel ledger. The public
visual-only manifest, origin-only Ghost selector, unreviewed profiles
and legacy route adapter remain excluded. This only observes exact
reviewed PC-context native Save checkpoints after a successful R115
owner acknowledgment. Other maps, new acquisitions, bag/key/TM
semantics and full native travel still require their own verified
integration. No Android release or actual donor gameplay is claimed.

## Reproduction and scope

```sh
PYTHONPATH=tools:tests python -B -m unittest test_xgba_resident_pc_frozen_plan test_xgba_resident_pc_coordinator -v
PYTHONPATH=tools:tests python -B - <<'PY'
from test_xgba_resident_pc_frozen_plan import *
t=Frozen('test_rr_plan_only');t.setUp()
try:
    lib,host,event,raw,s,f,h=t.saved_fixture()
    open('/tmp/xgba-r116-before.flash','wb').write(f[RR])
    open('/tmp/xgba-r116-after.flash','wb').write(raw[RAM+IWRAM:RAM+IWRAM+FLASH])
finally:
    t.doCleanups()
PY
cmake -S integration/mgba -B build/resident-save -DCMAKE_POSITION_INDEPENDENT_CODE=ON
cmake --build build/resident-save --target xgba_resident_pc_handoff_native
build/resident-save/xgba_resident_pc_handoff_native --original-save-observer /tmp/xgba-r116-before.flash /tmp/xgba-r116-after.flash
```

The fixture constructs an original, fictional native-layout save pair
and tests the production observer with two real inert mCores. It does
not execute the donor's in-game Save script or actual selector
acknowledgment. The compiled C ABI fixture exercises the trusted host
publication path, exact snapshot, stale owner, changed aliases,
prepublication failure and postpublication acknowledgment refusal.
