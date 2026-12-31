# CLI Reference

```bash
uvx pywui-cli new      # create a project; afterwards it is in the project's `dev` group
pywui <command> [options]
pywui --version
```

Every command except `new` and `init` runs from the project directory, or any directory
below it: the CLI looks up the nearest `pyproject.toml` with a `[tool.pywui]`
section.

| Command | |
|---|---|
| [`new`](#new) | create a project |
| [`init`](#init) | add the Python app to an existing frontend project |
| [`dev`](#dev) | run the app with hot reload |
| [`build`](#build) | frontend, wheel, then the installable app |
| [`bundle`](#bundle) | the installable app, from the last built wheel |
| [`add` / `remove`](#add-remove) | enable or disable a built-in plugin |
| [`info`](#info) | environment, build tools, packages and app config |
| [`ci`](#ci) | the GitHub or GitLab file that builds and releases the app |
| [`release`](#release) | the next version: write, commit, tag, push |
| [`signer`](#signer) | update signing keys and signatures |
| [`gen-ts`](#gen-ts) | the typed TypeScript client of the commands |
| [`icon`](#icon) | generate the app icons |

## `new`

```text
pywui new [NAME] [DIRECTORY] [-m MANAGER] [-t TEMPLATE | --from APP] [--identifier ID] [--fastapi | --no-fastapi] [--ci {github,gitlab}] [-y] [-f]
```

Creates a project: a [create-vite](https://vite.dev/guide/#scaffolding-your-first-vite-project)
frontend, then the Python app in `src-python/<package>/`. In a terminal, it asks for
everything not given as an option.

| Option | Default | |
|---|---|---|
| `NAME` | `pywui-app` | lowercase letters, digits and `-`, not a standard library module |
| `DIRECTORY` | `./NAME` | target directory |
| `-m`, `--manager` | the one running the command, else `npm` | `npm`, `pnpm`, `yarn`, `bun` |
| `-t`, `--template` | `vanilla-ts` | `vanilla`, `react`, `vue`, `svelte`, `solid`, `preact`; add `-ts` for TypeScript |
| `--from` | | a whole app to start from: `coins`, `habits`, `player`, or its address on GitHub (below) |
| `--identifier` | `com.NAME.app` | reverse domain name |
| `--fastapi`, `--no-fastapi` | asked | add a FastAPI server inside the app |
| `--ci` | | write the file of [`ci`](#ci) for `github` or `gitlab` |
| `-y`, `--yes` | | do not ask, use the defaults |
| `-f`, `--force` | | overwrite a non-empty directory |

With `--from`, the project is a finished app, with your name, that you change:

| Example | What it shows |
|---|---|
| `coins` | what you spend: a database, an export, two pages; React |
| `habits` | a tracker with streaks: a small file of data, tests; no framework |
| `player` | your music and videos: files of the user, sound with the screen off; React |

Or give the address of any Pywui app on GitHub, or of its folder. [Pywui Hub](https://pywui-hub.vercel.app/apps) shows some:

```bash
pywui new my-notes --from https://github.com/pywui/pywui/tree/main/examples/showcase
```

Only this folder is downloaded, with Git, and nothing of it is run. The project gets your name and your identifier; its Python package keeps
its own. The updates (`[plugins.updater]`) and the messages (`[plugins.push.android]`) are taken out: with the keys of the author, your app
would install the updates of the other one. It is the code of someone else: read it, and its license, before you run it.

Adds the `pywui` npm package to `package.json`, and
`target/` and the built frontend to `.gitignore`. Yarn projects get
`nodeLinker: node-modules`.

## `init`

```text
pywui init [-A NAME] [-W TITLE] [-D DIST] [-P URL] [--before-dev-command CMD]
                  [--before-build-command CMD] [--identifier ID] [--ci] [-f] [-d DIR]
```

Adds the Python app (`src-python/<package>/`, `pyproject.toml`) to the frontend project
in the current directory (or `-d DIR`). In a terminal, it asks for everything not given.

| Option | Default | |
|---|---|---|
| `-A`, `--app-name` | `package.json` name | app name |
| `-W`, `--window-title` | app name | window title |
| `-D`, `--frontend-dist` | `dist` | built web assets, relative to the project; copied into the package by `build` |
| `-P`, `--dev-url` | `http://localhost:5173` | dev server URL |
| `--before-dev-command` | `<manager> run dev` | frontend dev command |
| `--before-build-command` | `<manager> run build` | frontend build command |
| `--identifier` | `com.NAME.app` | reverse domain name |
| `--ci` | | do not ask, use the defaults |
| `-f`, `--force` | | overwrite `pyproject.toml` |

The package manager is detected from the lockfile.

## `dev`

```text
pywui dev [-c CONFIG]... [--cold] [--no-watch] [--no-dev-server-wait] [-- ARGS...]
```

1. runs `build.beforeDevCommand` (in `frontend-dir`);
2. waits until `build.devUrl` responds;
3. starts the app (`[tool.pywui] app`) with its frontend pointed to `devUrl`;
4. watches the project:

| Change | Effect |
|---|---|
| `.py` file | [hot reload](#hot-reload): what changed runs again in the running app, in under a second |
| `app.toml`, `capabilities/` | app restart |
| `uv add`, `uv remove` | app restart, once the packages are installed |
| frontend | handled by the dev server (HMR) |

| Key | |
|---|---|
| `r` | restart the app, with an empty state |
| `q`, `Ctrl+C` | stop the app and the dev server |
| `h` | help |

An error covers the app with a red screen, until it is fixed: a failed reload, an uncaught error in a command,
in a background task or in the page. A file with a syntax error is not sent, and the app goes on with the previous
code. If the app crashes, saving a file starts it again.

| Option | |
|---|---|
| `-c`, `--config` | JSON, or a `.json` / `.toml` file, merged into `app.toml` for this run (repeatable) |
| `--cold` | restart the app on every `.py` change, e.g. when editing `main()` |
| `--no-watch` | do not watch files |
| `--no-dev-server-wait` | do not wait for `devUrl` |
| `--debug [PORT]` | let a debugger attach (debugpy, port 5678); see [Debugging](../guide/debugging.md) |
| `-- ARGS` | arguments for the app (`sys.argv[1:]`) |

Closing the app window stops `dev` too.

If another program uses the port of `devUrl`, the next free one is taken, for `devUrl` and in
`beforeDevCommand`: several projects can run at the same time. A dev server of this project that a killed
`dev` left behind is stopped first (macOS and Linux).

### Hot reload

Only the statements that changed run again, and those that use them at module level: the other names of
the module keep their value (a connection, a cache). The modules that import what changed get it too, and
commands that use a changed model are registered again. If the new code fails, nothing changes.

What is running ends with its old code. The tasks of `run(background=[...])` start again with the new
one; for `main()`, `setup` and `lifespan`, press `r`.

To close what a reload replaces, define `__hot_reload__`, called after it with the globals as they were:

```python
engine = create_engine(URL)


def __hot_reload__(previous: dict) -> None:
    if previous["engine"] is not engine:  # the line above changed
        previous["engine"].dispose()
```

`dev` also says when a newer `pywui-cli` or `pywui` is out, with the
command to upgrade. It asks PyPI at most once a day; turn it off with
`PYWUI_NO_UPDATE_CHECK=1` (it is off in CI).

On macOS the app runs from a generated development `.app`, so the Dock shows the app's name
and icon, also with a free-threaded Python. This needs an up-to-date `pywui-cli` in
the project's environment (`uv sync --upgrade-package pywui-cli`).

## `build`

```text
pywui build [-b BUNDLES] [--no-bundle] [--smoke DRIVER]
```

1. runs `build.beforeBuildCommand`;
2. copies `frontend-dist` into the package, if set;
3. builds the sdist and wheel into `target/wheels/` with `uv build` (or `python -m build`);
4. makes the bundles of the current OS into `target/bundle/`.

| Option | |
|---|---|
| `-b`, `--bundles` | comma separated, default all: `app,dmg` (macOS), `deb,appimage,rpm` (Linux; `rpm` with rpmbuild), `app,nsis,msi` (Windows; `msi` with WiX) |
| `--no-bundle` | stop after the wheel |
| `--smoke DRIVER` | run this e2e driver in the bundled `.app` (macOS) and fail if a check fails; see [Testing](../guide/testing.md#test-the-bundled-app) |

See [Distribute](../distribute/index.md).

## `bundle`

```text
pywui bundle [-b BUNDLES]
```

Makes the bundles from the last wheel in `target/wheels/`, without building again.

## `search`

```bash
pywui search [WORD...] [--json]
```

Looks for a plugin on [Pywui Hub](https://pywui-hub.vercel.app), those of pywui and those of other people. Without a word, it lists them all.
Your words are not sent: the list is downloaded, and searched on your computer. `--json` is for a program, or an AI.

## `add` / `remove` { #add-remove }

```text
pywui add PLUGIN [-y]
pywui remove PLUGIN
```

Adds (or removes) the `[plugins.PLUGIN]` table of `app.toml`. Projects without the
`pywui` npm package get the plugin's JavaScript API installed (or removed). See
[Built-in plugins](../guide/plugins.md) for the list.

For a plugin made by someone else, `add` finds its package on Pywui Hub, asks you (`-y`: no question), installs it with `uv add`, then
enables it. It only installs what the hub lists. Such a plugin has the rights of your app: read about it first. `remove` disables it;
`uv remove PACKAGE` takes it out.

## `info`

```text
pywui info
```

Prints the OS, Python, uv, Node.js and package manager versions, the installed
`pywui*` packages and, in a project, a summary of `app.toml`.

It also checks the build tools of this OS (`✔` found, `✘` missing, with the command to
install it): the Linux WebKitGTK library, WebView2 and WiX on Windows, `codesign` on macOS...
Run it first when `dev` or `build` fails.

## `doctor`

```bash
pywui doctor [-y] [--check]
```

It does not work, and you do not know why? This command looks at:

- the computer: `uv`, Node.js and its version, the web view, NSIS on Windows, the free space, and the Android tools if the project has `src-android/`;
- the project: packages that are not installed, or not those of `pyproject.toml`, an icon that does not exist, a window that cannot call Python, a
  port already taken, old versions of `pywui`.

What is in the project, it can repair, and it installs NSIS with `winget`: it asks first (`-y`: no question). For the rest, it says what to do. `--check` only looks. The exit code is 1
while an error is left. If the project does not even start: `uvx pywui-cli doctor`.

## `startup`

```bash
pywui startup
```

Your app is slow to open? This command starts it, closes it, and shows where the time goes:

```text
start Python          15 ms
import Pywui         120 ms
import the app       940 ms
open the window      330 ms
start the page       110 ms
draw the page        150 ms
total               1665 ms

Slow imports of the app:
  pandas             900 ms  in my_app.stats
Import them inside the functions that use them: it starts faster.
```

It needs the built page: run `pywui build` once before. Run it twice: the first start after a change is always slower. Nothing leaves your computer.
While you wait, a [splash screen](../guide/splash.md) can show something.

## `mcp`

```bash
claude mcp add pywui -- uv run pywui mcp
```

Lets an AI run the app, read its page, click, type and take pictures. The program of the AI starts this command and talks to it: see
[AI Agents](../guide/ai-agents.md#mcp).

## `audit`

```bash
pywui audit [--strict] [--offline] [--json]
```

Checks the security of the project, before you publish it, and changes nothing:

- `app.toml` and the capabilities: the CSP, the web inspector, scopes that give the whole disk, updates without a key;
- keys and tokens left in the files that Git has or would take;
- risky calls in the Python code: `shell=True`, `verify=False`, values written in SQL...
- the known vulnerabilities of the packages that go in the app, from `uv.lock` and `package-lock.json`.

The exit code is 1 when there is an error; with `--strict`, for a warning too. The names and the versions of the packages are sent to
[osv.dev](https://osv.dev), and nothing else; `--offline` sends nothing. `--json` is for a program, or an AI.

## `inspect`

```text
pywui inspect
```

Prints the app config the way the app reads it (product, windows, plugins) and each
capability: its windows and permissions.

## `capability` / `permission` { #capability-permission }

```text
pywui capability list
pywui capability new IDENTIFIER --window LABEL [--permission PERMISSION]... [--description TEXT] [--force]
pywui permission grant CAPABILITY PERMISSION
pywui permission revoke CAPABILITY PERMISSION
```

A capability (a file in `capabilities/`) gives windows permissions: `core:default`,
`dialog:default`, `fs:allow-read-text-file`... `--window` and `--permission` can be
repeated. A window must be listed in a capability to call Python; see
[Multiple Windows](../guide/multi-window.md#let-the-new-window-call-python).

## `plugin new`

```text
pywui plugin new NAME [--directory DIR] [--mobile] [--force]
```

Creates a Python plugin project (default `pywui-NAME/`): a package with a
`pywui.plugins` entry point. An app that installs it enables it with
`[plugins.NAME]` in `app.toml`. `--mobile` adds a side in Kotlin and one in Swift. See [Write a Plugin](../guide/write-a-plugin.md).

## `test`

```text
pywui test [PYTEST_ARGS]...
```

Runs the app's pytest suite in the project's environment (`uv run --with pytest`); the
arguments go to pytest. See [Testing](../guide/testing.md).

## `go` { #go }

```text
pywui go [--usb] [--device SERIAL] [--host ADDRESS] [--cold] [--wheels DIR]
```

Runs the app on an Android phone that has Pywui Go ([guide](../guide/android-go.md)): scan the QR
code, on the same Wi-Fi. No Android SDK, no build; the changes appear as you save. `--usb`
goes through the cable and `adb` instead. An app with its own Kotlin code needs `android dev`.

## `android` { #android }

```text
pywui android dev      [--device SERIAL] [--cold] [--rebuild] [--wheels DIR]
pywui android run      [--device SERIAL] [--release] [--no-logs] [--wheels DIR]
pywui android build    [--apk] [--debug] [--target {aarch64,x86_64}] [--wheels DIR]
pywui android publish  [--check] [--screenshot] [--device SERIAL]
pywui android init
pywui android keystore [PATH]
pywui android wheel    NAME==VERSION [--target {aarch64,x86_64}] [--out DIR]
```

See the [Android guide](../guide/android.md). With several devices, choose one with `--device`, or with
`ANDROID_SERIAL` like `adb`. `dev` runs the app on a device with hot reload; `run`
installs and starts an APK, and follows its logs; `build` makes the release, signed with the key
that `keystore` made in `~/.pywui`, or with the one of `PYWUI_ANDROID_KEYSTORE`, `PYWUI_ANDROID_KEYSTORE_PASSWORD`, `PYWUI_ANDROID_KEY_ALIAS` and
`PYWUI_ANDROID_KEY_PASSWORD`. `publish` prepares
and checks what [Google Play](../guide/android-publish.md#publish-on-google-play) asks for, then builds. No command needs Rust, but to build a package from its source. `init` only writes the project (`src-android/`), which the others
do too. `keystore` creates a signing key; `wheel` builds the Android wheel of a package.

## `ios` { #ios }

```sh
pywui ios dev     [--device NAME] [--cold] [--rebuild] [--wheels DIR]
pywui ios run     [--device NAME] [--release] [--no-logs] [--wheels DIR]
pywui ios build   [--method {app-store-connect,release-testing,debugging}] [--simulator] [--wheels DIR]
pywui ios init
```

On a Mac with Xcode 16 or later. See the [iPhone guide](../guide/ios.md). `--device` is the name or the UDID of a
simulator, an iPhone or an iPad; by default, the simulator that is open, else the most recent iPhone. `build` makes the
signed `.ipa`; `--simulator`, a release `App.app` for the simulators, without signing. The team that signs is `team` in
`[tool.pywui.ios]`, or `PYWUI_IOS_TEAM`. `init` only writes the project (`src-ios/`), which the others do too.

## `completions`

```text
pywui completions {bash,zsh,fish}
```

Prints the shell completion script, e.g. `pywui completions zsh > ~/.zfunc/_pywui`.

## `gen-ts`

```text
pywui gen-ts
```

Writes the typed TypeScript client of the commands (`py.ts`, `_pyTypes.d.ts`)
into `ts-client`, and of the events declared with `@commands.event(name)` (`events.ts`,
`_eventTypes.d.ts`). `dev` runs it at start and after every hot reload, `build` before
`beforeBuildCommand`. See [TypeScript client](../guide/typescript.md).

## `ci`

```text
pywui ci [--github | --gitlab] [--no-android] [-f]
pywui ci secrets [--gitlab] [-y]
```

Writes `.github/workflows/release.yml`, or `.gitlab-ci.yml`: it builds the app on macOS, Windows, Linux and for Android when a version is
tagged, and puts the installers in a release. Without `--github` or `--gitlab`, the address of the git repository tells which. `-f` replaces
the file. `secrets` sends the signing keys of this computer to the repository, with `gh` or `glab`. See
[Release from GitHub or GitLab](../guide/ci.md).

The CI itself runs `ci check-tag TAG` (the tag is the version of `app.toml`), `ci collect BUILT OUT` (the files of all the systems, with
one `latest.json`) and `ci gitlab-release DIR`.

## `release`

```text
pywui release {patch,minor,major,X.Y.Z} [--no-push] [-y]
```

Writes the version in `app.toml`, `pyproject.toml` and `package.json`, commits, tags `vX.Y.Z` and pushes. It refuses to start with changes
that are not committed, and a version that has its tag.

## `signer`

```text
pywui signer generate [-w KEY_FILE] [-p PASSWORD] [-f] [--ci]
pywui signer sign FILE [-k KEY] [-p PASSWORD]
```

`generate` creates the key pair that signs updates (default
`~/.pywui/<project>.key` and `.key.pub`); it asks for a password unless `-p` or
`--ci` is given. `sign` signs a file into `FILE.sig`, with `-k` or
`PYWUI_SIGNING_PRIVATE_KEY`. See [Updates](../distribute/updates.md).

## `icon`

```text
pywui icon [IMAGE] [-o DIR]
```

Generates `32x32.png`, `128x128.png`, `128x128@2x.png`, `icon.png`, `icon.ico` and
`icon.icns` from a square image (default `app-icon.png`, 1024x1024 recommended) into the
app's `icons/` (or `-o DIR`).

## Exit codes

`0` on success, `1` on a CLI error (printed as `error: ...`), `130` when interrupted,
otherwise the exit code of the failing frontend or build command.

