#!/bin/bash
# build-release.sh <output.apk> - test, build, sign and check the release APK.
#   needs: JAVA_HOME, ANDROID_HOME, and KALKULATOR_SIGNING: a folder with release.p12,
#   password and certificate-sha256 (default ~/.config/kalkulator-release, never in the repo)
set -euo pipefail
OUT=$(realpath -m "$1")
SIGNING=${KALKULATOR_SIGNING:-$HOME/.config/kalkulator-release}
TOOLS=$ANDROID_HOME/build-tools/36.0.0
cd "$(dirname "$(readlink -f "$0")")"
[ ! -e "$OUT" ] || { echo "already exists: $OUT"; exit 1; }
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT

bash ./gradlew --no-daemon --console=plain --max-workers=4 \
  testDebugUnitTest lintDebug assembleRelease

"$TOOLS/zipalign" -P 16 -f 4 app/build/outputs/apk/release/app-release-unsigned.apk "$WORK/app.apk"
"$TOOLS/apksigner" sign --ks "$SIGNING/release.p12" --ks-key-alias kalkulator \
  --ks-pass "file:$SIGNING/password" "$WORK/app.apk"

"$TOOLS/zipalign" -P 16 -c 4 "$WORK/app.apk"
"$TOOLS/apksigner" verify --print-certs "$WORK/app.apk" > "$WORK/certificate"
grep -q "SHA-256 digest: $(cat "$SIGNING/certificate-sha256")" "$WORK/certificate" \
  || { echo "wrong certificate"; exit 1; }
"$TOOLS/aapt2" dump badging "$WORK/app.apk" > "$WORK/badging"
head -1 "$WORK/badging"
if grep -q "android.permission.INTERNET" "$WORK/badging"; then echo "INTERNET permission"; exit 1; fi
if grep -q "application-debuggable" "$WORK/badging"; then echo "debuggable"; exit 1; fi
mkdir -p "$(dirname "$OUT")"
mv "$WORK/app.apk" "$OUT"
chmod 644 "$OUT"
ls -l "$OUT"
