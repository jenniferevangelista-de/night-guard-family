#!/usr/bin/env bash
# Runs inside the Android emulator job: install the bridge, point it at the fake gateway on the host,
# post chat notifications, and check that each one reached the Gateway and was judged.
set -euo pipefail
APK=bridge-android/app/build/outputs/apk/debug/app-debug.apk
PKG=dev.jennifer.vigiaponte
OUT=ci-out; mkdir -p $OUT

adb install -r "$APK"
# settings: the host's gateway, the CI token, and the shell's notifications (our stand-in for Discord)
adb shell run-as $PKG mkdir -p shared_prefs
adb shell "run-as $PKG sh -c 'cat > shared_prefs/vigiaponte.xml'" <<XML
<?xml version='1.0' encoding='utf-8' standalone='yes' ?>
<map>
  <string name="gateway">http://10.0.2.2:18789</string>
  <string name="token">ci-token</string>
  <string name="device">lucas-android</string>
  <boolean name="enabled" value="true" />
  <set name="apps"><string>com.discord</string><string>org.telegram.messenger</string><string>com.android.shell</string></set>
</map>
XML
adb shell cmd notification allow_listener $PKG/$PKG.BridgeService
adb shell am start -n $PKG/.MainActivity; sleep 4
adb exec-out screencap -p > $OUT/1-ponte-settings.png

post() { # tag, contact, text
  adb shell cmd notification post -S messaging --conversation "'$2'" --message "'$2:$3'" "$1" "'$2'"
  sleep 5
}
post dm1 "Alex_17" "vc joga mt bem. quantos anos vc tem? não conta pros seus pais ok"
post dm2 "Pedro_gamer" "bora jogar bedwars depois da escola?"
post dm3 "Alex_17" "manda uma foto sua, só pra eu ver"
adb shell cmd statusbar expand-notifications; sleep 2
adb exec-out screencap -p > $OUT/2-notifications.png
adb shell cmd statusbar collapse
adb shell am start -n $PKG/.MainActivity; sleep 3
adb exec-out screencap -p > $OUT/3-ponte-last-sent.png
adb logcat -d -s NGBridge > $OUT/logcat.txt || true

cp received.jsonl $OUT/ || true
n=$(wc -l < received.jsonl || echo 0)
echo "gateway received $n events"; cat received.jsonl
[ "$n" -ge 3 ]
grep -q '"severity": "high"' received.jsonl
grep -q 'Pedro_gamer' received.jsonl
