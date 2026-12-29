# Pywui Go

An app to install once on an Android phone, to try your Pywui apps there without the Android
SDK, a cable or a build.

[Download the APK](https://github.com/pywui/pywui/releases/download/demo/pywui-go/v0.9.0/Pywui.Go_0.9.0_aarch64.apk), or read the [guide](https://pywui.vercel.app/guide/android-go).

```sh
uv run pywui go   # in the folder of your app
```

Scan the QR code with Pywui Go. Your changes appear as you save: the page, the Python code,
and new packages of `pyproject.toml`. The logs of the app are in the terminal, its errors on
both screens. When the command ends, or if you close the app, the phone goes back to the list
of your apps.

The phone and the computer must be on the same network. If its firewall stops the phone, `go`
says so. `--host ADDRESS` chooses the address, for instance `10.0.2.2` for an emulator.

Since Android 17, the phone asks once to let Pywui Go reach the devices of the Wi-Fi: accept.

Without Wi-Fi, or on one that keeps its devices apart (hotels, companies):

```sh
uv run pywui go --usb   # a phone on a cable, with USB debugging, and adb
```

## From the studio

[Pywui Studio](https://pywui-hub.vercel.app/studio) runs in a browser and needs no Python on the
computer. Its **Phone** button shows a code too: the site passes the app on to the phone, over
HTTPS, so any network will do. Needs Pywui Go 0.9.

## What it cannot do

- Run your own Kotlin code: use `pywui android dev`.
- Run an app that needs another version of `pywui` than its own.
- Keep apps apart: they share the storage and the permissions of Pywui Go.
- Work on a network that you do not trust, with `pywui go`: the code is sent over HTTP, without encryption. The
  code in the address only keeps the other devices out.
- Be on Google Play as it is: Play forbids apps that download native libraries (numpy...).

## Build it

```sh
npm install
uv sync
uv run pywui android run            # on the device
uv run pywui android build --apk    # an APK to share
```

## How it works

`pywui_go/__init__.py` runs either the home page (`home.py`) or the app that was opened, in a
new process: Python starts only once in each. `client.py` speaks to the server of the command,
[`go.py`](../../python/pywui-cli/src/pywui_cli/go.py), and runs the same code as
`android dev`, which sends it with `adb` instead.
