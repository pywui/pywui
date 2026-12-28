# pywui

## [Unreleased]

## [0.16.0]

### Security

- On a Mac, the executable of an app built with the CLI 0.16 only runs the app: it no longer takes the options of Python, nor its `PYTHON...` variables. Build your app again and send an update.
- On every computer, the packages that the user installed for their own Python are no longer loaded in the app (CLI 0.16).
- The tools that `pywui` downloads to build an app are checked against a fixed checksum (CLI 0.16).

### Added

- `pywui.notifications` on macOS and Linux: `actions`, `opened()`, `image`, `important`, `cancel()`. On every computer, `at=`: even if the app is closed on a Mac, while it is open elsewhere.
- **`pywui.push`, messages from your server** on Android (Firebase) and iPhone (Apple), even when the app is closed. Needs the CLI 0.16. [Guide](https://pywui.vercel.app/guide/push)
- `pywui.biometric` on a Mac: Touch ID, or the password of the session.
- `pywui.location` on a Mac (built app) and on Linux (GeoClue).
- `pywui.device.share()` on a Mac.
- In the CLI 0.16: [`pywui audit`](https://pywui.vercel.app/reference/cli#audit) checks the security of a project, and [`protect`](https://pywui.vercel.app/distribute/#protect-your-code) compiles the modules that you choose to machine code.
- `[plugins.keyring]` takes `page`: `false` keeps the secrets in Python, `true` gives them to the page too.

### Deprecated

- `[plugins.keyring]` without `page`: the page still reads the secrets, with a warning. Write `page = true` if it needs them.

## [0.15.0]

**Take `pywui` and `pywui-cli` 0.15 together**: with an older CLI, a `.deb` does not update itself any more.

### Security

- Tauri 2.13 in the place of 2.8, `zip` 9, and newer versions of the other Rust packages: they fix known vulnerabilities. Build your app again and send an update.

### Fixed

- A `.deb` made with this version still updates itself (CLI 0.15.0).

### Internal

- The Rust crates `pywui`, `pywui-core` and `pywui-ipc` 0.11.0 need Rust 1.92, the one of Tauri.

## [0.14.0]

### Added

- **`pywui.splash`, a splash screen** on Android, iPhone, macOS, Windows and Linux, with `[plugins.splash]` in `app.toml`: from the touch on the icon until the page is drawn, with your image and your colors, others in dark mode. Python and the page show it again when they want: `splash.during("Loading")`, `splash.step("Almost there", 0.8)`, `import { splash } from "pywui"` (npm `pywui` 0.12.0, CLI 0.14.0). [Guide](https://pywui.vercel.app/guide/splash)

## [0.13.0]

### Security

- The page can no longer reach a file outside of the app with the plugin `sql`: `ATTACH` and `VACUUM INTO` are for Python (`pywui-core` 0.11.1).
- `[plugins.files]`, and `[plugins.audio]` on a computer, no longer let the page load pictures and sounds from any site.
- A plugin is given to the windows that can call Python, no longer to all of them.
- Phone builds take the versions of `uv.lock` and check their files: another index cannot replace a package (CLI 0.13.0).

### Changed

- **An app with several windows**: one that uses a plugin must be in a capability with `pywui:default`, like those that call Python: `windows = ["main", "settings"]` in `capabilities/default.toml`.
- **`pywui.audio` on a computer, for a sound of the internet**: add its site to the `csp` of `app.toml`, `media-src 'self' https://radio.example.com`. Files need nothing, and phones neither.
- **Packages of a phone**: the version of `uv.lock`, when it has a build for phones; `uv lock --upgrade` for newer ones.
- The typed client of the page is `src/client/py.ts`, and no longer `apiClient.ts`: `import * as py from "./client/py"`, then `await py.greet({ name })`. It calls Python in the app, not a web API. A project that has `apiClient.ts` goes on: the file then gives what is in `py.ts` (CLI 0.12.5).

### Fixed

- `pywui dev`, started by an editor or a script on Windows, no longer stops at the first restart (CLI 0.13.0).
- Android and iPhone builds go on when pypi.flet.dev, or another of the `index-urls`, does not answer: the CLI leaves it out, and finds `pydantic-core` in our own copy, updated every day (CLI 0.12.1).
- A package in Rust that has no wheel can be compiled for iPhone, and for Android on a computer without the command `python3.14` (CLI 0.12.2).
- When the connection fails during a phone build, the CLI says so, instead of only that a package does not exist (CLI 0.12.3).
- `onnxruntime` of pypi.flet.dev starts on Android: its native file had a name that Python does not look for (CLI 0.12.1).
- A built app with OpenCV starts on a computer: the CLI had removed a file that `cv2` reads (CLI 0.12.2).
- `pywui dev` writes the TypeScript client again when a `.py` file and `app.toml` are saved together: the page said that a new command is not a function (CLI 0.12.4).
- `pywui release` says what to do when the project is not in git (CLI 0.12.4).

## [0.12.0]

### Added

- **`pywui.audio` on computers**: the same code plays on macOS, Windows and Linux.
- **`files.page_url(path)`**: the address of a video, a sound or a picture of the disk, for the page. On every system, with nothing to allow in `app.toml`.
- **`pywui.microphone`, `pywui.camera` and `pywui.scanner` on computers**, with the same code: macOS, Windows and Linux. The scanner needs `pywui[scanner]` there.
- **The camera in your own page**, on every system: `getUserMedia` works on Linux too, and on Android with `[plugins.camera] page = true` (CLI).

### Fixed

- `set_orientation("auto")` on an iPhone turns the page back at once, no longer when the phone moves.
- `pywui.testing.invoke` gives `bytes` to a command as they are.

## [0.11.1]

### Changed

- On Android, the bars at the top and at the bottom take the background of the page, and follow it when it changes. `backgroundColor` in `app.toml` and `setBars()` still win. Before, they were white or black without them.

### Fixed

- `pywui.scanner` on Android: the camera goes under the bars again, they were black in 0.11.0.

## [0.11.0]

### Added

- **`pywui.documents`**, with `[plugins.documents] extensions = ["csv"]`: the files that the user opens with the app, by a double click or *Open with*, on computers.
- **`pywui.files`**, with `[plugins.files]`: `save()` puts a file where the user finds it (Downloads, or the app Files of an iPhone), and `show()` opens it. `pick()` lets the user choose pictures, videos or files.
- **`pywui.scanner`**, with `[plugins.scanner]`: reads QR codes and bar codes with the camera of the phone.
- **`pywui.links`**: `[plugins.deep-link] schemes = ["my-app"]` is now enough for `my-app://` links to open the app, on every system.
- **`keyring` on phones**: the Keychain of an iPhone, the Keystore of Android. And `pywui.keyring.get()`, `set()`, `delete()` from Python.
- **`pywui.microphone`**, with `[plugins.microphone]`: records a sound on a phone.
- **`pywui.share_target`**, with `[plugins.share-target]`: the app is in the share sheet of the phone, and receives pictures, files and texts.
- **`pywui.audio`**, with `[plugins.audio]`: music and podcasts on a phone, with the screen off, the lock screen and the buttons of the headsets.
- **`screen` on an iPhone**: the text of the status bar, fullscreen and orientation, from Python and from the page.

### Fixed

- **An app built with Python 3.15 starts** (CLI): it stopped at once, on every system. Build it again with this version.
- The menu entry of a `.deb` and of a `.rpm` has the full path of the app: another program with its name could start instead (CLI).
- An app on Windows and Linux starts when the system gives it a link (`coins://...`) or a document, in `sys.argv[1]` (CLI).
- `checkForUpdate()` (npm) asks for the file that fits the way the app was installed: an app of the `.deb` failed to update, and one of the `.msi` was installed a second time.
- An update on Windows (CLI): it is installed in the folder that the user chose, waits until the app is closed instead of 2 seconds, removes the files of the old version, and does not make again the deleted shortcuts.
- `pywui build` on macOS tries the disk image again when `hdiutil` says "Resource busy", and shows its error (CLI).

## [0.10.2]

### Added

- **`pywui ci`** (CLI 0.10.3): writes the GitHub or GitLab file that builds the app for macOS, Windows, Linux and Android when a version is tagged, and puts the installers in a release. `pywui new --ci github` too.
- **`pywui release patch`** (CLI 0.10.3): writes the next version, commits, tags and pushes. `pywui ci secrets` sends the signing keys to the repository.

- **`get_platform()`, `is_mobile()`, `is_desktop()`** in `pywui`, and `getPlatform`, `isMobile`, `isDesktop` in the npm package.

### Fixed

- `pywui.tray` and `pywui.menu` can be imported on a phone: the app no longer stops at its start. Using them there says that they only exist on a computer.
- The TypeScript client: a docstring with `*/`, a command named like a word of JavaScript (`delete` → `delete_`), and two commands that get the same name (now an error).

### Changed

- **The TypeScript client is stable**: `Commands.experimental_gen_ts` is now `Commands.gen_ts`, and `Commands()` records the types by default. The old names still work, with a `DeprecationWarning`.
- New projects (CLI 0.10.3) look like an app of the phone: grouped lists, large titles and a tab bar on an iPhone, Material 3 on Android.

## [0.10.1]

### Added

- **Error reports**: `[plugins.reports]` keeps the errors of the app on the device: Python, the page (`pywui/reports`), and native crashes on computers. Nothing is sent. New projects have it.

### Fixed

- A page that still has the npm package `pytauri-next` can call Python: the bridge answers to both names.
- `log` on an iPhone writes in a folder that exists there.

## [0.9.22]

### Added

- **`pytauri_wheel.screen`**, and `pytauri-next/screen` for the page (npm 0.4.0): the color of the bars of Android, fullscreen and orientation, while the app runs. Nothing to enable.

### Fixed

- **Android**: `camera` works in an app that declares the permission of the camera.

## [0.9.21]

### Fixed

- **Android**: the bars of the system follow the dark mode when it changes while the app is open.

## [0.9.20]

### Added

- **iOS**: wheels for iPhones and simulators, for `pytauri-next ios` (CLI 0.9.13). No Rust: only Xcode.
- `pytauri_wheel.mobile`: `IS_IOS`, `IS_MOBILE`, and `MobilePlugin`, for plugins in Kotlin and in Swift.
  `pytauri_wheel.android` still works.
- `notifications`, `device`, `sensors`, `location`, `camera`, `biometric` and `background` work on iPhones.

### Changed

- An app that cannot start shows the lines of its own code only.

## [0.9.19]

### Changed

- Android: the Kotlin side comes compiled (`.aar`), and no longer as sources that each app compiles:
  `src-android/.pytauri/` goes from several MB to some hundred KB. Needs `pytauri-next-cli` 0.9.12:
  update both.

## [0.9.18]

### Added

- `pytauri_wheel.background`: services and periodic tasks that go on when the Android app is closed, in
  a Python process of their own.
- `pytauri_wheel.notifications`, `device`, `sensors`, `location`, `camera`, `biometric`: see
  [Phone Features](https://pytauri-next.vercel.app/guide/phone).
- Android: an error of Python at the start is shown, instead of an empty window.
- A red screen over the app for the errors, in `pytauri-next dev` and `android dev`.
- `data_dir()`: the directory for the files of the app, the same in its background tasks.

### Changed

- BREAKING (Android, experimental): Kotlin plugins extend `pytauri.Plugin`, and no longer use Tauri's
  classes. Commands return their answer, and do not run on the main thread.
- BREAKING (Android, experimental): `AndroidPlugin.call(on_event=)` is replaced by `stream()` and
  `listen()`; `request_permission()` takes the names of Android.
- `pytauri-next dev` (needs pytauri-next-cli 0.9.11): a hot reload reaches the modules that import what
  changed, keeps the state of the others, and restarts the background tasks; the app no longer sleeps
  behind the editor on macOS.
- Android: Back leaves the app running; the page is ready about 15% sooner.

### Fixed

- Android: the link or the button that opens the app was lost if the app had to start again.

## [0.9.17]

### Added

- Android wheels (arm64, x86_64): they hold the native side of the apps, already built, so that
  `pytauri-next android` needs neither Rust nor the NDK. The desktop-only plugins (autostart,
  global-shortcut, positioner, single-instance, updater, window-state) are not in them, and
  `app.toml` ignores them there.
- `pytauri_wheel.android`: `AndroidPlugin`, to call Kotlin plugins from Python (camera, sensors...).

## [0.9.16]

### Added

- Sidecars (`bundle.externalBin`), like Tauri: programs shipped with the app, found at run time.

## [0.9.14]

### Added

- A warning names the windows of `app.toml` that no capability lets call Python (their calls would be refused without a message).
- `[commands.windows]` in `app.toml`: the Python commands each window may call (fnmatch patterns, `"*"` for the other windows); a refused call is rejected before the command runs. Windows not listed call every command.

### Fixed

- Setting a Content Security Policy (`app.security.csp`) aborted the app at start: the file server of the wheel did not implement `csp_hashes`.

## [0.9.13]

### Added

- The `asset:` protocol (`convertFileSrc()` in the frontend): an app that enables `[app.security.assetProtocol]` with a `scope` in `app.toml` can show files of those directories in its page. It stays off otherwise.

## [0.9.12]

### Fixed

- A restart requested from inside a command (`app_handle.request_restart()`) now runs the cleanup (tasks cancelled, `lifespan` closed) before the app relaunches, instead of skipping it after a 6 s deadline (`pytauri-next-core` 0.9.4).

## [0.9.11]

### Added

- `run(lifespan=...)`: an async context manager entered before the app starts (before any command and background task) and exited when it closes, after the background tasks; its cleanup can `await`. An error on entering it is raised by `run()`.
- In `pytauri-next dev`, a warning names the line that blocks the event loop for more than 0.25 s (blocking code in an `async def`).

### Fixed

- The app never hangs on exit: a background task that ignores its cancellation, or a `def` command still running, is abandoned after `shutdown_timeout` with a warning.
- The app did not exit when a command was running at shutdown.
- SIGINT (Ctrl+C), SIGTERM and SIGHUP exit cleanly (tasks cancelled, `lifespan` closed) with `128 +` the signal; Ctrl+C did nothing and SIGTERM killed the app without cleanup.
- A restart (`relaunch()` after an update, `request_restart()`) stops the tasks and closes `lifespan` before the app is relaunched.

## [0.9.10]

### Added

- `[plugins.single-instance]` in `app.toml`: launching the app again focuses it and emits `second-instance` with `{args, cwd}`.
- `Commands.event(name)`: declare an event's payload model, typed by `pytauri-next gen-ts` (`events.ts`).

### Fixed

- The app no longer hangs when it exits while a command is running (e.g. `app_handle.exit()` from a command): running commands and background tasks are cancelled first.
- `run()` returns the code given to `exit()` (Tauri's `run_return` returned 0 on macOS).
- An exception in `run()`'s `setup` exits with code 1 and a traceback, instead of aborting.
- An exception in a Python event handler (listener, window/menu/tray event, dialog callback) is printed and the app keeps running, instead of aborting.

## [0.9.8]

### Added

- One import for an app: `from pytauri_wheel import Commands, run, AppHandle, Emitter, Channel, ...` (loaded on first use, so `pytauri_wheel` still never imports `pytauri` eagerly).
- `Commands()`: the app's commands; finds `app.toml` next to the module creating it, adds the commands of its Python plugins and keeps its native plugins; records the types for the TypeScript client.
- `run(commands, background=[...], setup=...)`: runs the app; background tasks share the commands' event loop, are cancelled when the app closes (one failing does not stop the others) and awaited for up to `shutdown_timeout` seconds.

### Changed

- Depends on `pytauri-next >= 0.9.8`: apps only need `pytauri-next-wheel` as dependency.

## [0.9.7]

### Changed

- `context_factory` raises a clear `FileNotFoundError` when the built frontend (`build.frontendDist`) has no `index.html`, instead of the app failing with "asset not found: index.html".

## [0.9.6]

0.9.5 was tagged but not published; its changes are part of 0.9.6.

### Added

- Python plugins whose factory takes `app_config` receive the app config (e.g. for its `identifier`).
- `plugins(app_dir, commands)`: `[plugins.<name>]` tables of `app.toml` also enable Python plugins, i.e. the `pytauri_next.plugins` entry points (`store`, `sql` and plugins published on PyPI). Each is created with its table as keyword arguments and installed into `commands`; built-in plugins are still returned for `builder.build(plugins=...)`.

## [0.9.4]

### Added

- `app.toml`: the app config, next to `capabilities/`. Without `tauri.conf.json` / `Tauri.toml`, `context_factory` reads it (requires `tomli` on Python 3.10).
- Built-in plugins enabled from `app.toml`: each `[plugins.<name>]` table enables one (its keys configure it) and grants its `<name>:default` permissions to every window. `pytauri_wheel.lib.plugins(app_dir)` returns them for `builder.build(plugins=...)`.

## [0.9.3]

### Fixed

- The size settings of 0.9.2 now apply to the published wheels, which are built from the sdist, outside the workspace `Cargo.toml` (`setup.py` sets `CARGO_PROFILE_RELEASE_*`).

## [0.9.2]

### Changed

- Smaller extension module, as it ships in every app: release builds use `lto = true`, `codegen-units = 1`, `opt-level = "s"` and `strip = true` (macOS arm64: 31 MB -> 13 MB).

## [0.9.1]

### Changed

- Build one `abi3` wheel per platform (`cp310-abi3`, CPython >= 3.10) instead of one wheel per Python version: 6 builds per release instead of 28, and new Python versions work without a new release.
- Wheels target macOS 11.0 (`macosx_11_0_*`) and use `manylinux_{glibc}_*` tags on Linux.

### Removed

- Python 3.9 wheels (end of life since October 2025). On Python 3.9, `pytauri-next-wheel` 0.9.0 still installs.

## [0.9.0]

### Changed

- chore(deps): bump `pyo3` to `0.29` (fixes GHSA-36hh-v3qg-5jq4).

## [0.8.0]

### Highlights

#### Support `dict` as input for `context_factory(tauri_config)`

> - [#262](https://github.com/pytauri/pytauri/pull/262) - feat: support json `str | bytes` or `dict` as input for `tauri::Config`.

You can now provide a JSON `str`, `bytes`, or a `dict` as the input to `context_factory(tauri_config)`. If a `str` or `bytes` is provided, it will be deserialized into a JSON object.

??? example

    ```python
    tauri_config = {
        "build": {
            "frontendDist": "http://localhost:1420",
        },
    }
    # or use json str/bytes
    tauri_config = json.dumps(
        {
            "build": {
                "frontendDist": "http://localhost:1420",
            },
        }
    )
    ```

### BREAKING

- [#220](https://github.com/pytauri/pytauri/pull/220) - feat: support registering plugin from python.

    See: <https://pytauri.github.io/pytauri/0.8/usage/pytauri-wheel/#pytauri-plugins>.

    The parameters `pytauri_wheel.builder_factory(opener, clipboard_manager, dialog, fs, notification)` have been removed. Please use `pytauri.BuilderArgs.plugins` or `pytauri.Apphandle.plugin` to manually register plugins.

    !!! tip "Migration"
        === "current"
            ```python
            from pytauri_plugins import clipboard_manager, dialog, fs, notification, opener
            from pytauri_wheel.lib import builder_factory

            builder = builder_factory()
            app = builder.build(
                context=...,
                invoke_handler=...,
                plugins=[
                    opener.init(),
                    clipboard_manager.init(),
                    dialog.init(),
                    fs.init(),
                    notification.init(),
                ],
            )
            ```
        === "previous"
            ```python
            from pytauri_wheel.lib import builder_factory

            builder = builder_factory(
                opener=True, clipboard_manager=True, dialog=True, fs=True, notification=True
            )
            app = builder.build(
                context=...,
                invoke_handler=...,
            )
            ```

### Added

- [#265](https://github.com/pytauri/pytauri/pull/265) - feat(pytauri): add `WebviewWindowBuilder` bindings.

    Enabled `pytauri/tauri-macos-private-api` feature.

- [#259](https://github.com/pytauri/pytauri/pull/259) - feat(pytauri): more `WebviewWindow` and `AppHandle` bindings.

    Enabled `pytauri/tauri-devtools` feature.

- [#220](https://github.com/pytauri/pytauri/pull/220) - feat: support registering plugin from python.

    Enabled following pytauri plugin features:

    ```toml
    [
        "plugin-notification",
        "plugin-dialog",
        "plugin-clipboard-manager",
        "plugin-fs",
        "plugin-opener",
        "plugin-autostart",
        "plugin-deep-link",
        "plugin-http",
        "plugin-os",
        "plugin-persisted-scope",
        "plugin-positioner",
        "plugin-process",
        "plugin-shell",
        "plugin-single-instance",
        "plugin-updater",
        "plugin-upload",
        "plugin-websocket",
        "plugin-window-state",
        "plugin-global-shortcut",
    ]
    ```

## [0.7.0]

### Fixed

- [#175](https://github.com/pytauri/pytauri/pull/175) - fix: bump `tauri-plugin-*` to fix rust docs build failures on `docs.rs`.

    See [tauri-apps/tauri#13597](https://github.com/tauri-apps/tauri/pull/13597#issuecomment-2961321899) for details.

    - `tauri-plugin-opener = { version = "2.3.0" }`
    - `tauri-plugin-clipboard-manager = { version = "2.2.3" }`
    - `tauri-plugin-dialog = { version = "2.2.2" }`
    - `tauri-plugin-fs = { version = "2.3.0" }`
    - `tauri-plugin-notification = { version = "2.2.3" }`

## [0.6.0]

### Added

- [#165](https://github.com/pytauri/pytauri/pull/165) - feat: enable `tauri-plugin-notification` and integrate `pytauri_plugins`.

## [0.5.0]

### Highlights

- [#139](https://github.com/pytauri/pytauri/pull/139) - feat: add support for the `windows-11-arm` platform wheel.

## [0.4.0]

the first release

[unreleased]: https://github.com/pytauri/pytauri/tree/HEAD
[0.9.1]: https://github.com/tsiresymila1/pytauri/releases/tag/py/pytauri-next-wheel/v0.9.1
[0.9.0]: https://github.com/pytauri/pytauri/releases/tag/py/pytauri-wheel/v0.9.0
[0.8.0]: https://github.com/pytauri/pytauri/releases/tag/py/pytauri-wheel/v0.8.0
[0.7.0]: https://github.com/pytauri/pytauri/releases/tag/py/pytauri-wheel/v0.7.0
[0.6.0]: https://github.com/pytauri/pytauri/releases/tag/py/pytauri-wheel/v0.6.0
[0.5.0]: https://github.com/pytauri/pytauri/releases/tag/py/pytauri-wheel/v0.5.0
[0.4.0]: https://github.com/pytauri/pytauri/releases/tag/py/pytauri-wheel/v0.4.0
