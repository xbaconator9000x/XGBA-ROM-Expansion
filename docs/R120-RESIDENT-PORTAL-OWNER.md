# R120: one owner at the native portal boundary

Status: private desktop integration; original native-layout fixtures only,
not a verified commercial-game trip or Android release.

The R118/R119 owner now has a distinct portal-mode cold opener. It accepts
only the two previously pinned numeric selector cartridges and exact valid
paired native Flash mirrors. The initial source must reach the reviewed
Pallet field through ordinary Continue; the dormant peer must physically
board using the existing native sequence. Both are frozen until Python
checks the canonical mirrors. The former PC-facing opener stays unchanged.

When the actual MMIO request is taken at the released-input boundary, the
C coordinator requires the selected peer, strictly current generation,
source ROM hash, exact Pallet coordinates and callbacks, valid saved bank,
zero shared-PC token, both native boarded acknowledgements and exact native
phonebox OAM. Both cores freeze. The source Flash must still match the
acknowledged canonical receipt; unsaved state is not silently converted.
The source and target complete RAM/Flash/LCD copies are independently
validated by the same regional bag and party/PC codecs; only the destination
cache's existing logical page is projected.

The C stage compares both native snapshots, independently validates
the complete exact destination bytes by the R119 guard, then applies and
reads back the candidate. The trusted owner publishes one CAS containing the
party, PC, bag and both mirrors. Before publication failure rolls back and
seals; post-rename uncertainty leaves the cores frozen. Only an acknowledged
one-use publication schedules the existing native fade/black-midpoint
activation/exit path. No legacy travel or separate bag ledger is enabled.

Verified: 50 affected Python tests, actual pinned mGBA desktop shared ABI
and native executable build; real native memory and MMIO on two original
inert core fixtures exercised stale refusal, frozen pair, guarded stage,
whole snapshot readback, rollback, wrong/replayed stage ID and scheduling
the native transition after the owner publishes. The fixture uses original
blank OAM art and explicit test-only identity fields; this is not an actual
game cartridge's guest script or native walk-out. Malformed and unreviewed
cartridge pairs are refused before cold opening. Native donor pair and actual
portal-mode Cold Continue, save observation outside the prior fixed PC field,
guest-script routing and walk-out still need acceptance. Public manifest
and Android device path remain unchanged.

Reproduce the portal-shaped fixtures privately from the test, then use the
actual pinned mGBA build:

```sh
PYTHONPATH=tools:tests python3 -m unittest test_xgba_resident_pc_portal.PortalOwner
PYTHONPATH=tools:tests python3 - <<'PY'
from pathlib import Path
from test_xgba_resident_pc_portal import PortalOwner
t=PortalOwner();t.setUp()
try:
    t.owner.travel_portal(t.sha,t.event,t.adapter)
    for name,raw in [('source',t.pair[0]),('before',t.pair[1]),('after',t.adapter.pair[1])]:
        Path('/tmp/xgba-r120-'+name+'.bin').write_bytes(raw)
finally:t.doCleanups()
PY
cmake -S integration/mgba -B build/resident -DCMAKE_POSITION_INDEPENDENT_CODE=ON
cmake --build build/resident --target xgba_resident_pc xgba_resident_pc_handoff_native
build/resident/xgba_resident_pc_handoff_native --original-portal-stage /tmp/xgba-r120-source.bin /tmp/xgba-r120-before.bin /tmp/xgba-r120-after.bin
```
No private ROMs, save files, protected music or assets included.
