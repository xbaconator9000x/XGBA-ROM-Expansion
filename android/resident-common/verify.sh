#!/bin/sh
# Builds actual patched mGBA + JNI and common coordinator on Android ABI.
# No game ROM, saves, SDK secrets or signing keys are needed or shipped.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH= cd -- "$here/../.." && pwd)
: "${ANDROID_NDK_HOME:?Path to official Android NDK 27.2.12479018 required}"
: "${BUILD_DIR:?Private working directory for build output required}"
CMAKE_BIN=${CMAKE_BIN:-cmake}
[ "$(git -C "$root/upstream/mgba" rev-parse HEAD)" = fd9dc5c2cbf234365068855851107e762fc6211b ]
grep -q 'Pkg.Revision = 27.2.12479018' "$ANDROID_NDK_HOME/source.properties"
python3 "$here/check_profiles.py"
"$CMAKE_BIN" -S "$here" -B "$BUILD_DIR/host" -DCMAKE_BUILD_TYPE=Release
"$CMAKE_BIN" --build "$BUILD_DIR/host" --target xgba_bundlecheck_test --parallel 2
printf abc > "$BUILD_DIR/fixture.bin"
"$BUILD_DIR/host/xgba_bundlecheck_test" "$BUILD_DIR/fixture.bin"
"$CMAKE_BIN" -S "$here" -B "$BUILD_DIR/android-arm64" -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=26
"$CMAKE_BIN" --build "$BUILD_DIR/android-arm64" --target xgba_common_coordinator xgba_bundlecheck xgba_tardis --parallel 2
for elf in "$BUILD_DIR/android-arm64/xgba_common_coordinator" "$BUILD_DIR/android-arm64/libxgba_bundlecheck.so" "$BUILD_DIR/android-arm64/existing-android/libxgba_tardis.so"; do
  readelf -h "$elf" | grep -q AArch64
  sha256sum "$elf"
done
readelf -Ws "$BUILD_DIR/android-arm64/libxgba_bundlecheck.so" | grep -q Java_org_xgba_tardisprivate_BundleCheck_verifySlot
readelf -Ws "$BUILD_DIR/android-arm64/existing-android/libxgba_tardis.so" | grep -q Java_org_xgba_tardisprivate_MainActivity_nativeOpen
echo PASS_ANDROID_ARM64_EXACT_CORE_COMMON_LINK_AND_INPUT_JNI
