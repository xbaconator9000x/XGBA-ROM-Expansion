#!/usr/bin/env bash
# Explicit diagnostic-only install and launch; never touches the existing XGBA app.
set -euo pipefail
APK=${1:?path to distinct diagnostic APK}
OUT=${2:?new output directory}
PKG=org.xgba.tardisdiagnostic
ABI=$(adb shell getprop ro.product.cpu.abilist | tr -d '\r')
case "$ABI" in *arm64-v8a*) ;; *) echo "ARM64 target required, found $ABI" >&2; exit 2;; esac
mkdir "$OUT"
adb install -r "$APK" | tee "$OUT/install.txt"
grep -q '^Success' "$OUT/install.txt"
adb shell am force-stop "$PKG"
adb shell am start -W -n "$PKG/.MainActivity" --ez autorun true | tee "$OUT/launch.txt"
for tries in $(seq 1 90); do
    pid=$(adb shell pidof "$PKG" | tr -d '\r' | awk '{print $1}')
    if [[ -n "$pid" ]]; then
        adb logcat -d --pid="$pid" -s XGBA_TARDIS_DIAG:I '*:S' >"$OUT/logcat.txt"
        if grep -q 'PASS_TARDIS_NATIVE_SYNTHETIC_MMIO_SIDECAR_INPUT_ROUNDTRIP' "$OUT/logcat.txt"; then
            adb exec-out screencap -p >"$OUT/diagnostic.png"
            adb shell uiautomator dump /sdcard/xgba-tardis-diagnostic.xml >/dev/null
            adb exec-out cat /sdcard/xgba-tardis-diagnostic.xml >"$OUT/ui.xml"
            adb shell rm /sdcard/xgba-tardis-diagnostic.xml
            grep -q 'authenticated outbound and return' "$OUT/ui.xml"
            adb shell getprop ro.product.cpu.abilist >"$OUT/abi.txt"
            echo PASS_ARM64_ANDROID_APP_LAUNCH_AND_NATIVE_TARDIS_ROUTE
            exit 0
        fi
    fi
    sleep 1
done
echo "No native success marker after 90s; inspect diagnostic log." >&2
exit 1
