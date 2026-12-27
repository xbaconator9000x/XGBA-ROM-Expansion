#!/usr/bin/env bash
# Standalone transaction test; no prewarm, game assets, or subprocess needed in runtime.
set -euo pipefail
: "${JAVA_HOME:?Set JAVA_HOME to JDK17}"
root=$(cd "$(dirname "$0")/../.." && pwd)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
cd "$root"
sources=(android/resident-common/campaign-native/r51_shared.c android/resident-common/campaign-native/r51_shared_jni.c tools/xgba_resource_mgba_adapter.c)
cc -std=c11 -Wall -Wextra -Werror -O2 -fPIC -shared -I"$JAVA_HOME/include" -I"$JAVA_HOME/include/linux" "${sources[@]}" -o "$out/libxgba_r51_shared.so"
"$JAVA_HOME/bin/javac" --release 17 -d "$out" android/resident-common/campaign-java/org/xgba/persistence/{CampaignStore,R51SharedCheckpoint}.java android/resident-common/tests/R51SharedCheckpointTest.java
"$JAVA_HOME/bin/java" -Djava.library.path="$out" -cp "$out" org.xgba.persistence.R51SharedCheckpointTest "$@"
if [[ -n "${ANDROID_NDK_HOME:-}" ]]; then
 bin="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin"
 "$bin/aarch64-linux-android26-clang" -std=c11 -Wall -Wextra -Werror -O2 -fPIC -shared -Wl,-z,max-page-size=16384 "${sources[@]}" -o "$out/libxgba_r51_shared-android.so"
 "$bin/llvm-readelf" -h "$out/libxgba_r51_shared-android.so" | grep 'Machine:.*AArch64'
 "$bin/llvm-readelf" -lW "$out/libxgba_r51_shared-android.so" | awk '$1=="LOAD" {n++; if($NF!="0x4000")exit 1}END{if(!n)exit 1}'
 "$bin/llvm-readelf" --dyn-syms --wide "$out/libxgba_r51_shared-android.so" | grep 'Java_org_xgba_persistence_R51SharedCheckpoint_nativeStage$'
 "$bin/llvm-readelf" -d "$out/libxgba_r51_shared-android.so" | grep NEEDED
 echo PASS_R51_NATIVE_JNI_ANDROID26_ARM64_LINK_16K_ALIGNMENT
fi
