# Android ARM64 TARDIS diagnostic (separate application; source candidate)

## Audit and scope

Exact XGBA draft `a26c3c610e584dacb66bc4e922fdb33e9829865e` had an R43 Android tester (`org.xgba.tester`): real patched mGBA CPU + JNI, arm64-v8a, SDK35/NDK27, source SHA/bounded sidecar provider, original save API, and touch controls. Its JNI only mounts one core; it has no TARDIS Arm/Take or native destination transaction path. R43 CI is a Linux native execution plus ARM64 APK build, not on-device route validation.

This independent app `org.xgba.tardisdiagnostic` uses the same exact native provider/core code and a new shared C diagnostic. It deliberately does not change, re-sign, or replace the existing tester. It distributes **only two original synthetic ARM7 GBA probe executables**, not H&S, EE, any commercial or third-party ROM, original art, original save or copyrighted game data. No ROM picker, Internet permission, or production save import. This is not the player shell, cross-game roster adapter, or a release.

## What the native diagnostic actually proves

The two guest CPUs read their respective external resource through genuine XGBA MMIO. The host creates a private sparse file of 33,555,008 bytes (offsets `0x02000100`, `0x02000200`, each 64 bytes); it checks both payload SHA values before a destination is armed, and the original provider independently rechecks each guest read. Both ROM identities are authenticated against a compile-time generated manifest. The guest verifies every byte before displaying a green band.

- Wrong source SHA cannot arm; destination readiness requires the exact original fixture and both sidecar digests.
- Actual synthetic native B-button input attempts unready target3 and is refused; no routable request can be consumed.
- Actual synthetic native A-button input makes source route2 request, verifies generation1 and source SHA, consumes it once; reusing generation1 is rejected.
- Only after a guest request passes does the destination core mount. Its separate sidecar is fetched in actual guest code; B again tests rejection, A issues authenticated route7/gen2/its own SHA. The destination request is consumed once.
- Suspended source CPU/PPU/RAM state and LCD SHA remain identical. Source resumes and native R-button input increments guest event marker, producing a new yellow LCD square. It is not a screenshot compositing demonstration.
- Wrong source ROM, wrong destination ROM and corrupt external file are rejected by native negative tests.

Native geometric LCD bands top-to-bottom: world colour, sidecar read (green), unready-target refusal (amber), accepted request (green). A yellow bottom square appears only in resumed source. The host test captures actual guest LCD.

## Reproducible build/test

Use the same pinned patched mGBA as the draft's existing native CI:

```sh
git clone https://github.com/mgba-emu/mgba.git upstream/mgba
git -C upstream/mgba checkout --detach fd9dc5c2cbf234365068855851107e762fc6211b
python3 integration/mgba/apply_core_patch.py upstream/mgba
python3 android/tardis-diagnostic/probe/build.py android/tardis-diagnostic/generated
cmake -S android/tardis-diagnostic/app/src/main/cpp -B build/tardis-diagnostic-host -DCMAKE_BUILD_TYPE=Release
cmake --build build/tardis-diagnostic-host --target xgba_tardis --parallel 2
build/tardis-diagnostic-host/xgba_tardis \
 android/tardis-diagnostic/generated/assets/route-a.gba \
 android/tardis-diagnostic/generated/assets/route-b.gba \
 build/tardis-diagnostic-host/private-sidecar.bin \
 build/tardis-diagnostic-host/source.ppm build/tardis-diagnostic-host/dest.ppm
```

The same CMake project builds the JNI shared library with NDK on Android; it builds the exact shared C source as a native executable on Linux. The module's build asserts the generated identity header is present. No copyrighted source game bundled.

Verified **local Linux** CMake build and real patched mGBA execution:
- `PASS_TARDIS_NATIVE_SYNTHETIC_MMIO_SIDECAR_INPUT_ROUNDTRIP`
- `PASS_TARDIS_SYNTHETIC_REFUSE_WRONG_ROM_AND_BAD_SIDECAR`

A standalone workflow `xgba-android-tardis-diagnostic.yml` runs on manual dispatch or a push changing the diagnostic source on the experimental seven-campaign branch. It builds Linux native and an ARM64-only distinct debug APK, validates its package identity/ABI and signature, and uploads a labelled **diagnostic artifact**, not a release. Its APK is a different package, so the original XGBA signing identity is not needed and no existing app is overwritten. The workflow build has not run in this checkpoint.

On an ARM64 Android device with debugging enabled, install/launch the standalone APK and run the native test manually with the **Run native route test** button, or use:

```sh
bash android/tardis-diagnostic/run-device.sh app-debug.apk new-evidence-directory
```

That script refuses non-ARM64 targets, installs only `org.xgba.tardisdiagnostic`, launches it with autorun, checks process-specific native logcat marker and UI success, and saves genuine device screenshot. It will not uninstall an existing APK on signing conflict; installation will fail clearly. This diagnostic is not the existing package and cannot migrate production saves.

## Limitations and current blocker

This execution environment has neither Android SDK/NDK, Gradle, javac, adb nor Android emulator/device. No alternate connected Android environment was available. No ARM64 APK has been compiled, installed or launched here; no physical-device performance, H&S/EE Android playback, real campaign save persistence or production APK claims. The source build workflow and device script are provided for the next build-and-launch gate. Local Linux native positive/negative testing is real but is not an Android run. Actual Android input is currently automated guest key injection on the device, not a manual touch-controlled production emulator UI.
