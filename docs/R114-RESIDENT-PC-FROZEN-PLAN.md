# R114 — canonical plan from native frozen selector event

The R112 native C handoff and R113 durable owner now share a prepare-only
bridge. The trusted desktop host may bind the existing resident C session
and the exact reviewed two-world MultiOwner on the same worker thread.
It polls the real C ABI `xgba_visual_pc_event`; observing ARMED pins the
current canonical checkpoint SHA. READY must match the same route, profile,
64-bit generation and arm, and the existing C snapshot call must accept the
event. The adapter copies the exact EWRAM, IWRAM, Flash and LCD; a second
event read guards the copy. The Python gates independently check the native
callback, field LCD, coordinate and alias bytes, token/magic and complete
paired Flash. Origin-only selector, stale owner, bad layout and unarmed or
replayed events refuse. A cancelled/idle event drops the arm.

The original direct PC transaction now shares a single pure
`prepare_page` function with this adapter. It stages the allowed page from
the canonical store, verifies PC-only Flash changes and whole RAM aliases,
and derives the exact prospective checkpoint and live delta without writes.
The returned frozen plan is tied to the observed event and snapshot hash.
The C/JNI coordinator still **does not apply, publish, acknowledge or resume**
the request; the next native milestone needs a guarded transaction over the
same frozen core, complete readback and atomic canonical publication before
the native token can be cleared. Do not enable the current visual-only
cartridge manifest on this evidence.

## Verification

17 affected checks passed, including four new checks of the R113 two-world
fictional native layout, RR and Ghost page preparation, stale owner and
changed event/Flash/LCD/callback/token refusal, unchanged native bytes and
owner, and an actual compiler-built original C ABI fixture using the
production header and 64-bit event generation. Existing direct selector
transaction tests passed after the shared preparation refactor. The C ABI
fixture is not mGBA donor gameplay. Original authorized donor and prior
private data were not present in the restored worker environment. No
actual native gameplay, Android or native commit/resume claim.

```sh
PYTHONPATH=tools:tests python -B -m unittest test_xgba_resident_pc_frozen_plan test_xgba_resident_pc_coordinator -v
```
