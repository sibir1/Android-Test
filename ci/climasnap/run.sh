#!/usr/bin/env bash
set -euo pipefail
mkdir -p results
trap 'adb logcat -d -t 2500 > results/logcat.txt || true; adb exec-out screencap -p > results/final.png || true; adb shell dumpsys activity activities > results/activities.txt || true' EXIT
adb shell getprop ro.build.version.sdk | tr -d '\r' | tee results/api.txt | grep -x 34
adb shell getprop ro.product.cpu.abilist > results/abis.txt
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
adb install -t app.apk | tee results/install.txt
adb shell dumpsys package "$PKG" > results/package.txt
grep -q 'versionCode=154' results/package.txt
adb logcat -c
adb shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 > results/launch.txt
# Wait for a visible activity and the Android WebView devtools target. No app code changes.
for i in $(seq 1 60); do
  pid=$(adb shell pidof "$PKG" | tr -d '\r' | awk '{print $1}' || true)
  if [ -n "$pid" ]; then
    adb forward tcp:9222 "localabstract:webview_devtools_remote_$pid" >/dev/null || true
    if curl -fsS http://127.0.0.1:9222/json/list > results/targets.json 2>/dev/null && grep -q 'webSocketDebuggerUrl' results/targets.json; then break; fi
  fi
  sleep 1
done
adb shell dumpsys activity activities > results/launch-activities.txt
grep -Ei "(topResumedActivity|mResumedActivity).*$PKG" results/launch-activities.txt
adb exec-out screencap -p > results/launch.png
adb shell uiautomator dump /sdcard/window.xml >/dev/null || true
adb exec-out cat /sdcard/window.xml > results/launch.xml || true
if ! grep -q 'webSocketDebuggerUrl' results/targets.json; then
  echo "BLOCKED: debug WebView did not expose a CDP target; only native launch checked." | tee results/report.txt
  exit 1
fi
if [ "$SUITE" = core ]; then
  timeout 360s node ci/climasnap/core.mjs | tee results/report.txt
else
  timeout 420s node ci/climasnap/regression.mjs | tee results/report.txt
fi
