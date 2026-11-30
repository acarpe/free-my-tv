#!/usr/bin/env bash
# The android7 branch: lists every framework call in FreeMyTV.apk that needs more than Android 7.0 (API 24) and
# compares the list with tools/android7-api-baseline.txt, where each one was checked to be guarded (an SDK_INT check,
# a nested class Android 7 never loads, or a try/catch). Run it after ./build.sh. A new line is a call that can crash
# on Android 7: guard it, then take the new list with --update.
#
#   tools/check-android7.sh            # compare with the baseline
#   tools/check-android7.sh --update   # write the current list as the baseline (after reviewing every line)
set -euo pipefail
cd "$(dirname "$0")/.."
sdk="${ANDROID_HOME:?set ANDROID_HOME to the SDK build.sh uses}"
tools="$(ls -d "$sdk"/build-tools/* | sort -V | tail -1)"
apis="$sdk/platforms/android-34/data/api-versions.xml"
[ -f FreeMyTV.apk ] || { echo "No FreeMyTV.apk: run ./build.sh first." >&2; exit 1; }
[ -f "$apis" ] || { echo "No $apis: install platforms;android-34." >&2; exit 1; }

out=out/android7-check
rm -rf "$out"
mkdir -p "$out"
unzip -q -o FreeMyTV.apk 'classes*.dex' -d "$out"
for dex in "$out"/classes*.dex; do "$tools/dexdump" -d "$dex"; done > "$out/dump.txt" 2>/dev/null
python3 -I tools/api_check.py "$out/dump.txt" "$apis" 24 | sed '/^$/d;/methods reference API/d' | sort > "$out/now.txt"

if [ "${1:-}" = --update ]; then
  cp "$out/now.txt" tools/android7-api-baseline.txt
  echo "Baseline updated: $(wc -l < tools/android7-api-baseline.txt | tr -d ' ') methods."
  exit 0
fi
if diff -u tools/android7-api-baseline.txt "$out/now.txt"; then
  echo "Android 7 check passed: no new calls above API 24."
else
  echo "Calls above API 24 changed (lines with +): guard them for Android 7, then run with --update." >&2
  exit 1
fi
