# Try It with Pywui Go

**Pywui Go** is an app for your Android phone. Install it once, and it opens your projects: you scan a code, and
your app is there. No Android Studio, no cable, no APK to build.

::: warning Preview
Pywui Go is new. It was tested on a Pixel 6 with Android 17, from a Mac.
:::

## 1. Install Pywui Go

On the phone, open this link and accept the installation:

**[Download Pywui Go 0.9.0](https://github.com/pywui/pywui/releases/download/demo/pywui-go/v0.9.0/Pywui.Go_0.9.0_aarch64.apk)** (APK, 23 MB)

Do you have PyTauri Go, its old name? It only opens the projects of PyTauri Next: you can uninstall it.

It is not on Google Play, so Android asks if your browser may install apps: say yes.

## 2. Start your app

On your computer, in the folder of your project:

```sh
uv run pywui go
```

A QR code appears in the terminal.

## 3. Scan the code

The phone and the computer must be on the **same Wi-Fi**. In Pywui Go, tap **Scan QR code**. The first time, Android
asks for the camera and for the devices of your network: accept both.

Your app opens. The first time may take a minute: your computer downloads the packages for Android.

## Without a computer set up

[Pywui Studio](https://pywui-hub.vercel.app/studio) writes and runs a Pywui app in the browser. Press **Phone** there,
and scan the code: your app opens in Pywui Go, on any network. What you change follows, and `print()` is in the
console of the studio. This needs Pywui Go 0.9. The app passes through the site, which deletes it a day after your last change.

## Then, change something

Save a file, and the phone follows, as with [`android dev`](android-dev.md#what-happens-when-you-save): the page, the
Python code, `app.toml`, and new packages, even `numpy` or `pillow`. The text of `print()` is in the terminal. An error
is on the red screen of the phone: correct it and save.

In the terminal, `r` starts the app again and `q` stops. The phone then goes back to Pywui Go, which remembers your
app in **Recently opened**. To go back without stopping, close the app from the recent apps, and open Pywui Go again.

## Your project on the home screen

In **Recently opened**, touch the button at the right of your project, then **Add to home screen**. It gets its own icon, with its name:
one touch opens it, without a scan. `pywui go` must be running on the computer.

It is a shortcut of Pywui Go, not an app: it is not in the list of all apps, and it has the permissions of Pywui Go. For a real app, use
[`android dev`](android-dev.md). To remove it, drag it away like any icon.

This needs Pywui Go 0.8 and Android 8. The icon is the one of `bundle.icon` in `app.toml`, from `pywui-cli` 0.16.1; with an older one, it is
the icon of Pywui Go. A project opened with `--usb` has no such button: its address changes each time.

## The phone does not connect

- **The terminal says that the firewall stops the phones.** Do what it says. On a Mac, the official
  [Node.js](https://nodejs.org) avoids the question; the one of Homebrew does not.
- **The Wi-Fi of a hotel, a school or a company** often keeps the devices apart. Use a cable, or share the connection
  of your phone with the computer.
- **You refused the network.** On the phone: **Settings → Apps → Pywui Go → Permissions → Nearby devices**.
- **A VPN on the computer** changes its address. Give the one of the Wi-Fi: `uv run pywui go --host 192.168.1.20`.

### With a cable

```sh
uv run pywui go --usb
```

Pywui Go opens by itself on the phone: tap **Connect**. It needs
[USB debugging](android-install.md#_3-a-phone-or-an-emulator), and `adb`: it comes with Android Studio, or alone in the
[Platform Tools](https://developer.android.com/tools/releases/platform-tools).

## Pywui Go, or `android dev`?

| | Pywui Go | [`android dev`](android-dev.md) |
| --- | --- | --- |
| To install on the computer | nothing more | Android Studio |
| First start | a scan | a build, about 1 min |
| Notifications, camera, GPS, sensors, background | yes | yes |
| [Messages from your server](push.md) | no | yes |
| Your own [Kotlin](android-kotlin.md) code | no | yes |
| Your name, icon and permissions | those of Pywui Go | yours |
| An APK to [share](android-publish.md) | no | `android build` |

Start with Pywui Go. Install [the tools](android-install.md) when you want your own app on the phone.

::: warning Only on a network that you trust
Your code goes to the phone without encryption. And open only your own projects: they all share the permissions and the
storage of Pywui Go.
:::
