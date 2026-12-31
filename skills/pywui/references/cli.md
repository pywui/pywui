# CLI: `pywui`

Installed in the project's `dev` group (`uv run pywui ...`); outside a project use
`uvx pywui-cli ...`. Every command but `new`/`init` works from anywhere inside the
project (it finds the `pyproject.toml` with `[tool.pywui]`).

| Command | Synopsis | Notes |
|---|---|---|
| `new` | `new [NAME] [DIR] [-t TEMPLATE \| --from coins\|habits\|player\|GITHUB_ADDRESS] [-m npm\|pnpm\|yarn\|bun] [--identifier ID] [--fastapi\|--no-fastapi] [--ci github\|gitlab] [-y] [-f]` | templates `vanilla react vue svelte solid preact` (+`-ts`, default `vanilla-ts`). Asks for missing values unless `-y`. Needs Node. Name: lowercase, digits, `-`, not a stdlib module name. |
| `init` | `init [-A NAME] [-W TITLE] [-D DIST] [-P DEV_URL] [--before-dev-command C] [--before-build-command C] [--identifier ID] [--ci] [-f] [-d DIR]` | add the Python app to an existing frontend; defaults `dist`, `http://localhost:5173`, `<manager> run dev/build`. `--ci` = no questions. |
| `dev` | `dev [-c CONFIG]... [--cold] [--no-watch] [--no-dev-server-wait] [--debug [PORT]] [-- ARGS]` | hot reload of `.py`; restart on `app.toml`/capabilities; `-c` merges JSON/TOML into `app.toml` for the run. Closing the window ends it. |
| `build` | `build [-b BUNDLES] [--no-bundle] [--smoke DRIVER]` | beforeBuildCommand → gen-ts first → `target/wheels/` → `target/bundle/`; `--smoke` runs an e2e driver in the macOS `.app`, fails if a check fails |
| `bundle` | `bundle [-b BUNDLES]` | bundles from the last wheel |
| `add` / `remove` | `add PLUGIN` | edits `[plugins.PLUGIN]` in `app.toml` |
| `search` | `search [WORD...] [--json]` | plugins of Pywui Hub, those of other people too. `add NAME -y` installs one with `uv add`, then enables it: ask the user first, it has the rights of the app |
| `info` | `info` | versions, Android (SDK, Java, devices), iOS (Xcode, simulators), missing build tools (with install commands), config summary |
| `gen-ts` | `gen-ts` | writes `ts-client` (`py.ts`, `_pyTypes.d.ts`, and `events.ts` for `@commands.event`); uses the frontend's `json-schema-to-typescript`, else npx |
| `new --from` | `new NAME --from {coins,habits,player} -y` | a finished app to change: expenses (React, sqlite), habits (vanilla), music and videos (React). Start from the closest one when the user wants that kind of app |
| `doctor` | `doctor [-y] [--check]` | what is wrong on the computer and in the project, and its repair; run it first when `dev` or `build` fails |
| `startup` | `startup` | where the time goes when the app starts, and its slow imports to move inside functions; needs a built page |
| `mcp` | `mcp` | a server for an AI, not for a terminal: runs the app, reads its page, clicks, takes pictures (dev.md) |
| `android publish` | `android publish [--check] [--screenshot] [--device SERIAL]` | prepares and checks `store/` (texts, icon, banner, screenshots) for Google Play, then the key and the `.aab`; sends nothing. Run it until exit code 0; write the texts for the user |
| `audit` | `audit [--strict] [--offline] [--json]` | security of the project: CSP, scopes, secrets in the files, risky calls, known vulnerabilities; run it before a release |
| `inspect` | `inspect` | app config as the app reads it + each capability (windows, permissions) |
| `capability` | `capability list` / `capability new ID --window LABEL [--permission P]... [--description D] [--force]` | capability files in `capabilities/` |
| `permission` | `permission grant CAP PERM` / `permission revoke CAP PERM` | e.g. `permission grant default dialog:default` |
| `plugin new` | `plugin new NAME [--directory DIR] [--mobile] [--force]` | Python plugin project `pywui-NAME/` (entry point, test, README) |
| `test` | `test [PYTEST_ARGS]...` | pytest in the project env (`uv run --with pytest`); see python-api.md "Testing" |
| `go` | `go [--usb] [--host ADDRESS] [--cold]` | the app on a phone that has Pywui Go, by a QR code; no Android Studio, no own Kotlin. |
| `android` | `android dev [--device SERIAL] [--cold] [--rebuild]` / `android run [--release] [--no-logs]` / `android build [--apk] [--target aarch64\|x86_64]` / `android keystore [PATH]` / `android wheel NAME==VERSION` | needs Android Studio (SDK, Java); no Rust, no NDK. See android.md |
| `ios` | `ios dev [--device NAME] [--cold] [--rebuild]` / `ios run [--release] [--no-logs]` / `ios build [--simulator] [--method M]` / `ios init` | Mac + Xcode ≥ 16. Simulator by default; an iPhone needs a `team`. See `ios.md` |
| `completions` | `completions bash\|zsh\|fish` | shell completion script |
| `icon` | `icon [IMAGE] [-o DIR]` | default input `app-icon.png`, output the app's `icons/` |
| `ci` | `ci [--github\|--gitlab] [--no-android] [-f]` / `ci secrets [--gitlab] [-y]` | the CI file that builds every system on a tag and makes the release; sends the signing keys (distribute.md) |
| `release` | `release patch\|minor\|major\|X.Y.Z [--no-push] [-y]` | writes the version, commits, tags, pushes: it publishes, only when the user asks |
| `signer` | `signer generate [-w FILE] [-p PASS] [-f] [--ci]` / `signer sign FILE [-k KEY] [-p PASS]` | update signing keys (distribute.md) |

Exit codes: `0` ok, `1` CLI error (`error: ...` on stderr), `130` interrupted, else the
failing frontend/build command's code.

Non-interactive use (agents, CI): always pass `-y` to `new`, `release` and `ci secrets`, `--ci` to `init` and
`signer generate`, otherwise the command waits for answers. `dev` runs until the window
closes: start it for the user, or in the background, rather than waiting on it.

## `dev`

See dev.md: how to run it as an agent, its keys, its log, what a hot reload does. A busy `devUrl` port is replaced by the next free
one. `dev` warns when a newer CLI or wheel is on PyPI (once a day; off with `PYWUI_NO_UPDATE_CHECK=1`).
