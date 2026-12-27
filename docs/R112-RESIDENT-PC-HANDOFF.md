# R112 — native multi-resident and JNI PC handoff

R111 proved that the reviewed origin-only Ghost selector works through the
Python paired-checkpoint service on the direct native mCore. The C TARDIS
coordinator and Android visual activity still use a separate ownership
architecture; applying a PC transaction to their native RAM independently
of the TARDIS ledger would create two canonical owners.

The actual resident coordinator now observes the three reviewed selector
profiles only after each active native frame releases physical input, at
the same boundary where native TARDIS requests are taken. Cartridge SHA,
route, exact callback and coordinates, menu crop and stable field LCD are
checked. Partial decimal tokens wait (R111 race rule); B cancellation
settles over four closed-safe frames; arms expire. A completed valid
request pauses the active native core and bars travel. A conflicting
native route request faults the session. A pending request cannot be
cleared by a caller reusing a token, stepping frames, or issuing a
checkpoint command. Existing visual-only startup and manifest pins are
unchanged: no unreviewed selector cartridge is enabled for travel.

The C/API event contains state, route, profile, generation, token and
magic. The trusted owner can obtain a read-only, copied snapshot only for
the exact currently paused event: EWRAM (0x40000), IWRAM (0x8000),
full Flash (0x20000), and 240×160 RGB. Wrong generation, route, profile,
token, magic, field or geometry rejects before copying. No guest pointer,
arbitrary address writer, resume or mutation method is exposed.
The existing Java VisualSession/JNI layer transports this event and an
internal snapshot copy, and the existing visual activity stops safely
if a PC handoff is blocked. The final unified canonical transaction owner
and native commit/rollback/acknowledgement still need implementation.
In particular, the visual-only six-world app is not a shared-PC release.

## Verified private native test

Actual pinned mGBA core, the **existing** C multi-resident coordinator and
exact Ghost-origin selector SHA `e5e3f303356d606374a723f75e67e4d112ed01f21ea99f9fd7f81ad6b56a1daf`.
A prior R76 native save is read-only; the same explicitly origin-only
diagnostic copy as R111 excludes the foreign Quilava only in that disposable
fixture. A second separately mounted, suspended original ARM-loop mCore
is present to check isolation, not a second donor gameplay claim.

Actual native A/D-pad sequence: open Shared Boxes, B cancel, reopen, enter
111 through digits and Yes. The native token 0xb06f with magic 0xc105
produced READY on route 3, generation 1. The active and dormant full
serialized core state digests remained unchanged through subsequent A and
neutral frame batches. Snapshot Flash equals the original diagnostic seed,
stale generation rejects without modifying output, and no native writes
or ownership commit occurred. The same actual native sequence passed via
the production JNI functions and Java host test on matching JDK 21:
stale rejection, independent snapshot copies, frozen frames, native
cancel/rearm. The optional fixture opener exists only in the test library.
No Android NDK/SDK/device, second donor travel, or live shared-owner
canonical commit has been verified.

## Reproduce privately

Use the exact owner-authorized Ghost original and R76 private receipt.
The helper writes local private fixture copies only, not repository bytes.

```sh
PYTHONPATH=tools python tools/xgba_resident_pc_handoff_fixture.py \
  /private/ghost-original.gba /private/XGBA-R76-native-boxed-private.zip /private/r112-fixture
cmake -S integration/mgba -B build/pc-handoff -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
  -DXGBA_PC_JNI_HOST_TEST=ON
cmake --build build/pc-handoff --target xgba_resident_pc_handoff_native xgba_pc_handoff_jni_test
build/pc-handoff/xgba_resident_pc_handoff_native \
  /private/r112-fixture/origin-selector.private.gba /private/r112-fixture/origin-seed.private.sav
javac -d build/pc-handoff/java android/resident-common/java/org/xgba/visual/VisualSession.java \
  android/resident-common/tests/ResidentPcHandoffNativeTest.java
java -Djava.library.path=build/pc-handoff -cp build/pc-handoff/java \
  org.xgba.visual.ResidentPcHandoffNativeTest \
  /private/r112-fixture/origin-selector.private.gba /private/r112-fixture/origin-seed.private.sav
```

Source-only; no cartridge, private raw snapshot/save, screenshot or audio
is distributed.
