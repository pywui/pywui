# Stability

What you can count on today, before version 1.0.

## Where it runs

| System | Level | Tested |
|---|---|---|
| macOS 11+ (Apple silicon, Intel), Windows 10 and 11, Linux with WebKitGTK 4.1 | **Stable** | On every change: an app is built, installed, used, and updates itself |
| Android 7+ | **Beta** | On every change, in an emulator with Android 14: hot reload, a service, a restart of the phone. By hand on a Pixel 6 with Android 17 |
| iPhone and iPad, iOS 15+ | **Preview** | In the simulators of iOS 18 and 26 only |
| [Pywui Go](android-go.md) | **Preview** | By hand on a Pixel 6 |

The camera, the microphone and the scanner **on computers** are new in `pywui` 0.12: our tests use simulated devices, on macOS, Windows and
Ubuntu. They were not tried with real webcams yet.

- **Stable**: for your users.
- **Beta**: for your users too, after a test on your own phones. The names follow the promise below.
- **Preview**: to try. We know that parts were never used on a real device.

::: tip Do you have an iPhone?
Pywui was never tested on a real one: the camera, the sensors, Face ID, the background, and the signature of Apple. If you try it,
[tell us](https://github.com/pywui/pywui/issues) what works and what does not. It is what iOS needs to become a beta.
:::

## What does not change

The names in the [Python reference](/reference/python/pywui), in `pywui/...` of the npm package, the commands of the
[CLI](../reference/cli.md), and the keys of [`app.toml` and `[tool.pywui]`](../reference/config.md) follow one rule:

**Nothing is renamed or removed at once.** The old name goes on working in the next minor version (0.12, 0.13...), with a
`DeprecationWarning` that gives the new one. The [changelog](https://github.com/pywui/pywui/blob/main/python/pywui/CHANGELOG.md) lists
them. Our tests compare each change with the last release, and refuse one that would break your code.

Fixes come in patch versions (0.11.1), and can be installed without reading anything: `uv lock --upgrade`.

Three things are outside the promise:

- a name that starts with `_`, and what is in `pywui.ext_mod`;
- what comes from Tauri as it is: `pywui_core.ffi`, and the `pywui/...` modules that only pass on a plugin of Tauri. They follow Tauri 2;
- the files that Pywui generates: `src/client/`, `src-android/.pywui/`, `src-ios/.pywui/`.

## Your users' data

- An [update](../distribute/updates.md) keeps the data folder of the app. It is chosen by the `identifier` of `app.toml`: do not change it once
  the app is published.
- Two keys cannot be made again: the one of the updates, and [the one of Android](android-publish.md#your-key). Keep a copy of `~/.pywui/`
  outside your computer.

## Before 1.0

1. Several weeks on real Android phones without a lost task.
2. The iPhone tested on real devices, or left out of the promise of 1.0.
3. No rename needed for one whole minor version.
