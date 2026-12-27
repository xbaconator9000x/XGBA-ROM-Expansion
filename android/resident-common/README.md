# Android common-resident bridge checkpoint (not a release)

This lane cross-builds the actual common XGBA resident coordinator and the patched native mGBA core, not GBA-Recomp. The existing Android test app remains the older two-world private diagnostic; the common seven-world resident host still depends on a CLI and Python transaction process. These libraries are not a seven-world playable APK and do not silently fall back to independent game loads. No ROM, saves, music, game art, private input paths or signing material are included.

The new `libxgba_bundlecheck.so` exports a C ABI and JNI verification entrypoint to check the exact reviewed seven-world mixed resident proof input pairs (routes 1–7, with ROM length and SHA-256 and Flash length and SHA-256). It is purposely read-only and fail-closed. `BundleCheck.java` is the Android-side adapter for app-private copies of SAF owner-selected documents; it has no broad storage permissions or network fetcher. A wrong save/ROM, missing file, symlink, nonregular file, wrong size or unsupported source is rejected. A passed gate is **not** permission to arm the native route; the actual coordinator must revalidate at mount. These pins describe the existing proof that begins in Ghost Grey, not the user's requested future Heart & Soul-led presentation.

## Reproduce

Checkout pinned upstream mGBA at `fd9dc5c2cbf234365068855851107e762fc6211b` into `upstream/mgba`, then apply the repository's source patch:

```sh
python3 integration/mgba/apply_core_patch.py upstream/mgba
ANDROID_NDK_HOME=/path/to/ndk/27.2.12479018 BUILD_DIR=/tmp/xgba-android-proof sh android/resident-common/verify.sh
```

This uses the exact existing two-world build configuration and links three AArch64/Android26 targets: common coordinator CLI, bundle verifier JNI library and existing private journey JNI library. A host-side native test exercises the same verifier with an authored three-byte file and refuses altered identities. The generated Android binaries are developer artifacts only. They are not distributed with the repository. `check_profiles.py` explicitly compares the seven mixed-proof pins with the current C coordinator so new native revisions cannot silently drift from the Android input gate.

## Evidence

On the source checkpoint whose parent is `557556e3039eb5ab8f3fb51ba8f51b2099863dff`:

- Official Android NDK r27c (12479018), Clang 18.0.3, arm64-v8a / min API 26 linked all three native targets. Linux `readelf` confirmed AArch64 ELF, Android `/system/bin/linker64` for the CLI, JNI exports, and only Android system shared-library dependencies (`libm`, `libdl`, `libc`).
- Host build of the same C verifier checked all seven privately supplied, exact native prepared ROM/Flash pairs; wrong regional Flash and wrong regional ROM refused, with all fourteen input SHA-256 values unchanged after checking. Authored test fixture also passed. No new gameplay claims from this loader test.
- No physical Android device or emulator replay, actual APK packaging, Java/Android UI integration, seven-world mobile resident transaction, or Android shared PC/bag/party support has been verified. Next step is replacing the common coordinator's CLI/Python process boundary with a lifecycle-managed in-process transaction API, then wiring Android frame/input/audio and verified Heart & Soul-led travel to it. Do not present the older private two-world UI as the final demo.

## Standalone Android owner-file preflight

This is a separate app (`org.xgba.preflight`), not an upgrade to the older two-world player. It has no network or broad storage permissions. It intentionally cannot launch games. Use Android's document picker for each prepared ROM and matching 128 KiB Flash save. Each selection is bounded by its exact expected size, copied into app-private no-backup storage and checked against the same native profile. Wrong files never replace a verified copy. The final check re-verifies copies; it does not arm travel. Remove imported copies inside the app or by uninstalling.

With a JDK, Gradle 8.9, Android SDK 35, CMake 3.22.1, and NDK r27c installed, prepare the patched mGBA checkout as above, then:

```sh
cd android/resident-common
gradle :app:assembleRelease
```

The resulting release-configuration APK is intentionally unsigned. It is a developer preflight artifact, not an install-ready or playable XGBA release. No ROMs, saves, proprietary assets or keys are packaged.

The host-side import test can be compiled with a plain JDK without the Android SDK:

```sh
out="$(mktemp -d)"
javac -d "$out" app/src/main/java/org/xgba/preflight/ImportFiles.java tests/ImportFilesTest.java
java -cp "$out" org.xgba.preflight.ImportFilesTest
```
