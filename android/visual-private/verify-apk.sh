#!/usr/bin/env bash
# Inspect an isolated developer APK without an Android device or game files.
set -euo pipefail
apk=$(realpath "$1")
: "${ANDROID_HOME:?Set ANDROID_HOME}"
: "${ANDROID_NDK_HOME:?Set ANDROID_NDK_HOME}"
BT="$ANDROID_HOME/build-tools/35.0.0"
READELF="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-readelf"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
"$BT/aapt" dump badging "$apk" | tee "$work/badging"
grep -q "package: name='org.xgba.visual'" "$work/badging"
grep -q "sdkVersion:'26'" "$work/badging"
grep -q "native-code: 'arm64-v8a'" "$work/badging"
"$BT/zipalign" -c -P 16 -v 4 "$apk" > "$work/zipalign"
tail -1 "$work/zipalign"
python3 - "$apk" <<'PY'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    names=z.namelist()
    libs=[n for n in names if n.startswith('lib/') and n.endswith('.so')]
    assert libs == ['lib/arm64-v8a/libxgba_visual.so'], libs
    assert z.getinfo(libs[0]).compress_type == zipfile.ZIP_STORED
    assert 'classes.dex' in names
    assert not any(n.startswith('assets/') or n.lower().endswith(('.gba','.sav','.srm','.wav','.mp3','.ogg','.flac','.nds','.3ds')) for n in names), names
    assert z.testzip() is None
PY
unzip -p "$apk" lib/arm64-v8a/libxgba_visual.so > "$work/lib.so"
"$READELF" -h "$work/lib.so" | grep 'Machine:.*AArch64'
"$READELF" -d "$work/lib.so" | grep NEEDED
"$READELF" -lW "$work/lib.so" | awk '$1=="LOAD" {n++; if($NF!="0x4000" && $NF!="0x8000" && $NF!="0x10000") exit 1} END{if(!n) exit 1}'
"$READELF" --dyn-syms --wide "$work/lib.so" > "$work/symbols"
for name in expectedSize verifyInput openNative stepNative closeNative; do
  grep -q "Java_org_xgba_visual_VisualSession_${name}$" "$work/symbols"
done
sha256sum "$apk"
wc -c < "$apk"
echo PASS_VISUAL_ARM64_APK_PACKAGE_ONLY
