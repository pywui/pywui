#!/usr/bin/env bash
# Run on the emulator by android.yml, in the test project: the app, then what Android does to it.
set -euo pipefail
app=com.example.app
log() { adb logcat -d -v brief python:V pywui:V AndroidRuntime:E '*:S' | grep -v 'avc:'; }
wait_for() { # wait_for SECONDS TEXT
  for _ in $(seq "$1"); do log | grep -q "$2" && return; sleep 1; done
  echo "::error::not in the logs after $1 s: $2"
  return 1
}
finish() {
  log | tee log.txt
  adb logcat -d -b crash | tail -60
  adb logcat -d -v time > full.txt
  adb exec-out screencap -p > screen.png
}
trap finish EXIT
start() { adb shell am start -n $app/pywui.host.MainActivity; }

adb shell pm grant $app android.permission.POST_NOTIFICATIONS
adb logcat -c
adb shell am force-stop $app
start
wait_for 60 "the page is ready"
wait_for 60 "e2e: message 1" # from the process of the service to the app

# the user removes the app from the recent ones: the service goes on, alone
task=$(adb shell am stack list | grep "$app/" | grep -oE 'taskId=[0-9]+' | head -1 | cut -d= -f2)
adb shell input keyevent HOME
adb shell am stack remove "$task"
wait_for 60 "e2e: the service is over"

# opened again, then the style of the bars: Android creates the activity a second time
adb logcat -c
start
wait_for 60 "the page is ready"
adb logcat -c
adb shell cmd overlay enable --user 0 com.android.internal.systemui.navbar.threebutton
wait_for 60 "the page is ready"
adb shell pidof $app

if log | grep -E "failed|Traceback|FATAL"; then exit 1; fi

# the phone restarts, and nobody opens the app: its periodic task is still planned, and runs
adb reboot
adb wait-for-device
until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ]; do sleep 2; done
# Android may start its processes already, for the task: not its window
adb shell ps -A -o PID,ARGS | grep "$app" || true
adb logcat -d -s ActivityManager | grep "$app" || true
job=""
for _ in $(seq 60); do
  job=$(adb shell dumpsys jobscheduler | grep "JOB #.*$app/pywui.background" | grep -oE '/-?[0-9]+:' | head -1 | tr -d '/:') || true
  [ -n "$job" ] && break
  sleep 2
done
echo "after the restart: job $job"
adb shell cmd jobscheduler run -f $app "$job"
wait_for 90 "e2e: beat"
if log | grep "the page is ready"; then echo "::error::the window opened by itself"; exit 1; fi

if log | grep -E "failed|Traceback|FATAL"; then exit 1; fi
echo "e2e: OK"
